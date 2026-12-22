from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import Event
from uuid import uuid4

import pytest

from app import payments
from app.db import instant, stamp
from app.main import create_app
from app.migrate import upgrade
from app.seed import initialize
from conftest import book, code, remove_inc06_schema, remove_inc07_schema
from test_accounts import CLIENT, SIGNUP, login
from test_admin import admin, edit, find, parallel, provision, sign_in
from test_memberships import CHOICES, CURRENT, HISTORY, path, save, selection
from test_trainer_schedule import race_in_order


def new_client(demo):
    browser = demo.client()
    assert browser.post(SIGNUP, json=CLIENT).status_code == 201
    return browser, login(browser)["id"]


def attempt(scenario="success"):
    return {"attempt_id": str(uuid4()), "scenario": scenario}


def endpoint(choice, data=None):
    prefix = path(choice) + "/attempts"
    return prefix if data is None else prefix + "/" + data["attempt_id"]


def send(client, choice, data):
    return client.post(endpoint(choice), json=data)


def current(client):
    return client.get(CURRENT).json()["membership"]


def test_SC_Y01_Y02_purchase_failure_retry_and_booking(demo):
    client, owner = new_client(demo)
    assert current(client) is None
    choice = save(client, selection())
    declined, timed_out = attempt("decline"), attempt("timeout")
    for data, status, error, outcome in [
        (declined, 402, "payment_declined", "declined"),
        (timed_out, 504, "gateway_timeout", "timed_out"),
    ]:
        code(send(client, choice, data), status, error)
        summary = client.get(endpoint(choice, data)).json()
        assert summary["outcome"] == outcome and summary["settlement"] is None and summary["simulated"]
        assert client.get(path(choice)).json() == choice
        code(book(client, user=owner), 403, "membership_inactive")
    good = attempt()
    result = send(client, choice, good)
    assert result.status_code == 201
    receipt = result.json()
    grant = current(client)
    assert receipt["settlement"]["id_clenstva"] == grant["id_clenstva"]
    assert receipt["amount_minor"] == 3000 and receipt["currency"] == "EUR"
    assert grant["valid_from"] == stamp(demo.now)
    assert grant["valid_until"] == stamp(demo.now + timedelta(days=30))
    assert client.get("/reservations").json() == {"items": []}
    assert book(client, user=owner).status_code == 201
    assert client.get(endpoint(choice, good)).json() == receipt
    code(send(client, choice, declined), 402, "payment_declined")
    code(send(client, choice, timed_out), 504, "gateway_timeout")
    assert len(client.get(HISTORY).json()["attempts"]) == 3


def test_SC_Y03_Y04_renewal_handover_legacy_and_dst(demo):
    anna = demo.client("anna")
    before = current(anna)
    choice = save(anna, selection(2))
    code(send(anna, choice, attempt("decline")), 402, "payment_declined")
    assert current(anna) == before
    receipt = send(anna, choice, attempt()).json()
    grant = receipt["settlement"]
    assert receipt["amount_minor"] == 7500 and grant["valid_from"] == before["valid_until"]
    assert instant(grant["valid_until"]) - instant(grant["valid_from"]) == timedelta(days=90)
    assert current(anna) == before
    assert anna.get(HISTORY).json()["memberships"][0]["stav"] == "pending"
    successor = save(anna, selection())
    blocked = attempt()
    code(send(anna, successor, blocked), 409, "renewal_scheduled")
    code(anna.get(endpoint(successor, blocked)), 404, "attempt_not_found")
    end = instant(before["valid_until"])
    demo.clock.set(end - timedelta(microseconds=1))
    anna = demo.client("anna")
    assert current(anna) == before
    demo.clock.set(end)
    assert current(anna)["id_clenstva"] == grant["id_clenstva"]
    demo.clock.set(end + timedelta(microseconds=1))
    assert send(anna, successor, blocked).json()["settlement"]["valid_from"] == grant["valid_until"]

    demo.clock.set(datetime(2027, 3, 15, 12, 0, tzinfo=timezone.utc))
    cyril = demo.client("cyril")
    late = send(cyril, save(cyril, selection()), attempt()).json()["settlement"]
    assert late["valid_from"] == stamp(demo.clock())
    assert late["valid_until"].startswith("2027-04-14T12:00")
    demo.clock.set(demo.now)
    dana = demo.client("dana")
    pending = current(dana)
    assert pending["stav"] == "pending"
    assert send(dana, save(dana, selection()), attempt()).status_code == 201
    assert pending in dana.get(HISTORY).json()["memberships"]
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_from=?, valid_until=? WHERE user_id=2",
                     (stamp(demo.now + timedelta(days=1)), stamp(demo.now + timedelta(days=5))))
    boris = demo.client("boris")
    assert current(boris)["stav"] == "pending"
    code(send(boris, save(boris, selection()), attempt()), 409, "renewal_scheduled")
    code(book(boris, training=2, user=2), 403, "membership_inactive")


