"""Explicit, in-place upgrade for existing local demo databases."""
import argparse
import sqlite3
from pathlib import Path

from . import membership, notifications
from .db import Database, DEFAULT_DB, instant, utc_now
from .errors import BusinessError
from .models import MAX_SAFE_INTEGER


SCHEMA_VERSION = "0.8.0"
LEGACY_VERSIONS = ("0.1.1", "0.2.0", "0.3.0", "0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.7.1")
PENDING_CHECKOUT = "abandoned_at IS NULL AND settled_at IS NULL"


def create_membership_choices(conn):
    """Same fixtures and constraints on fresh initialization and in-place upgrade."""
    conn.execute("""
        CREATE TABLE membership_plans (
            plan_id INTEGER PRIMARY KEY CHECK(plan_id BETWEEN 1 AND 9007199254740991),
            plan_version INTEGER NOT NULL CHECK(plan_version BETWEEN 1 AND 9007199254740991),
            name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 80),
            amount_minor INTEGER NOT NULL CHECK(amount_minor BETWEEN 1 AND 9007199254740991),
            currency TEXT NOT NULL CHECK(currency='EUR'),
            duration_days INTEGER NOT NULL CHECK(duration_days BETWEEN 1 AND 9007199254740991),
            selectable INTEGER NOT NULL DEFAULT 1 CHECK(selectable IN (0,1))
        )
    """)
    conn.executemany("""
        INSERT INTO membership_plans(plan_id,plan_version,name,amount_minor,currency,duration_days)
        VALUES (?,1,?,?,'EUR',?)
    """, [(1, "30 dní", 3000, 30), (2, "90 dní", 7500, 90)])
    conn.execute("""
        CREATE TABLE membership_checkouts (
            checkout_id INTEGER PRIMARY KEY AUTOINCREMENT CHECK(checkout_id BETWEEN 1 AND 9007199254740991),
            user_id INTEGER NOT NULL REFERENCES users(id),
            request_id TEXT NOT NULL,
            plan_id INTEGER NOT NULL REFERENCES membership_plans(plan_id),
            plan_version INTEGER NOT NULL,
            name TEXT NOT NULL,
            amount_minor INTEGER NOT NULL,
            currency TEXT NOT NULL,
            duration_days INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            abandoned_at TEXT,
            UNIQUE(user_id,request_id)
        )
    """)
    conn.execute("CREATE UNIQUE INDEX one_pending_checkout ON membership_checkouts(user_id) "
                 "WHERE abandoned_at IS NULL")


def upgrade_memberships(conn):
    old_seq = conn.execute("SELECT seq FROM sqlite_sequence WHERE name='memberships'").fetchone()
    conn.execute("""
        CREATE TABLE memberships_inc06 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id),
            kind TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('active','pending','expired')),
            valid_from TEXT NOT NULL,
            valid_until TEXT NOT NULL
        )
    """)
    conn.execute("""
        INSERT INTO memberships_inc06(id,user_id,kind,status,valid_from,valid_until)
        SELECT id,user_id,kind,status,valid_from,valid_until FROM memberships
    """)
    conn.execute("DROP TABLE memberships")
    conn.execute("ALTER TABLE memberships_inc06 RENAME TO memberships")
    if old_seq is not None:
        conn.execute("DELETE FROM sqlite_sequence WHERE name='memberships'")
        conn.execute("INSERT INTO sqlite_sequence(name,seq) VALUES ('memberships',?)", (old_seq[0],))
    conn.execute("CREATE INDEX membership_by_user ON memberships(user_id)")


