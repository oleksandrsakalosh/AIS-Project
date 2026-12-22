"""Persist and project local simulated outcomes inside the checkout transaction."""
import json

from .db import stamp
from .errors import error_body
from .models import SuccessfulAttempt


OUTCOMES = {
    "success": ("settled", 201, None),
    "decline": ("declined", 402, "payment_declined"),
    "timeout": ("timed_out", 504, "gateway_timeout"),
}

ATTEMPTS = """
    SELECT a.*, c.amount_minor, c.currency, s.settlement_id, s.membership_id,
           s.valid_from, s.valid_until
    FROM payment_attempts a
    JOIN membership_checkouts c ON c.checkout_id=a.checkout_id
    LEFT JOIN simulated_settlements s ON s.user_id=a.user_id AND s.attempt_id=a.attempt_id
    WHERE a.user_id=?
"""


def recorded(conn, owner, attempt_id):
    return conn.execute(ATTEMPTS + " AND a.attempt_id=?", (owner, attempt_id)).fetchone()


def history(conn, owner):
    rows = conn.execute(ATTEMPTS + " ORDER BY a.recorded_at DESC, a.attempt_id DESC", (owner,))
    return [view(row) for row in rows]


def view(row):
    settlement = None
    if row["settlement_id"] is not None:
        settlement = {"settlement_id": row["settlement_id"], "id_clenstva": row["membership_id"],
                      "valid_from": row["valid_from"], "valid_until": row["valid_until"]}
    return {"attempt_id": row["attempt_id"], "checkout_id": row["checkout_id"],
            "simulated": True, "scenario": row["scenario"], "outcome": OUTCOMES[row["scenario"]][0],
            "amount_minor": row["amount_minor"], "currency": row["currency"],
            "recorded_at": row["recorded_at"], "settlement": settlement}


def receipt(row):
    if row["http_status"] == 201:
        return 201, SuccessfulAttempt.model_validate(view(row)).model_dump()
    return row["http_status"], json.loads(row["failure_body"])


def record(conn, owner, checkout_id, data, now):
    outcome, status, code = OUTCOMES[data.scenario]
    conn.execute("""
        INSERT INTO payment_attempts(user_id,attempt_id,checkout_id,scenario,recorded_at,http_status,failure_body)
        VALUES (?,?,?,?,?,?,?)
    """, (owner, data.attempt_id, checkout_id, data.scenario, stamp(now), status,
          json.dumps(error_body(code)) if code else None))
    return outcome


def settle(conn, owner, checkout_id, attempt_id, membership_id, start, end):
    conn.execute("""
        INSERT INTO simulated_settlements(user_id,attempt_id,checkout_id,membership_id,valid_from,valid_until)
        VALUES (?,?,?,?,?,?)
    """, (owner, attempt_id, checkout_id, membership_id, start, end))