def test_SC_Y05_plan_change_withdrawal_and_original_receipts(demo):
    a = demo.client("anna")
    data = selection()
    choice = save(a, data)
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET amount_minor=3500,plan_version=2 WHERE plan_id=1")
    code(send(a, choice, attempt()), 409, "plan_changed")
    assert a.get(path(choice)).json() == choice
    code(a.post(CHOICES, json=selection()), 409, "plan_changed")
    assert a.delete(path(choice)).status_code == 200
    updated = {**selection(), "plan_version": 2}
    choice = save(a, updated)
    data = attempt()
    original = send(a, choice, data).json()
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET selectable=0 WHERE plan_id=1")
    assert save(a, updated) == choice
    assert a.get(path(choice)).json()["status"] == "settled"
    demo.clock.set(instant(original["settlement"]["valid_until"]))
    a = demo.client("anna")
    assert send(a, choice, data).json() == a.get(endpoint(choice, data)).json() == original
    withdrawn = save(a, selection(2))
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET selectable=0 WHERE plan_id=2")
    code(send(a, withdrawn, attempt()), 404, "plan_not_found")


def test_SC_Y06_Y07_access_validation_and_association(demo, admin):
    a, b = demo.client("anna"), demo.client("boris")
    choice = save(a, selection())
    data = attempt()
    bad_id = CHOICES + "/bad/attempts"
    admin_user = admin
    provision(admin_user, "front.desk", "reception")
    for actor, status, error in [
        (demo.client(), 401, "unauthorized"), (demo.client("trener"), 403, "forbidden"),
        (admin_user, 403, "forbidden"), (sign_in(demo, "front.desk"), 403, "forbidden"),
    ]:
        code(actor.post(bad_id, content="{"), status, error)
        code(actor.get(endpoint(choice, data)), status, error)
    code(a.post(bad_id, content="{", headers={"X-CSRF-Token": "bad"}), 403, "csrf_invalid")
    code(a.post(bad_id, json=data), 422, "validation")
    code(a.post(CHOICES + "/9007199254740992/attempts", json=data), 422, "validation")
    code(a.get(endpoint(choice) + "/invalid"), 422, "validation")
    code(a.get(endpoint(choice, data) + "?owner=1"), 422, "validation")
    code(a.request("GET", endpoint(choice, data), json={}), 422, "validation")
    for payload in [{**data, "amount_minor": 1}, {**data, "status": "settled"},
                    {**data, "user_id": 1}, {**data, "attempt_id": "bad"},
                    {**data, "scenario": "settled"}, {"attempt_id": data["attempt_id"]}]:
        code(send(a, choice, payload), 422, "validation")
    for raw in [b"\xff", b'{"scenario":"decline","scenario":"success"}', b'{']:
        code(a.post(endpoint(choice), content=raw, headers={"Content-Type": "application/json"}),
             422, "validation")
    code(a.post(endpoint(choice), content="{}", headers={"Content-Type": "text/plain"}), 422, "validation")
    assert not a.get(HISTORY).json()["attempts"]
    assert send(a, choice, data).status_code == 201
    other = save(a, selection())
    code(a.get(endpoint(other, data)), 404, "attempt_not_found")
    code(send(a, other, data), 409, "attempt_conflict")
    code(send(a, choice, {**data, "scenario": "decline"}), 409, "attempt_conflict")
    foreign = b.get(endpoint(choice, data))
    absent = b.get(endpoint({**choice, "checkout_id": 999}, data))
    assert foreign.status_code == absent.status_code == 404 and foreign.json() == absent.json()
    assert not b.get(HISTORY).json()["attempts"]
    assert send(b, save(b, selection()), data).status_code == 201


