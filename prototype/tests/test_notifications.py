from contextlib import contextmanager
from datetime import timedelta
import sqlite3

import pytest

from app import notifications
from app.auth import COOKIE, digest
from app.db import stamp
from app.errors import BusinessError
from app.main import create_app
from app.migrate import SCHEMA_VERSION, upgrade
from app.seed import initialize
from conftest import book, code, count, remove_inc07_schema
from test_admin import admin, edit, find, parallel, provision, sign_in
from test_catalog import change, items
from test_trainer_schedule import get_schedule, link, payload, publish, race_in_order, update


INBOX = "/api/notifications"


@pytest.fixture
def trainer(demo, admin):
    return link(demo, admin, 1, "trener")


def inbox(browser):
    response = browser.get(INBOX)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["unread_count"] == sum(row["read_at"] is None for row in data["items"])
    return data["items"]


def mark(browser, notice_id, **kwargs):
    return browser.put(f"{INBOX}/{notice_id}/read", **kwargs)


def newest(browser, kind):
    return next(row for row in inbox(browser) if row["kind"] == kind)


def reservation(browser, training=1, user=1):
    response = book(browser, training, user)
    assert response.status_code == 201, response.text
    assert response.json()["stav"] == "confirmed"
    return response.json()["id_rezervacie"]


def event_rows(demo):
    with demo.db.transaction() as conn:
        return [tuple(row) for row in conn.execute(
            "SELECT kind, source_id, source_version FROM notification_events ORDER BY id")]


def test_SC_N01_inbox_and_independent_read_state(demo, admin):
    anna, boris, dana, unlinked = [demo.client(name) for name in ("anna", "boris", "dana", "trener")]
    for browser in (anna, dana, unlinked):
        response = browser.get("/inbox")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert 'lang="sk"' in response.text and 'Oznámenia' in response.text
        assert inbox(browser) == []
    trainer = link(demo, admin, 1, "trener")
    reservation(anna)
    client_item, = inbox(anna)
    trainer_item, = inbox(trainer)
    assert inbox(boris) == [] and inbox(anna) == [client_item]
    assert set(client_item) == {"notification_id", "kind", "created_at", "read_at", "training", "previous"}
    assert set(client_item["training"]) == {"id_treningu", "aktivita", "priestor", "starts_at", "ends_at", "capacity"}
    assert client_item["kind"] == "reservation_confirmed" and client_item["previous"] is None
    assert client_item["notification_id"] != trainer_item["notification_id"]
    assert client_item["read_at"] is trainer_item["read_at"] is None
    assert mark(anna, client_item["notification_id"]).json()["read_at"] == stamp(demo.now)
    assert inbox(anna)[0]["read_at"] and inbox(trainer)[0]["read_at"] is None


def test_SC_N02_refusals_precede_input_and_hide_foreign_items(demo, admin, trainer):
    anon, anna, boris = [demo.client(name) for name in (None, "anna", "boris")]
    assert anon.get("/inbox", follow_redirects=False).headers["location"] == "/login"
    assert provision(admin, "reception.test", "reception").status_code == 201
    for staff in (admin, sign_in(demo, "reception.test")):
        assert staff.get("/inbox", follow_redirects=False).headers["location"] == "/staff"
        assert 'href="/inbox"' not in staff.get("/staff").text
        code(mark(staff, "-1", content="{}", headers={"X-CSRF-Token": "bad"}), 403, "forbidden")
        code(staff.get(INBOX), 403, "forbidden")
    code(mark(anon, "-1", content="{}", headers={"X-CSRF-Token": "bad"}), 401, "unauthorized")
    code(mark(anna, "-1", content="{}", headers={"X-CSRF-Token": "bad"}), 403, "csrf_invalid")
    for invalid_id in ("-1", "+1", 0, "0.1", "abc", 9007199254740992):
        code(mark(anna, invalid_id), 422, "validation")
    code(mark(anna, 1, content="{}"), 422, "validation")
    code(anna.get(INBOX + "?account_id=1"), 422, "validation")
    code(anna.request("GET", INBOX, content=b"{}"), 422, "validation")
    reservation(anna)
    foreign = mark(anna, inbox(trainer)[0]["notification_id"])
    code(foreign, 404, "notification_not_found")
    assert foreign.json() == mark(anna, 100).json() == mark(boris, inbox(anna)[0]["notification_id"]).json()
    assert inbox(anna)[0]["read_at"] is None and inbox(trainer)[0]["read_at"] is None