def create_purchase_records(conn):
    conn.execute("""
        ALTER TABLE membership_checkouts ADD COLUMN settled_at TEXT
        CHECK (settled_at IS NULL OR abandoned_at IS NULL)
    """)
    conn.execute("DROP INDEX one_pending_checkout")
    conn.execute("CREATE UNIQUE INDEX one_pending_checkout ON membership_checkouts(user_id) "
                 f"WHERE {PENDING_CHECKOUT}")
    conn.execute("CREATE UNIQUE INDEX checkout_owner ON membership_checkouts(checkout_id,user_id)")
    conn.execute("""
        CREATE TABLE payment_attempts (
            user_id INTEGER NOT NULL,
            attempt_id TEXT NOT NULL,
            checkout_id INTEGER NOT NULL,
            scenario TEXT NOT NULL CHECK (scenario IN ('success','decline','timeout')),
            recorded_at TEXT NOT NULL,
            http_status INTEGER NOT NULL,
            failure_body TEXT,
            CHECK ((scenario='success' AND http_status=201 AND failure_body IS NULL)
                OR (scenario='decline' AND http_status=402 AND failure_body IS NOT NULL)
                OR (scenario='timeout' AND http_status=504 AND failure_body IS NOT NULL)),
            PRIMARY KEY (user_id,attempt_id),
            UNIQUE (user_id,attempt_id,checkout_id),
            FOREIGN KEY (checkout_id,user_id) REFERENCES membership_checkouts(checkout_id,user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE simulated_settlements (
            settlement_id INTEGER PRIMARY KEY AUTOINCREMENT CHECK (settlement_id <= 9007199254740991),
            user_id INTEGER NOT NULL,
            attempt_id TEXT NOT NULL,
            checkout_id INTEGER NOT NULL UNIQUE,
            membership_id INTEGER NOT NULL UNIQUE REFERENCES memberships(id),
            FOREIGN KEY (user_id,attempt_id,checkout_id)
                REFERENCES payment_attempts(user_id,attempt_id,checkout_id)
        )
    """)


def add_settlement_receipt_dates(conn):
    conn.execute("ALTER TABLE simulated_settlements ADD COLUMN valid_from TEXT")
    conn.execute("ALTER TABLE simulated_settlements ADD COLUMN valid_until TEXT")
    conn.execute("""
        UPDATE simulated_settlements AS s
        SET (valid_from, valid_until) = (
            SELECT m.valid_from, m.valid_until FROM memberships m WHERE m.id=s.membership_id
        )
    """)


def validate_membership_rows(conn):
    grants = {}
    for row in conn.execute("SELECT * FROM memberships"):
        try:
            start, end = instant(row["valid_from"]), instant(row["valid_until"])
        except (ValueError, AttributeError) as exc:
            raise ValueError("Invalid memberships timestamps.") from exc
        if (start.utcoffset() is None or end.utcoffset() is None or start >= end
                or row["status"] not in ("active", "pending", "expired")):
            raise ValueError("Invalid memberships data or interval.")
        if row["status"] == "active":
            grants.setdefault(row["user_id"], []).append((start, end))
    now = utc_now()
    for periods in grants.values():
        periods.sort()
        if (sum(start > now for start, _ in periods) > 1
                or any(previous[1] > center[0] for previous, center in zip(periods, periods[1:]))):
            raise ValueError("Invalid active memberships or renewal intervals.")


def require_tables(conn, expected):
    for table, required in expected.items():
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
        if not set(required.split()).issubset(columns):
            raise ValueError(f"Missing or incomplete {table} table. Restore the demo database before upgrading.")


def validate_pending_checkout_index(conn):
    index = conn.execute("""
        SELECT l."unique", l.partial, s.sql
        FROM pragma_index_list('membership_checkouts') l
        JOIN sqlite_schema s ON s.type='index' AND s.name=l.name
        WHERE l.name='one_pending_checkout'
    """).fetchone()
    columns = [row["name"] for row in conn.execute("PRAGMA index_info(one_pending_checkout)")]
    definition = " ".join((index["sql"] or "").lower().split()) if index else ""
    _, _, predicate = definition.partition(" where ")
    if (index is None or not index["unique"] or not index["partial"] or columns != ["user_id"]
            or predicate != PENDING_CHECKOUT.lower()):
        raise ValueError("Missing or invalid one_pending_checkout index.")