@pytest.mark.parametrize("scenario,status", [("success", 201), ("decline", 402), ("timeout", 504)])
def test_SC_Y08_identical_concurrent_attempts(demo, scenario, status):
    a, b = demo.client("anna"), demo.client("anna")
    choice = save(a, selection())
    data = attempt(scenario)
    first, second = parallel(lambda: send(a, choice, data), lambda: send(b, choice, data))
    assert first.status_code == second.status_code == status and first.json() == second.json()
    summary = a.get(HISTORY).json()
    assert len(summary["attempts"]) == 1
    assert len(summary["memberships"]) == (2 if status == 201 else 1)


def test_SC_Y08_different_success_keys_and_successor(demo):
    a, b = demo.client("anna"), demo.client("anna")
    choice = save(a, selection())
    first, second = attempt(), attempt()
    results = parallel(lambda: send(a, choice, first), lambda: send(b, choice, second))
    assert sorted(result.status_code for result in results) == [201, 409]
    winner = next(result.json() for result in results if result.status_code == 201)
    loser = next(result for result in results if result.status_code == 409)
    code(loser, 409, "checkout_settled")
    successor = save(a, selection())
    demo.clock.set(instant(winner["settlement"]["valid_from"]))
    a, b = demo.client("anna"), demo.client("anna")
    replay, next_result = parallel(
        lambda: send(a, choice, {**first, "attempt_id": winner["attempt_id"]}),
        lambda: send(b, successor, attempt()),
    )
    assert replay.json() == winner and next_result.status_code == 201
    assert len(a.get(HISTORY).json()["attempts"]) == 2


@pytest.mark.parametrize("decline_first", [False, True])
def test_SC_Y08_decline_and_success_serialize(demo, monkeypatch, decline_first):
    a, b = demo.client("anna"), demo.client("anna")
    choice = save(a, selection())
    decline_key, success_key = attempt("decline"), attempt()
    decline = lambda: send(a, choice, decline_key)
    success = lambda: send(b, choice, success_key)
    if decline_first:
        declined, paid = race_in_order(demo, monkeypatch, decline, success)
        code(declined, 402, "payment_declined")
        assert a.get(endpoint(choice, decline_key)).json()["outcome"] == "declined"
    else:
        paid, declined = race_in_order(demo, monkeypatch, success, decline)
        code(declined, 409, "checkout_settled")
        code(a.get(endpoint(choice, decline_key)), 404, "attempt_not_found")
    assert paid.status_code == 201
    assert len(b.get(HISTORY).json()["memberships"]) == 2