def test_SC_N03_and_N07_duplicate_requests_and_independent_connections(demo, trainer):
    anna, second_anna, boris = [demo.client(name) for name in ("anna", "anna", "boris")]
    winner, loser = sorted(response.status_code for response in parallel(
        lambda: book(anna, 2), lambda: book(boris, 2, 2)))
    assert (winner, loser) == (201, 409) and count(demo, 2) == 1
    assert len(event_rows(demo)) == 1
    outcomes = parallel(lambda: book(anna), lambda: book(second_anna))
    assert sorted(response.status_code for response in outcomes) == [201, 409]
    res_id = next(response.json()["id_rezervacie"] for response in outcomes if response.status_code == 201)
    note_id = newest(anna, "reservation_confirmed")["notification_id"]
    marks = parallel(lambda: mark(anna, note_id), lambda: mark(second_anna, note_id))
    assert all(response.status_code == 200 for response in marks)
    assert marks[0].json() == marks[1].json()
    cancelled = parallel(lambda: anna.delete(f"/reservations/{res_id}"),
                         lambda: second_anna.delete(f"/reservations/{res_id}"))
    assert all(response.status_code == 200 for response in cancelled)
    assert len(event_rows(demo)) == 3 and event_rows(demo)[-1] == ("reservation_cancelled", res_id, 0)
    assert newest(anna, "reservation_cancelled")["read_at"] is None
    demo.clock.set(demo.now + timedelta(hours=1))
    assert mark(anna, note_id).json() == marks[0].json()
    training = get_schedule(trainer)["items"][0]
    other_trainer_session = demo.client("trener")
    edits = parallel(lambda: update(trainer, training, capacity=4),
                     lambda: update(other_trainer_session, training, capacity=5))
    assert sorted(response.status_code for response in edits) == [200, 409]
    assert event_rows(demo)[-1] == ("training_changed", training["id_treningu"], 2)


def test_SC_N04_first_cancel_and_rebook(demo, trainer):
    anna, cyril = demo.client("anna"), demo.client("cyril")
    old_id = reservation(anna)
    assert anna.delete(f"/reservations/{old_id}").status_code == 200
    new_id = reservation(anna)
    assert old_id != new_id
    assert anna.delete(f"/reservations/{old_id}").json() == {"id_rezervacie": old_id, "stav": "cancelled"}
    assert cyril.delete("/reservations/3").json()["stav"] == "cancelled"
    assert [row["kind"] for row in inbox(cyril)] == ["reservation_cancelled"]
    demo.clock.set(demo.now + timedelta(days=1))
    anna = demo.client("anna")
    assert anna.delete(f"/reservations/{old_id}").status_code == 200
    code(anna.delete(f"/reservations/{new_id}"), 409, "training_started")
    assert event_rows(demo) == [("reservation_confirmed", old_id, 0), ("reservation_cancelled", old_id, 0),
                                ("reservation_confirmed", new_id, 0), ("reservation_cancelled", 3, 0)]


