"""Durable inbox capture and account-scoped reads in the shared SQLite store."""
import json

from pydantic import TypeAdapter

from . import auth
from .db import instant, stamp
from .errors import BusinessError
from .models import NoticeItem


INBOX_ROLES = ("client", "trainer")
NOTICE_FIELDS = ("notification_id", "kind", "created_at", "read_at", "training", "previous")


def create_storage(conn):
    conn.execute("""
        CREATE TABLE notification_events (
            id INTEGER PRIMARY KEY,
            kind TEXT NOT NULL CHECK (kind IN ('reservation_confirmed','reservation_cancelled','training_changed')),
            source_id INTEGER NOT NULL,
            source_version INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            training TEXT NOT NULL,
            previous TEXT,
            CHECK ((kind='training_changed' AND source_version > 0 AND previous IS NOT NULL)
                OR (kind!='training_changed' AND source_version=0 AND previous IS NULL)),
            UNIQUE(kind, source_id, source_version)
        )
    """)
    conn.execute("""
        CREATE TABLE notifications (
            id INTEGER PRIMARY KEY CHECK (id BETWEEN 1 AND 9007199254740991),
            event_id INTEGER NOT NULL REFERENCES notification_events(id),
            account_id INTEGER NOT NULL REFERENCES users(id),
            read_at TEXT,
            UNIQUE(event_id, account_id)
        )
    """)
    conn.execute("CREATE INDEX notifications_by_account ON notifications(account_id, id)")


def decode_notice(row):
    item = {field: row[field] for field in NOTICE_FIELDS}
    item["training"] = json.loads(row["training"])
    item["previous"] = json.loads(row["previous"]) if row["previous"] is not None else None
    return item


def has_unique_key(conn, table, columns):
    indexes = conn.execute('SELECT name FROM pragma_index_list(?) WHERE "unique"=1 AND partial=0', (table,))
    return any(tuple(col["name"] for col in conn.execute(
        "SELECT name FROM pragma_index_info(?) ORDER BY seqno", (index["name"],)
    )) == columns for index in indexes)


def validate_storage(conn):
    """Refuse inconsistent inbox history without changing it or replaying delivery."""
    for table, columns in (
        ("notification_events", ("kind", "source_id", "source_version")),
        ("notifications", ("event_id", "account_id")),
    ):
        if not has_unique_key(conn, table, columns):
            raise ValueError(f"Missing unique key in {table}.")

    references = {(fk["from"], fk["table"], fk["to"]) for fk in conn.execute(
        "PRAGMA foreign_key_list(notifications)"
    )}
    if not {("event_id", "notification_events", "id"), ("account_id", "users", "id")} <= references:
        raise ValueError("Missing foreign keys in notifications.")

    rows = conn.execute("""
        SELECT e.*, n.id AS notification_id, n.read_at, b.training_id AS reserved_training,
               b.created_at AS booked_at, b.cancelled_at,
               EXISTS (SELECT 1 FROM notifications recipient
                       WHERE recipient.event_id=e.id AND recipient.account_id=b.user_id) AS owner_notified
        FROM notification_events e
        LEFT JOIN notifications n ON n.event_id=e.id
        LEFT JOIN reservations b ON e.kind!='training_changed' AND b.id=e.source_id
    """)
    validate_notice = TypeAdapter(NoticeItem)
    for row in rows:
        if row["notification_id"] is None:
            raise ValueError("A notification event has no recipients.")
        try:
            item = validate_notice.validate_python(decode_notice(row))
            created = instant(item.created_at)
            if item.read_at is not None:
                instant(item.read_at)
            training = item.training
            start, end = instant(training.starts_at), instant(training.ends_at)
            if not created < start < end:
                raise ValueError("Invalid training interval.")
            if item.kind == "training_changed":
                previous = item.previous
                old_start = instant(previous.get("starts_at", training.starts_at))
                old_end = instant(previous.get("ends_at", training.ends_at))
                if not created < old_start < old_end or row["source_id"] != training.id_treningu:
                    raise ValueError("Invalid training edit.")
                saved = conn.execute("SELECT version FROM trainings WHERE id=?", (row["source_id"],)).fetchone()
                if saved is None or not 2 <= row["source_version"] <= saved["version"]:
                    raise ValueError("Invalid training revision.")
            else:
                transition = row["booked_at"] if item.kind == "reservation_confirmed" else row["cancelled_at"]
                if (row["source_version"] != 0 or row["previous"] is not None
                        or row["reserved_training"] != training.id_treningu or not row["owner_notified"]
                        or transition is None or instant(transition) != created):
                    raise ValueError("Invalid reservation notice.")
        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid stored notification history.") from exc