@pytest.mark.parametrize("settle_first", [False, True])
def test_SC_Y09_abandonment_race(demo, monkeypatch, settle_first):
    a, b = demo.client("anna"), demo.client("anna")
    data = attempt()
    choice = save(a, selection())
    fail = attempt("decline")
    code(send(a, choice, fail), 402, "payment_declined")
    purchase = lambda: send(a, choice, data)
    abandon = lambda: b.delete(path(choice))
    if settle_first:
        accepted, denied = race_in_order(demo, monkeypatch, purchase, abandon)
        assert accepted.status_code == 201
        code(denied, 409, "checkout_settled")
    else:
        accepted, denied = race_in_order(demo, monkeypatch, abandon, purchase)
        assert accepted.status_code == 200
        code(denied, 409, "checkout_abandoned")
        assert a.delete(path(choice)).json() == accepted.json()
    code(send(a, choice, fail), 402, "payment_declined")
    assert a.get(endpoint(choice, fail)).json()["outcome"] == "declined"
    successor = save(a, selection())
    assert a.get(path(successor)).json()["status"] == "pending"


@pytest.mark.parametrize("table,action,scenario", [
    ("payment_attempts", "INSERT", "timeout"),
    ("memberships", "INSERT", "success"),
    ("simulated_settlements", "INSERT", "success"),
    ("membership_checkouts", "UPDATE", "success"),
])
def test_SC_Y11_atomic_rollback(demo, table, action, scenario):
    a = demo.client("anna")
    item, data = save(a, selection()), attempt(scenario)
    before = a.get(HISTORY).json()
    with demo.db.transaction(write=True) as conn:
        conn.execute(f"CREATE TRIGGER refusal BEFORE {action} ON {table} "
                     "BEGIN SELECT RAISE(ABORT,'private payload'); END")
    response = send(a, item, data)
    code(response, 500, "internal_error")
    assert "private payload" not in response.text and a.get(HISTORY).json() == before
    code(a.get(endpoint(item, data)), 404, "attempt_not_found")
    with demo.db.transaction(write=True) as conn:
        conn.execute("DROP TRIGGER refusal")
    assert send(a, item, data).status_code == (201 if scenario == "success" else 504)