def test_SC_N05_and_N06_meaningful_edits_and_historical_facts(demo, admin, trainer):
    anna, boris = demo.client("anna"), demo.client("boris")
    data = payload(demo)
    training = publish(trainer, data)
    assert publish(trainer, data) == training and inbox(trainer) == []
    changed = update(trainer, training, room_id=2, activity_id=2, capacity=4)
    assert changed.status_code == 200
    assert newest(trainer, "training_changed")["previous"] == {
        "priestor": "Sála A", "aktivita": "Funkčný tréning", "capacity": 3
    }
    training = changed.json()
    tid = training["id_treningu"]
    anna_id, boris_id = reservation(anna, tid), reservation(boris, tid, 2)
    assert boris.delete(f"/reservations/{boris_id}").status_code == 200
    events = event_rows(demo)
    assert update(trainer, training).status_code == 200
    code(update(trainer, training, room_id=1), 409, "training_details_locked")
    code(book(anna, tid), 409, "duplicate_reservation")
    code(book(demo.client("dana"), tid, 4), 403, "membership_inactive")
    assert event_rows(demo) == events
    for capacity in (5, 1):
        response = update(trainer, training, capacity=capacity)
        assert response.status_code == 200
        training = response.json()
    for browser in (anna, trainer):
        assert newest(browser, "training_changed")["previous"] == {"capacity": 5}
    assert all(item["kind"] != "training_changed" for item in inbox(boris))
    assert anna.delete(f"/reservations/{anna_id}").status_code == 200
    code(update(trainer, training, room_id=1), 409, "training_details_locked")
    assert update(trainer, training, capacity=2).status_code == 200
    assert newest(trainer, "training_changed")["previous"] == {"capacity": 1}
    assert newest(anna, "training_changed")["previous"] == {"capacity": 5}
    room = next(room for room in items(admin, "rooms") if room["id"] == 2)
    events = event_rows(demo)
    assert change(admin, "rooms", room, "name", name="Nový názov").status_code == 200
    assert next(row for row in anna.get("/trainings").json()["items"] if row["id_treningu"] == tid)["priestor"] == "Nový názov"
    assert newest(anna, "training_changed")["training"]["priestor"] == "Štúdio B"
    assert event_rows(demo) == events


@pytest.mark.parametrize("first", ["booking", "edit", "cancel"])
def test_SC_N08_snapshot_matches_order(demo, trainer, monkeypatch, first):
    anna = demo.client("anna")
    training = get_schedule(trainer)["items"][0]
    if first == "cancel":
        res_id = reservation(anna)
        action = lambda: anna.delete(f"/reservations/{res_id}")
    else:
        action = lambda: book(anna)
    save = lambda: update(trainer, training, capacity=4)
    actions = [save, action] if first == "edit" else [action, save]
    assert all(result.status_code in (200, 201) for result in race_in_order(demo, monkeypatch, *actions))
    assert any(row["kind"] == "training_changed" for row in inbox(anna)) == (first == "booking")
    assert newest(demo.client("boris"), "training_changed")["training"]["capacity"] == 4


@pytest.mark.parametrize("edit_first", [False, True])
def test_SC_N08_capacity_race_only_notifies_committed_change(demo, trainer, monkeypatch, edit_first):
    anna = demo.client("anna")
    training = get_schedule(trainer)["items"][0]
    assert update(trainer, training, capacity=2).status_code == 200
    training = get_schedule(trainer)["items"][0]
    buy = lambda: book(anna)
    reduce = lambda: update(trainer, training, capacity=1)
    calls = (reduce, buy) if edit_first else (buy, reduce)
    first, second = race_in_order(demo, monkeypatch, *calls)
    assert first.status_code == (200 if edit_first else 201)
    code(second, 409, "capacity_full" if edit_first else "capacity_below_occupancy")
    assert count(demo) == (1 if edit_first else 2)
    assert len(event_rows(demo)) == 2
    assert event_rows(demo)[-1][0] == ("training_changed" if edit_first else "reservation_confirmed")


