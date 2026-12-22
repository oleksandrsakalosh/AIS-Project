"""Membership periods and the shared effective-membership rule."""
from datetime import timedelta

from .db import instant, stamp
from .errors import BusinessError


def effective_state(membership, now):
    if now < instant(membership["valid_from"]):
        return "pending"
    if now >= instant(membership["valid_until"]):
        return "expired"
    return membership["status"]


def periods(conn, user_id):
    rows = conn.execute("SELECT * FROM memberships WHERE user_id=?", (user_id,))
    return sorted(rows, key=lambda row: (instant(row["valid_from"]), row["id"]), reverse=True)


def effective_grant(rows, now):
    active = [row for row in rows if effective_state(row, now) == "active"]
    if len(active) > 1:
        raise BusinessError(500, "internal_error")
    return active[0] if active else None


def renewal_interval(rows, now, days):
    active = effective_grant(rows, now)
    if any(row["status"] == "active" and instant(row["valid_from"]) > now for row in rows):
        raise BusinessError(409, "renewal_scheduled")
    start = instant(active["valid_until"]) if active else now
    try:
        end = start + timedelta(days=days)
    except OverflowError as exc:
        raise BusinessError(500, "internal_error") from exc
    return stamp(start), stamp(end)


def add_grant(conn, owner, name, start, end):
    return conn.execute(
        "INSERT INTO memberships(user_id,kind,status,valid_from,valid_until) VALUES (?,?,'active',?,?)",
        (owner, name, start, end),
    ).lastrowid


def view(row, now):
    return {"id_clenstva": row["id"], "typ": row["kind"], "stav": effective_state(row, now),
            "valid_from": row["valid_from"], "valid_until": row["valid_until"]}


def membership_view(conn, user_id, now):
    rows = periods(conn, user_id)
    if not rows:
        return None
    active = effective_grant(rows, now)
    if active:
        return view(active, now)
    pending = [row for row in rows if effective_state(row, now) == "pending"]
    if pending:
        row = min(pending, key=lambda row: (
            row["status"] != "active", instant(row["valid_from"]), -row["id"]))
    else:
        row = max(rows, key=lambda row: (instant(row["valid_until"]), row["id"]))
    return view(row, now)