def test_SC_Y11_commit_failure_and_exhausted_lock(demo):
    a = demo.client("anna")
    item, data = save(a, selection()), attempt()
    before = a.get(HISTORY).json()
    demo.db.lock_timeout = 0
    with demo.db.transaction(write=True):
        code(send(a, item, data), 503, "storage_unavailable")
    with demo.db.transaction(write=True) as conn:
        conn.execute("""
            CREATE TABLE commit_guard(
                user_id INTEGER REFERENCES users(id) DEFERRABLE INITIALLY DEFERRED
            )
        """)
        conn.execute("""
            CREATE TRIGGER reject_commit AFTER UPDATE OF settled_at ON membership_checkouts
            BEGIN INSERT INTO commit_guard VALUES (99999); END
        """)
    code(send(a, item, data), 500, "internal_error")
    assert a.get(HISTORY).json() == before
    code(a.get(endpoint(item, data)), 404, "attempt_not_found")
    with demo.db.transaction() as conn:
        for table in ("commit_guard", "payment_attempts", "simulated_settlements"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0


@pytest.mark.parametrize("purchase_first", [False, True])
def test_SC_Y12_disable_race(demo, admin, monkeypatch, purchase_first):
    a, root = demo.client("anna"), admin
    account = find(root, "anna")
    choice, data = save(a, selection()), attempt()
    purchase = lambda: send(a, choice, data)
    disable = lambda: edit(root, account, status="disabled")
    if purchase_first:
        paid, disabled = race_in_order(demo, monkeypatch, purchase, disable)
        assert paid.status_code == 201
    else:
        disabled, paid = race_in_order(demo, monkeypatch, disable, purchase)
        code(paid, 401, "unauthorized")
    assert disabled.status_code == 200
    code(send(a, choice, data), 401, "unauthorized")
    assert edit(root, disabled.json(), status="active").status_code == 200
    code(a.get(endpoint(choice, data)), 401, "unauthorized")
    fresh = demo.client("anna")
    assert fresh.get(endpoint(choice, data)).status_code == (200 if purchase_first else 404)


def test_SC_Y12_logout_revokes_attempt_replay(demo, monkeypatch):
    a = demo.client("anna")
    choice, data = save(a, selection()), attempt()
    assert send(a, choice, data).status_code == 201
    with demo.client("anna") as stale:
        stale.cookies.update(a.cookies)
        stale.headers["X-CSRF-Token"] = a.headers["X-CSRF-Token"]
        logout, retry = race_in_order(demo, monkeypatch, lambda: a.post("/logout"),
                                     lambda: send(stale, choice, data))
        assert logout.status_code == 204
        code(retry, 401, "unauthorized")
    assert len(demo.client("anna").get(HISTORY).json()["attempts"]) == 1


@pytest.mark.parametrize("purchase_first", [False, True])
def test_SC_Y13_first_purchase_booking_order(demo, monkeypatch, purchase_first):
    a, owner = new_client(demo)
    choice, data = save(a, selection()), attempt()
    purchase = lambda: send(a, choice, data)
    booking = lambda: book(a, user=owner)
    if purchase_first:
        paid, booked = race_in_order(demo, monkeypatch, purchase, booking)
        assert booked.status_code == 201
    else:
        booked, paid = race_in_order(demo, monkeypatch, booking, purchase)
        code(booked, 403, "membership_inactive")
        assert a.get("/reservations").json() == {"items": []}
    assert paid.status_code == 201


@pytest.mark.parametrize("renewed", [False, True])
def test_SC_Y13_booking_across_expiry_during_write_wait(demo, monkeypatch, renewed):
    a = demo.client("anna")
    expiry = demo.now + timedelta(seconds=2)
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_until=? WHERE user_id=1", (stamp(expiry),))
    if renewed:
        assert send(a, save(a, selection()), attempt()).status_code == 201
    waiting = Event()
    transaction = demo.db.transaction

    @contextmanager
    def observe(*, write=False, **kwargs):
        if write:
            waiting.set()
        with transaction(write=write, **kwargs) as conn:
            yield conn

    monkeypatch.setattr(demo.db, "transaction", observe)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with transaction(write=True):
            requested = pool.submit(book, a)
            assert waiting.wait(5)
            demo.clock.set(expiry)
        response = requested.result(timeout=5)
    if renewed:
        assert response.status_code == 201
        assert current(a)["valid_from"] == stamp(expiry)
    else:
        code(response, 403, "membership_inactive")


def test_SC_Y13_settlement_recalculates_across_expiry_before_commit(demo, monkeypatch):
    a = demo.client("anna")
    expiry = demo.now + timedelta(seconds=2)
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_until=? WHERE user_id=1", (stamp(expiry),))
    record = payments.record
    after_expiry = expiry + timedelta(seconds=1)

    def move_clock(*args):
        result = record(*args)
        demo.clock.set(after_expiry)
        return result

    monkeypatch.setattr(payments, "record", move_clock)
    result = send(a, save(a, selection()), attempt())
    assert result.status_code == 201
    assert result.json()["recorded_at"] == result.json()["settlement"]["valid_from"] == stamp(after_expiry)
    history = a.get(HISTORY).json()
    assert len(history["attempts"]) == 1 and len(history["memberships"]) == 2


def test_SC_Y15_upgrade_06_restart_and_reset(demo):
    a = demo.client("anna")
    old = save(a, selection())
    a.delete(path(old))
    data = selection(2)
    pending = save(a, data)
    snapshot = a.get(HISTORY).json()
    with demo.db.transaction(write=True) as conn:
        remove_inc06_schema(conn)
        conn.execute("UPDATE metadata SET value='0.6.0' WHERE key='schema_version'")
        conn.execute("UPDATE sqlite_sequence SET seq=70 WHERE name='memberships'")
    assert upgrade(demo.path)
    assert a.get(HISTORY).json() == snapshot
    assert save(a, data) == pending
    key = attempt()
    outcome = send(a, pending, key).json()
    assert outcome["settlement"]["id_clenstva"] == 71
    assert not initialize(demo.path) and not upgrade(demo.path)
    reopened = demo.client("anna", application=create_app(demo.path, demo.clock))
    assert send(reopened, pending, key).json() == reopened.get(endpoint(pending, key)).json() == outcome
    assert initialize(demo.path, reset=True, now=demo.now)
    assert demo.client("anna").get(HISTORY).json()["attempts"] == []


def test_SC_Y15_broken_purchase_history_refused_on_migration_rerun(demo):
    with demo.db.transaction(write=True) as conn:
        conn.execute("DROP TABLE simulated_settlements")
        before = list(conn.iterdump())
    with pytest.raises(ValueError, match="simulated_settlements"):
        upgrade(demo.path)
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == before


def test_SC_Y15_changed_paid_period_does_not_change_receipt(demo):
    browser, _ = new_client(demo)
    choice, data = save(browser, selection()), attempt()
    receipt = send(browser, choice, data).json()
    grant = receipt["settlement"]
    wrong_end = stamp(instant(grant["valid_until"]) + timedelta(days=1))
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_until=? WHERE id=?", (wrong_end, grant["id_clenstva"]))
        before = list(conn.iterdump())

    with pytest.raises(ValueError, match="Inconsistent simulated settlement"):
        upgrade(demo.path)
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == before
    assert browser.get(endpoint(choice, data)).json() == send(browser, choice, data).json() == receipt


@pytest.mark.parametrize("damage", ["none", "length", "start"])
def test_SC_Y15_upgrade_070_validates_before_copying_receipt_dates(demo, damage):
    browser = demo.client("anna")
    choice, data = save(browser, selection()), attempt()
    receipt = send(browser, choice, data).json()
    grant = receipt["settlement"]
    with demo.db.transaction(write=True) as conn:
        remove_inc07_schema(conn)
        conn.execute("ALTER TABLE simulated_settlements DROP COLUMN valid_from")
        conn.execute("ALTER TABLE simulated_settlements DROP COLUMN valid_until")
        conn.execute("UPDATE metadata SET value='0.7.0' WHERE key='schema_version'")
        if damage != "none":
            day = timedelta(days=1)
            wrong_end = stamp(instant(grant["valid_until"]) + day)
            start = stamp(instant(grant["valid_from"]) + day) if damage == "start" else grant["valid_from"]
            conn.execute("UPDATE memberships SET valid_from=?,valid_until=? WHERE id=?",
                         (start, wrong_end, grant["id_clenstva"]))
        before = list(conn.iterdump())

    if damage != "none":
        with pytest.raises(ValueError, match="Inconsistent simulated settlement"):
            upgrade(demo.path)
        with demo.db.transaction() as conn:
            assert list(conn.iterdump()) == before
    else:
        assert upgrade(demo.path) and not upgrade(demo.path)
        assert browser.get(endpoint(choice, data)).json() == send(browser, choice, data).json() == receipt


@pytest.mark.parametrize("replacement", [
    None,
    "CREATE INDEX one_pending_checkout ON membership_checkouts(user_id) "
    "WHERE abandoned_at IS NULL AND settled_at IS NULL",
    "CREATE UNIQUE INDEX one_pending_checkout ON membership_checkouts(checkout_id) "
    "WHERE abandoned_at IS NULL AND settled_at IS NULL",
    "CREATE UNIQUE INDEX one_pending_checkout ON membership_checkouts(user_id) WHERE abandoned_at IS NULL",
    "CREATE UNIQUE INDEX one_pending_checkout ON membership_checkouts(user_id)",
])
def test_SC_Y15_missing_or_incorrect_pending_index_refused(demo, replacement):
    with demo.db.transaction(write=True) as conn:
        conn.execute("DROP INDEX one_pending_checkout")
        if replacement:
            conn.execute(replacement)
        before = list(conn.iterdump())
    with pytest.raises(ValueError, match="one_pending_checkout"):
        upgrade(demo.path)
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == before