@pytest.mark.parametrize("link_first", [False, True])
def test_SC_N09_first_binding_uses_same_serialization_as_booking(demo, admin, monkeypatch, link_first):
    anna, trainer = demo.client("anna"), demo.client("trener")
    row = next(tr for tr in items(admin, "trainers") if tr["id"] == 1)
    account_id = find(admin, "trener")["id"]
    connect = lambda: change(admin, "trainers", row, "account", account_id=account_id)
    buy = lambda: book(anna)
    calls = (connect, buy) if link_first else (buy, connect)
    first, second = race_in_order(demo, monkeypatch, *calls)
    assert {first.status_code, second.status_code} == {200, 201}
    assert len(inbox(trainer)) == int(link_first)
    assert len(inbox(anna)) == 1


def test_SC_N09_binding_and_role_change_keep_original_recipients(demo, admin):
    anna, old = demo.client("anna"), demo.client("trener")
    res_id = reservation(anna)
    assert inbox(old) == []
    linked = link(demo, admin, 1, "trener")
    assert inbox(linked) == []
    assert anna.delete(f"/reservations/{res_id}").status_code == 200
    old_item, = inbox(linked)
    assert old_item["kind"] == "reservation_cancelled"
    before = next(row for row in items(admin, "trainers") if row["id"] == 1)
    code(change(admin, "trainers", before, "account", account_id=None), 409, "future_training_assignment")
    demo.clock.set(demo.now + timedelta(days=5))
    # The old cookie expired. Relink after the final future assignment has started.
    assert provision(admin := sign_in(demo, "first.admin"), "replacement", "trainer").status_code == 201
    assert change(admin, "trainers", before, "account", account_id=find(admin, "replacement")["id"]).status_code == 200
    assert inbox(sign_in(demo, "replacement")) == []
    old = demo.client("trener")
    assert inbox(old) == [old_item]
    assert edit(admin, find(admin, "trener"), role="reception").status_code == 200
    code(mark(old, old_item["notification_id"]), 401, "unauthorized")
    code(demo.client("trener").get(INBOX), 403, "forbidden")
    assert edit(admin, find(admin, "trener"), role="trainer").status_code == 200
    assert inbox(demo.client("trener")) == [old_item]


@pytest.mark.parametrize("source", ["booking", "cancel", "edit"])
@pytest.mark.parametrize("failure", ["event", "recipient", "commit"])
def test_SC_N10_capture_failure_rolls_back_everything(demo, trainer, monkeypatch, source, failure):
    anna = demo.client("anna")
    if source == "cancel":
        res_id = reservation(anna)
        send = lambda: anna.delete(f"/reservations/{res_id}")
    elif source == "edit":
        saved = get_schedule(trainer)["items"][0]
        send = lambda: update(trainer, saved, capacity=4)
    else:
        send = lambda: book(anna)
    if failure in ("event", "recipient"):
        table, condition = ("notification_events", "") if failure == "event" else ("notifications", "WHEN NEW.account_id=5")
        with demo.db.transaction(write=True) as conn:
            conn.execute(f"CREATE TRIGGER fail BEFORE INSERT ON {table} {condition} "
                         "BEGIN SELECT RAISE(ABORT, 'private sqlite failure'); END")
    before = event_rows(demo), inbox(anna), inbox(trainer), count(demo), anna.get("/reservations").json(), get_schedule(trainer)
    original = demo.db.transaction

    @contextmanager
    def failed_commit(*, write=False, **kwargs):
        with original(write=write, **kwargs) as conn:
            yield conn
            if write:
                raise sqlite3.OperationalError("private commit failure")

    with monkeypatch.context() as patch:
        if failure == "commit":
            patch.setattr(demo.db, "transaction", failed_commit)
        response = send()
    code(response, 503 if failure == "commit" else 500,
         "storage_unavailable" if failure == "commit" else "internal_error")
    assert "private" not in response.text
    assert before == (event_rows(demo), inbox(anna), inbox(trainer), count(demo),
                      anna.get("/reservations").json(), get_schedule(trainer))