def validate_paid_periods(conn, *, receipt_dates):
    for row in conn.execute("""
        SELECT m.*, a.recorded_at, c.name, c.duration_days
        FROM simulated_settlements s
        JOIN memberships m ON m.id=s.membership_id
        JOIN payment_attempts a ON a.user_id=s.user_id AND a.attempt_id=s.attempt_id
        JOIN membership_checkouts c ON c.checkout_id=s.checkout_id
    """):
        # Settlement inserts a fresh membership ID after all periods that existed at purchase time.
        previous = conn.execute("SELECT * FROM memberships WHERE user_id=? AND id<?", (row["user_id"], row["id"]))
        try:
            now = instant(row["recorded_at"])
            days = row["duration_days"]
            if now.utcoffset() is None or type(days) is not int or not 1 <= days <= MAX_SAFE_INTEGER:
                raise ValueError
            expected = membership.renewal_interval(list(previous), now, days)
        except (BusinessError, ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Inconsistent simulated settlement period.") from exc
        if (row["valid_from"], row["valid_until"]) != expected or row["kind"] != row["name"]:
            raise ValueError("Inconsistent simulated settlement period.")

    if receipt_dates and conn.execute("""
        SELECT 1 FROM simulated_settlements s
        JOIN memberships m ON m.id=s.membership_id
        WHERE s.valid_from IS NOT m.valid_from OR s.valid_until IS NOT m.valid_until LIMIT 1
    """).fetchone():
        raise ValueError("Inconsistent simulated settlement receipt dates.")


def validate_current_purchase_schema(conn, *, receipt_dates=True):
    require_tables(conn, {
        "users": "id username password_hash role display_name status version",
        "sessions": "token_hash user_id csrf_hash csrf_token expires_at",
        "activities": "id name status version",
        "rooms": "id name status version",
        "trainers": "id name status version account_id",
        "catalog_creates": "admin_account_id kind request_id entry_id name",
        "trainings": "id activity_id trainer_id room_id starts_at ends_at capacity version",
        "training_creates": "account_id request_id trainer_id training_id fields response",
        "reservations": "id user_id training_id status created_at cancelled_at",
        "membership_plans": "plan_id plan_version name amount_minor currency duration_days selectable",
        "membership_checkouts": "checkout_id user_id request_id plan_id plan_version name amount_minor currency duration_days created_at abandoned_at settled_at",
        "payment_attempts": "user_id attempt_id checkout_id scenario recorded_at http_status failure_body",
        "simulated_settlements": ("settlement_id user_id attempt_id checkout_id membership_id"
                                  + (" valid_from valid_until" if receipt_dates else "")),
    })
    validate_pending_checkout_index(conn)
    bad_attempt = conn.execute("""
        SELECT 1 FROM payment_attempts a
        JOIN membership_checkouts c ON c.checkout_id=a.checkout_id
        LEFT JOIN simulated_settlements s ON s.user_id=a.user_id AND s.attempt_id=a.attempt_id
        LEFT JOIN memberships m ON m.id=s.membership_id
        WHERE (a.scenario='success'
               AND (s.settlement_id IS NULL OR c.settled_at IS NOT a.recorded_at
                    OR m.user_id != a.user_id OR m.status != 'active'))
           OR (a.scenario!='success' AND s.settlement_id IS NOT NULL)
        LIMIT 1
    """).fetchone()
    orphaned_checkout = conn.execute("""
        SELECT 1 FROM membership_checkouts c
        LEFT JOIN simulated_settlements s ON s.checkout_id=c.checkout_id
        WHERE c.settled_at IS NOT NULL AND s.settlement_id IS NULL LIMIT 1
    """).fetchone()
    if bad_attempt or orphaned_checkout:
        raise ValueError("Inconsistent simulated settlement history.")
    validate_paid_periods(conn, receipt_dates=receipt_dates)


def upgrade_accounts(conn, version):
    if version == "0.1.1":
        conn.execute("ALTER TABLE users ADD COLUMN display_name TEXT")
    old_sequence = conn.execute("SELECT seq FROM sqlite_sequence WHERE name='users'").fetchone()
    conn.execute("""
        CREATE TABLE users_inc02 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK (role IN ('client','trainer','reception','admin')),
            display_name TEXT,
            status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
            version INTEGER NOT NULL DEFAULT 1 CHECK (version BETWEEN 1 AND 9007199254740991)
        )
    """)
    conn.execute("""
        INSERT INTO users_inc02 (id,username,password_hash,role,display_name)
        SELECT id,username,password_hash,role,display_name FROM users
    """)
    conn.execute("DROP TABLE users")
    conn.execute("ALTER TABLE users_inc02 RENAME TO users")
    if old_sequence is not None:
        conn.execute("DELETE FROM sqlite_sequence WHERE name='users'")
        conn.execute("INSERT INTO sqlite_sequence(name,seq) VALUES ('users',?)", (old_sequence["seq"],))


def upgrade_catalog(conn):
    for table in ("activities", "trainers", "rooms"):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN status TEXT NOT NULL DEFAULT 'active' "
                     "CHECK (status IN ('active','inactive'))")
        conn.execute(f"ALTER TABLE {table} ADD COLUMN version INTEGER NOT NULL DEFAULT 1 "
                     "CHECK (version BETWEEN 1 AND 9007199254740991)")
    conn.execute("ALTER TABLE trainers ADD COLUMN account_id INTEGER REFERENCES users(id)")
    conn.execute("CREATE UNIQUE INDEX one_trainer_per_account ON trainers(account_id) WHERE account_id IS NOT NULL")
    conn.execute("""
        CREATE TABLE catalog_creates (
            admin_account_id INTEGER NOT NULL REFERENCES users(id),
            kind TEXT NOT NULL CHECK (kind IN ('trainers','activities','rooms')),
            request_id TEXT NOT NULL,
            entry_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            PRIMARY KEY (admin_account_id, kind, request_id)
        )
    """)


