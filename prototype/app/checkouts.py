"""Own membership selections. Only abandonment can change a saved row."""
from . import auth, membership
from .db import stamp
from .errors import BusinessError
from .models import Checkout, Plan


def plan_view(row):
    return Plan(**{key: row[key] for key in Plan.model_fields})


def checkout_view(row, *, receipt=False):
    # The immutable snapshot plus creation time is the original POST receipt.
    abandoned = None if receipt else row["abandoned_at"]
    return Checkout(checkout_id=row["checkout_id"], request_id=row["request_id"],
                    plan=plan_view(row), created_at=row["created_at"], abandoned_at=abandoned,
                    status="abandoned" if abandoned else "pending")


def plans(db, cookie):
    with db.transaction() as conn:
        auth.authorize(conn, cookie, db.clock(), "client")
        rows = conn.execute("SELECT * FROM membership_plans WHERE selectable=1 ORDER BY plan_id")
        return {"items": [plan_view(row) for row in rows]}


def history(db, cookie):
    with db.transaction() as conn:
        now = db.clock()
        owner = auth.authorize(conn, cookie, now, "client")["id"]
        current = membership.membership_view(conn, owner, now)
        rows = conn.execute("SELECT * FROM membership_checkouts WHERE user_id=? ORDER BY checkout_id DESC",
                            (owner,))
        return {"memberships": [current] if current else [], "checkouts": [checkout_view(row) for row in rows]}


def owned(conn, owner, checkout_id):
    row = conn.execute("SELECT * FROM membership_checkouts WHERE user_id=? AND checkout_id=?",
                       (owner, checkout_id)).fetchone()
    if row is None:
        raise BusinessError(404, "checkout_not_found")
    return row


def detail(db, cookie, checkout_id):
    with db.transaction() as conn:
        owner = auth.authorize(conn, cookie, db.clock(), "client")["id"]
        return checkout_view(owned(conn, owner, checkout_id))


def writer(conn, cookie, csrf, now):
    session = auth.session_context(conn, cookie, now)
    owner = auth.require_access(session, "client")["id"]
    auth.require_csrf(session, csrf)
    return owner


def save(db, cookie, csrf, data):
    with db.transaction(write=True) as conn:
        owner = writer(conn, cookie, csrf, db.clock())
        prior = conn.execute("SELECT * FROM membership_checkouts WHERE user_id=? AND request_id=?",
                             (owner, data.request_id)).fetchone()
        if prior:
            if (prior["plan_id"], prior["plan_version"]) != (data.plan_id, data.plan_version):
                raise BusinessError(409, "create_request_conflict")
            return checkout_view(prior, receipt=True)

        row = conn.execute("SELECT * FROM membership_plans WHERE plan_id=? AND selectable=1",
                           (data.plan_id,)).fetchone()
        if not row:
            raise BusinessError(404, "plan_not_found")
        if row["plan_version"] != data.plan_version:
            raise BusinessError(409, "plan_changed")
        if conn.execute("SELECT 1 FROM membership_checkouts WHERE user_id=? AND abandoned_at IS NULL",
                        (owner,)).fetchone():
            raise BusinessError(409, "checkout_pending")

        now = db.clock()
        writer(conn, cookie, csrf, now)
        cursor = conn.execute("""
            INSERT INTO membership_checkouts
                (user_id,request_id,plan_id,plan_version,name,amount_minor,currency,duration_days,created_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (owner, data.request_id, row["plan_id"], row["plan_version"], row["name"],
              row["amount_minor"], row["currency"], row["duration_days"], stamp(now)))
        return checkout_view(owned(conn, owner, cursor.lastrowid))


def abandon(db, cookie, csrf, checkout_id):
    with db.transaction(write=True) as conn:
        owner = writer(conn, cookie, csrf, db.clock())
        row = owned(conn, owner, checkout_id)
        if row["abandoned_at"] is None:
            now = db.clock()
            writer(conn, cookie, csrf, now)
            conn.execute("UPDATE membership_checkouts SET abandoned_at=? WHERE user_id=? AND checkout_id=?",
                         (stamp(now), owner, checkout_id))
            row = owned(conn, owner, checkout_id)
        return checkout_view(row)