def test_SC_N10_reads_and_marks_cannot_undo_booking(demo, trainer, monkeypatch):
    anna = demo.client("anna")
    res_id = reservation(anna)
    notice_id = inbox(anna)[0]["notification_id"]

    def offline(*args):
        raise sqlite3.OperationalError("private sqlite failure")

    with monkeypatch.context() as patch:
        patch.setattr(notifications, "inbox", offline)
        code(anna.get(INBOX), 503, "storage_unavailable")
        assert anna.get("/reservations").json()["items"][0]["id_rezervacie"] == res_id
    with demo.db.transaction(write=True) as conn:
        conn.execute("CREATE TRIGGER fail BEFORE UPDATE ON notifications "
                     "BEGIN SELECT RAISE(ABORT, 'private write failure'); END")
    code(mark(anna, notice_id), 500, "internal_error")
    assert count(demo) == 2 and inbox(anna)[0]["read_at"] is None and len(inbox(trainer)) == 1


def test_SC_N11_upgrade_and_restart_keep_inbox_separate_from_existing_history(demo, monkeypatch):
    anna = demo.client("anna")
    with demo.db.transaction(write=True) as conn:
        remove_inc07_schema(conn)
        conn.execute("UPDATE metadata SET value='0.7.1' WHERE key='schema_version'")
        original_sql = list(conn.iterdump())
    create_storage = notifications.create_storage

    def fail(conn):
        create_storage(conn)
        raise sqlite3.OperationalError("injected migration failure")

    with monkeypatch.context() as patch:
        patch.setattr(notifications, "create_storage", fail)
        with pytest.raises(sqlite3.OperationalError):
            upgrade(demo.path)
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == original_sql
    assert upgrade(demo.path) and not upgrade(demo.path)
    assert inbox(demo.client("boris")) == [] and len(anna.get("/reservations").json()["items"]) == 0
    reservation(anna)
    receipt = mark(anna, inbox(anna)[0]["notification_id"]).json()
    reservation(anna, 2)
    reopened = demo.client("anna", create_app(demo.path, demo.clock))
    assert not initialize(demo.path) and not upgrade(demo.path)
    assert mark(reopened, receipt["notification_id"]).json() == receipt
    assert {row["read_at"] for row in inbox(reopened)} == {None, receipt["read_at"]}
    with demo.db.transaction() as conn:
        assert conn.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0] == SCHEMA_VERSION
    assert initialize(demo.path, reset=True, now=demo.now)
    code(reopened.get(INBOX), 401, "unauthorized")
    assert inbox(demo.client("anna")) == []


def test_capture_repeat_retains_saved_recipients_and_read_state(demo, trainer):
    anna = demo.client("anna")
    res_id = reservation(anna)
    receipt = mark(anna, inbox(anna)[0]["notification_id"]).json()
    with demo.db.transaction(write=True) as conn:
        notifications.reservation_changed(conn, "reservation_confirmed", res_id, 1, 1, demo.now)
        with pytest.raises(BusinessError, check=lambda error: error.code == "internal_error"):
            notifications.reservation_changed(conn, "reservation_confirmed", res_id, 1, 1,
                                              demo.now + timedelta(minutes=1))
        with pytest.raises(BusinessError, check=lambda error: error.code == "internal_error"):
            notifications.reservation_changed(conn, "reservation_confirmed", res_id, 2, 1, demo.now)
        with pytest.raises(BusinessError, check=lambda error: error.code == "internal_error"):
            notifications.reservation_changed(conn, "reservation_confirmed", res_id, 1, 2, demo.now)
    assert len(event_rows(demo)) == 1
    assert mark(anna, receipt["notification_id"]).json() == receipt
    assert len(inbox(trainer)) == 1