def validate_training_rows(conn):
    for training in conn.execute("""
        SELECT t.id, starts_at, ends_at, capacity,
               (SELECT COUNT(*) FROM reservations r WHERE r.training_id=t.id AND r.status='confirmed') AS occupied
        FROM trainings t
    """):
        capacity = training["capacity"]
        if type(capacity) is not int or not 1 <= capacity <= MAX_SAFE_INTEGER:
            raise ValueError(f'Training {training["id"]} capacity must be an integer from 1 to {MAX_SAFE_INTEGER}.')
        start, end = instant(training["starts_at"]), instant(training["ends_at"])
        if (start.utcoffset() is None or end.utcoffset() is None or start >= end
                or training["occupied"] > capacity):
            raise ValueError("Invalid training interval or occupancy in demo database.")


def upgrade_schedule(conn):
    conn.execute("ALTER TABLE trainings ADD COLUMN version INTEGER NOT NULL DEFAULT 1 "
                 "CHECK (version BETWEEN 1 AND 9007199254740991)")
    conn.execute("CREATE INDEX training_by_trainer ON trainings(trainer_id)")
    conn.execute("CREATE INDEX training_by_room ON trainings(room_id)")
    conn.execute("""
        CREATE TABLE training_creates (
            account_id INTEGER NOT NULL REFERENCES users(id),
            request_id TEXT NOT NULL,
            trainer_id INTEGER NOT NULL REFERENCES trainers(id),
            training_id INTEGER NOT NULL REFERENCES trainings(id),
            fields TEXT NOT NULL,
            response TEXT NOT NULL,
            PRIMARY KEY (account_id, request_id)
        )
    """)


def upgrade(path=DEFAULT_DB):
    with Database(path).transaction(write=True, rebuild_tables=True) as conn:
        metadata = {}
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='metadata'").fetchone():
            metadata = dict(conn.execute("SELECT key,value FROM metadata").fetchall())
        if metadata.get("application") != "POC-BOOKING":
            raise ValueError("Refusing to upgrade a database not owned by this demo")
        version = metadata.get("schema_version")
        if version not in (*LEGACY_VERSIONS, SCHEMA_VERSION):
            raise ValueError(f"Unsupported demo schema version: {version}")
        require_tables(conn, {
            "memberships": "id user_id kind status valid_from valid_until",
            "users": "id username password_hash role",
            "sessions": "token_hash user_id csrf_hash expires_at",
            "activities": "id name", "rooms": "id name", "trainers": "id name",
        })
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Demo database integrity check failed.")
        validate_training_rows(conn)
        validate_membership_rows(conn)
        if version == SCHEMA_VERSION:
            validate_current_purchase_schema(conn)
            require_tables(conn, {
                "notification_events": "id kind source_id source_version created_at training previous",
                "notifications": "id event_id account_id read_at",
            })
            notifications.validate_storage(conn)
            return False
        if version == "0.7.1":
            validate_current_purchase_schema(conn)
            notifications.create_storage(conn)
            conn.execute("UPDATE metadata SET value=? WHERE key='schema_version'", (SCHEMA_VERSION,))
            return True
        if version == "0.7.0":
            validate_current_purchase_schema(conn, receipt_dates=False)
        if version in ("0.1.1", "0.2.0"):
            upgrade_accounts(conn, version)
        if version in ("0.1.1", "0.2.0", "0.3.0"):
            upgrade_catalog(conn)
        if version in ("0.1.1", "0.2.0", "0.3.0", "0.4.0"):
            upgrade_schedule(conn)
        if version not in ("0.6.0", "0.7.0"):
            create_membership_choices(conn)
        if version != "0.7.0":
            upgrade_memberships(conn)
            create_purchase_records(conn)
        add_settlement_receipt_dates(conn)
        validate_current_purchase_schema(conn)
        notifications.create_storage(conn)
        conn.execute("UPDATE metadata SET value=? WHERE key='schema_version'", (SCHEMA_VERSION,))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    args = parser.parse_args()
    try:
        upgraded = upgrade(args.db)
    except ValueError as exc:
        parser.exit(1, f"Demo database migration refused: {exc}\n")
    except sqlite3.DatabaseError:
        parser.exit(1, "Cannot upgrade the local database. Check the file, permissions and schema.\n")
    print("Demo database upgraded." if upgraded else "Demo database is already current.")


if __name__ == "__main__":
    main()
