"""Own membership selections and their purchase lifecycle."""
from . import auth, membership, payments
from .db import instant, stamp
from .errors import BusinessError
from .models import Checkout, Plan


def plan_view(row):
    return Plan(**{key: row[key] for key in Plan.model_fields})


def checkout_view(row, *, receipt=False):
    # The immutable snapshot plus creation time is the original POST receipt.
    abandoned = None if receipt else row["abandoned_at"]
    settled = None if receipt else row["settled_at"]
    return Checkout(checkout_id=row["checkout_id"], request_id=row["request_id"],
                    plan=plan_view(row), created_at=row["created_at"], abandoned_at=abandoned,
                    status="abandoned" if abandoned else "settled" if settled else "pending")


def plans(db, cookie):
    with db.transaction() as conn:
        auth.authorize(conn, cookie, db.clock(), "client")
        rows = conn.execute("SELECT * FROM membership_plans WHERE selectable=1 ORDER BY plan_id")
        return {"items": [plan_view(row) for row in rows]}


def history(db, cookie):
    with db.transaction() as conn:
        now = db.clock()
        owner = auth.authorize(conn, cookie, now, "client")["id"]
        rows = conn.execute("SELECT * FROM membership_checkouts WHERE user_id=? ORDER BY checkout_id DESC",
                            (owner,))
        return {"memberships": [membership.view(row, now) for row in membership.periods(conn, owner)],
                "checkouts": [checkout_view(row) for row in rows], "attempts": payments.history(conn, owner)}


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
        if conn.execute("SELECT 1 FROM membership_checkouts WHERE user_id=? "
                        "AND abandoned_at IS NULL AND settled_at IS NULL",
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
        if row["settled_at"] is not None:
            raise BusinessError(409, "checkout_settled")
        if row["abandoned_at"] is None:
            now = db.clock()
            writer(conn, cookie, csrf, now)
            conn.execute("UPDATE membership_checkouts SET abandoned_at=? WHERE user_id=? AND checkout_id=?",
                         (stamp(now), owner, checkout_id))
            row = owned(conn, owner, checkout_id)
        return checkout_view(row)


class RenewalBoundaryCrossed(Exception):
    """Recalculate settlement if the active period expired during the write."""


def simulate(db, cookie, csrf, checkout_id, data):
    try:
        return write_attempt(db, cookie, csrf, checkout_id, data)
    except RenewalBoundaryCrossed:
        try:
            return write_attempt(db, cookie, csrf, checkout_id, data)
        except RenewalBoundaryCrossed as exc:
            raise BusinessError(503, "storage_unavailable") from exc


def write_attempt(db, cookie, csrf, checkout_id, data):
    with db.transaction(write=True) as conn:
        owner = writer(conn, cookie, csrf, db.clock())
        checkout = owned(conn, owner, checkout_id)
        prior = payments.recorded(conn, owner, data.attempt_id)
        if prior is not None:
            writer(conn, cookie, csrf, db.clock())
            if prior["checkout_id"] != checkout_id or prior["scenario"] != data.scenario:
                raise BusinessError(409, "attempt_conflict")
            return payments.receipt(prior)
        if checkout["abandoned_at"] is not None:
            raise BusinessError(409, "checkout_abandoned")
        if checkout["settled_at"] is not None:
            raise BusinessError(409, "checkout_settled")
        plan = conn.execute("SELECT * FROM membership_plans WHERE plan_id=? AND selectable=1",
                            (checkout["plan_id"],)).fetchone()
        if plan is None:
            raise BusinessError(404, "plan_not_found")
        if any(plan[key] != checkout[key] for key in Plan.model_fields):
            raise BusinessError(409, "plan_changed")
        terms = plan_view(checkout)
        rows = membership.periods(conn, owner)
        now = db.clock()
        writer(conn, cookie, csrf, now)
        start, end = membership.renewal_interval(rows, now, terms.duration_days)
        outcome = payments.record(conn, owner, checkout_id, data, now)
        if outcome == "settled":
            membership_id = membership.add_grant(conn, owner, terms.name, start, end)
            payments.settle(conn, owner, checkout_id, data.attempt_id, membership_id, start, end)
            conn.execute("UPDATE membership_checkouts SET settled_at=? WHERE checkout_id=?",
                         (stamp(now), checkout_id))
        receipt = payments.receipt(payments.recorded(conn, owner, data.attempt_id))
        final_now = db.clock()
        writer(conn, cookie, csrf, final_now)
        boundary = instant(start)
        if outcome == "settled" and now < boundary <= final_now:
            raise RenewalBoundaryCrossed
        return receipt


def attempt_detail(db, cookie, checkout_id, attempt_id):
    with db.transaction() as conn:
        owner = auth.authorize(conn, cookie, db.clock(), "client")["id"]
        owned(conn, owner, checkout_id)
        row = payments.recorded(conn, owner, attempt_id)
        if row is None or row["checkout_id"] != checkout_id:
            raise BusinessError(404, "attempt_not_found")
        return payments.view(row)