def training_facts(row):
    return {
        "id_treningu": row["id_treningu"],
        "aktivita": row["aktivita"],
        "priestor": row["priestor"],
        "starts_at": stamp(instant(row["starts_at"])),
        "ends_at": stamp(instant(row["ends_at"])),
        "capacity": row["capacity"],
    }


def reservation_changed(conn, kind, reservation_id, owner, training_id, now):
    row = conn.execute("""
        SELECT b.user_id, b.created_at, b.cancelled_at,
               t.id AS id_treningu, t.trainer_id, a.name AS aktivita, r.name AS priestor,
               t.starts_at, t.ends_at, t.capacity
        FROM reservations b JOIN trainings t ON t.id=b.training_id
        JOIN activities a ON a.id=t.activity_id JOIN rooms r ON r.id=t.room_id
        WHERE b.id=?
    """, (reservation_id,)).fetchone()
    if row is None or row["user_id"] != owner or row["id_treningu"] != training_id:
        raise BusinessError(500, "internal_error")
    if kind not in ("reservation_confirmed", "reservation_cancelled"):
        raise BusinessError(500, "internal_error")
    transition_time = row["created_at"] if kind == "reservation_confirmed" else row["cancelled_at"]
    if transition_time is None or instant(transition_time) != now:
        raise BusinessError(500, "internal_error")
    capture(conn, (kind, reservation_id, 0), now, row, {owner})


def training_changed(conn, before, saved, now):
    previous_facts = training_facts(before)
    current_facts = training_facts(saved)
    previous = {field: previous_facts[field] for field in ("starts_at", "ends_at", "capacity")
                if previous_facts[field] != current_facts[field]}
    for identifier, label in (("activity_id", "aktivita"), ("room_id", "priestor")):
        if before[identifier] != saved[identifier]:
            previous[label] = previous_facts[label]
    training_id = saved["id_treningu"]
    capture(conn, ("training_changed", training_id, saved["version"]), now, saved, previous=previous)


def capture(conn, source, now, row, owners=None, previous=None):
    facts = (stamp(now), json.dumps(training_facts(row), sort_keys=True),
             json.dumps(previous, sort_keys=True) if previous is not None else None)
    existing = conn.execute("""
        SELECT created_at, training, previous FROM notification_events
        WHERE kind=? AND source_id=? AND source_version=?
    """, source).fetchone()
    if existing is not None:
        if tuple(existing) != facts:
            raise BusinessError(500, "internal_error")
        return
    if owners is None:
        owners = {owner["user_id"] for owner in conn.execute(
            "SELECT user_id FROM reservations WHERE training_id=? AND status='confirmed'", (row["id_treningu"],)
        )}
    trainer = conn.execute("""
        SELECT u.id FROM trainers t JOIN users u ON u.id=t.account_id
        WHERE t.id=? AND t.status='active' AND u.status='active' AND u.role='trainer'
    """, (row["trainer_id"],)).fetchone()
    recipients = owners if trainer is None else owners | {trainer["id"]}
    if not recipients:
        raise BusinessError(500, "internal_error")
    event_id = conn.execute("""
        INSERT INTO notification_events(kind, source_id, source_version, created_at, training, previous)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (*source, *facts)).lastrowid
    conn.executemany("INSERT INTO notifications(event_id, account_id) VALUES (?, ?)",
                     ((event_id, recipient) for recipient in sorted(recipients)))


def require_recipient(context):
    user = auth.require_access(context)
    if user["role"] not in INBOX_ROLES:
        raise BusinessError(403, "forbidden")
    return user["id"]


def inbox(db, cookie):
    with db.transaction() as conn:
        account_id = require_recipient(auth.session_context(conn, cookie, db.clock()))
        items = []
        for row in conn.execute("""
            SELECT n.id AS notification_id, e.kind, e.created_at, n.read_at, e.training, e.previous
            FROM notifications n JOIN notification_events e ON e.id=n.event_id
            WHERE n.account_id=? ORDER BY e.created_at DESC, n.id DESC
        """, (account_id,)):
            items.append(decode_notice(row))
        return {"items": items, "unread_count": sum(item["read_at"] is None for item in items)}


def mark_read(db, cookie, csrf, notice_id):
    with db.transaction(write=True) as conn:
        context = auth.session_context(conn, cookie, db.clock())
        account_id = require_recipient(context)
        auth.require_csrf(context, csrf)
        row = conn.execute("SELECT read_at FROM notifications WHERE id=? AND account_id=?",
                           (notice_id, account_id)).fetchone()
        if row is None:
            raise BusinessError(404, "notification_not_found")
        now = db.clock()
        auth.require_unexpired(context, now)
        read_at = row["read_at"]
        if read_at is None:
            read_at = stamp(now)
            conn.execute("UPDATE notifications SET read_at=? WHERE id=? AND account_id=?",
                         (read_at, notice_id, account_id))
    return {"notification_id": notice_id, "read_at": read_at}