@pytest.mark.parametrize("operation", ["book", "cancel", "edit", "mark", "mark_repeat"])
def test_SC_N06_and_N10_session_must_be_live_at_the_mutation_timestamp(demo, trainer, monkeypatch, operation):
    anna = demo.client("anna")
    actor = trainer if operation == "edit" else anna
    if operation in ("cancel", "mark", "mark_repeat"):
        res_id = reservation(anna)
        notice_id = inbox(anna)[0]["notification_id"]
    if operation == "mark_repeat":
        assert mark(anna, notice_id).status_code == 200
    if operation == "edit":
        training = get_schedule(trainer)["items"][0]
    expiry = demo.now + timedelta(seconds=5)
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE sessions SET expires_at=? WHERE token_hash=?",
                     (stamp(expiry), digest(actor.cookies[COOKIE])))
        stored = list(conn.iterdump())

    calls = iter((expiry - timedelta(microseconds=1),) * 2)
    monkeypatch.setattr(demo.db, "clock", lambda: next(calls, expiry))
    actions = {
        "book": lambda: book(anna),
        "cancel": lambda: anna.delete(f"/reservations/{res_id}"),
        "edit": lambda: update(trainer, training, capacity=4),
        "mark": lambda: mark(anna, notice_id),
        "mark_repeat": lambda: mark(anna, notice_id),
    }
    code(actions[operation](), 401, "unauthorized")
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == stored


@pytest.mark.parametrize("damage", ["payload", "time", "recipients", "owner", "unique_key"])
def test_SC_N11_refuses_corrupt_current_inbox_without_repairing_it(demo, trainer, damage):
    anna = demo.client("anna")
    reservation(anna)
    with demo.db.transaction(write=True) as conn:
        if damage == "payload":
            conn.execute("UPDATE notification_events SET training='{}'")
        elif damage == "time":
            conn.execute("UPDATE notifications SET read_at='nonsense'")
        elif damage == "recipients":
            conn.execute("DELETE FROM notifications")
        elif damage == "owner":
            conn.execute("DELETE FROM notifications WHERE account_id=1")
        else:
            conn.execute("ALTER TABLE notifications RENAME TO previous_notifications")
            conn.execute("""
                CREATE TABLE notifications (
                    id INTEGER PRIMARY KEY,
                    event_id INTEGER NOT NULL REFERENCES notification_events(id),
                    account_id INTEGER NOT NULL REFERENCES users(id),
                    read_at TEXT
                )
            """)
            conn.execute("INSERT INTO notifications SELECT * FROM previous_notifications")
            conn.execute("DROP TABLE previous_notifications")
            conn.execute("INSERT INTO notifications(event_id, account_id) VALUES (1, 1)")
        before = list(conn.iterdump())
    with pytest.raises(ValueError, match="notification"):
        upgrade(demo.path)
    with demo.db.transaction() as conn:
        assert list(conn.iterdump()) == before


def test_generated_notification_schema_matches_approved_bounds_and_errors(demo):
    from app.models import MAX_SAFE_INTEGER

    doc = demo.client().get("/openapi.json").json()
    write = doc["paths"][INBOX + "/{notification_id}/read"]["put"]
    path_id, csrf = write["parameters"]
    assert path_id["required"] and path_id["schema"]["type"] == "integer"
    assert (path_id["schema"]["minimum"], path_id["schema"]["maximum"]) == (1, MAX_SAFE_INTEGER)
    assert csrf["required"] and csrf["schema"]["minLength"] == 1
    schemas = doc["components"]["schemas"]
    for operation in (write, doc["paths"][INBOX]["get"]):
        for status, response in operation["responses"].items():
            if status == "200":
                continue
            ref = response["content"]["application/json"]["schema"]["$ref"]
            envelope = schemas[ref.rsplit("/", 1)[-1]]
            detail = schemas[envelope["properties"]["error"]["$ref"].rsplit("/", 1)[-1]]
            assert envelope["additionalProperties"] is detail["additionalProperties"] is False
            assert set(detail["properties"]["code"]["enum"]) == {
                "unauthorized", "forbidden", "csrf_invalid", "validation",
                "notification_not_found", "internal_error", "storage_unavailable",
            }
