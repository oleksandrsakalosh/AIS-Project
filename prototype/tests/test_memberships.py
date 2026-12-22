from datetime import timedelta
import sqlite3
from uuid import uuid4

import pytest

from app import checkouts
from app.db import stamp
from app.main import create_app
from app.migrate import SCHEMA_VERSION, upgrade
from app.seed import initialize
from conftest import book, code, count, remove_inc05_schema
from test_accounts import CLIENT, SIGNUP, login
from test_admin import admin, edit, find, parallel, provision, sign_in
from test_trainer_schedule import race_in_order, link


PLANS = "/api/memberships/plans"
HISTORY = "/api/memberships/history"
CHOICES = "/api/memberships/checkouts"
CURRENT = "/memberships/current"


def selection(plan=1):
    return {"plan_id": plan, "plan_version": 1, "request_id": str(uuid4())}


def save(client, data):
    response = client.post(CHOICES, json=data)
    assert response.status_code == 201, response.text
    return response.json()


def path(item):
    return f"{CHOICES}/{item['checkout_id']}"


def test_SC_M01_M02_new_client_empty_and_reopen(demo):
    client = demo.client()
    assert client.post(SIGNUP, json=CLIENT).status_code == 201
    user = login(client)
    for page in ["/schedule", "/profile", "/my-reservations"]:
        assert 'href="/memberships"' in client.get(page).text
    page = client.get("/memberships")
    assert page.status_code == 200 and "Uložený výber" in page.text
    assert client.get(HISTORY).json() == {"memberships": [], "checkouts": [], "attempts": []}
    plans = client.get(PLANS).json()["items"]
    assert plans == [{"plan_id": i, "plan_version": 1, "name": f"{days} dní", "duration_days": days,
                      "amount_minor": cents, "currency": "EUR"}
                     for i, days, cents in [(1, 30, 3000), (2, 90, 7500)]]
    data = selection()
    item = save(client, data)
    assert item == {"checkout_id": 1, "request_id": data["request_id"], "plan": plans[0],
                    "created_at": stamp(demo.now), "abandoned_at": None, "status": "pending"}
    assert client.get(CURRENT).json() == {"membership": None}
    code(book(client, user=user["id"]), 403, "membership_inactive")
    assert count(demo) == 1
    assert client.post("/logout").status_code == 204
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET selectable=0")
    reopened = demo.client(application=create_app(demo.path, demo.clock))
    login(reopened)
    assert reopened.get(PLANS).json() == {"items": []}
    assert reopened.get(HISTORY).json() == {"memberships": [], "checkouts": [item], "attempts": []}
    assert reopened.get(path(item)).json() == save(reopened, data) == item


def test_SC_M03_M04_snapshot_conflict_and_abandon(demo):
    client = demo.client("anna")
    data = selection()
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET amount_minor=3500, plan_version=2 WHERE plan_id=1")
    code(client.post(CHOICES, json=data), 409, "plan_changed")
    code(client.post(CHOICES, json=selection(3)), 404, "plan_not_found")
    data["plan_version"] = 2
    item = save(client, data)
    assert item["plan"]["amount_minor"] == 3500
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE membership_plans SET amount_minor=3900, plan_version=3, selectable=0 WHERE plan_id=1")
    code(client.post(CHOICES, json=selection()), 404, "plan_not_found")
    assert client.get(path(item)).json() == item
    done = client.delete(path(item)).json()
    assert done == {**item, "status": "abandoned", "abandoned_at": stamp(demo.now)}
    demo.clock.set(demo.now + timedelta(minutes=5))
    replacement = save(client, selection(2))
    assert save(client, data) == item
    assert client.delete(path(item)).json() == client.get(path(item)).json() == done
    assert client.get(HISTORY).json()["checkouts"] == [replacement, done]


@pytest.mark.parametrize("same_key,same_plan", [(True, True), (True, False), (False, True), (False, False)])
def test_SC_M05_M06_simultaneous_creates(demo, same_key, same_plan):
    a, b = demo.client("anna"), demo.client("anna")
    left, right = selection(), selection(1 if same_plan else 2)
    if same_key:
        right["request_id"] = left["request_id"]
    results = parallel(lambda: a.post(CHOICES, json=left), lambda: b.post(CHOICES, json=right))
    winner, other = sorted(results, key=lambda r: r.status_code)
    assert winner.status_code == 201
    if same_key and same_plan:
        assert other.status_code == 201 and winner.json() == other.json()
    else:
        code(other, 409, "create_request_conflict" if same_key else "checkout_pending")
    assert a.get(HISTORY).json()["checkouts"] == [winner.json()]
    target = path(winner.json())
    first, second = parallel(lambda: a.delete(target), lambda: b.delete(target))
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json() and first.json()["status"] == "abandoned"
    assert save(demo.client("boris"), left)["checkout_id"] != winner.json()["checkout_id"]


@pytest.mark.parametrize("abandon_first", [True, False])
def test_SC_M06_save_against_abandon(demo, monkeypatch, abandon_first):
    a, b = demo.client("anna"), demo.client("anna")
    target = path(save(a, selection()))
    calls = [lambda: a.delete(target), lambda: b.post(CHOICES, json=selection(2))]
    if not abandon_first:
        calls.reverse()
    results = race_in_order(demo, monkeypatch, *calls)
    assert sorted(x.status_code for x in results) == [200, 201 if abandon_first else 409]
    rows = a.get(HISTORY).json()["checkouts"]
    assert [r["status"] for r in rows] == (["pending", "abandoned"] if abandon_first else ["abandoned"])


def test_SC_M07_access_and_ownership(demo, admin):
    assert provision(admin, "receptionist", "reception").status_code == 201
    visitor = demo.client()
    for actor in (visitor, admin, sign_in(demo, "receptionist"), demo.client("trener"),
                  link(demo, admin, 1, "trener")):
        anonymous = actor is visitor
        page = actor.get("/memberships", follow_redirects=False)
        assert page.status_code == 303 and page.headers["location"] == ("/login" if anonymous else "/staff")
        assert 'href="/memberships"' not in actor.get("/schedule").text
        actor.headers.pop("X-CSRF-Token")
        for res in (actor.get(PLANS), actor.get(HISTORY), actor.post(CHOICES, content=b"{"),
                    actor.get(CHOICES + "/bad"), actor.delete(CHOICES + "/bad")):
            code(res, 401 if anonymous else 403, "unauthorized" if anonymous else "forbidden")
            assert res.headers["cache-control"] == "no-store"
    a, b = demo.client("anna"), demo.client("boris")
    item = save(a, selection())
    assert b.get(HISTORY).json() == {"checkouts": [], "memberships": [b.get(CURRENT).json()["membership"]],
                                    "attempts": []}
    for method in (b.get, b.delete):
        foreign = method(path(item))
        code(foreign, 404, "checkout_not_found")
        assert foreign.json() == method(CHOICES + "/999").json()
    assert a.get(path(item)).json() == item
    demo.clock.set(demo.now + timedelta(days=1))
    code(a.get(HISTORY), 401, "unauthorized")


def test_SC_M08_strict_validation_and_precedence(demo):
    a = demo.client("anna")
    bad = {"X-CSRF-Token": "bad"}
    code(a.post(CHOICES, content=b"{", headers=bad), 403, "csrf_invalid")
    code(a.delete(CHOICES + "/oops", headers=bad), 403, "csrf_invalid")
    for raw in (b"{", b"\xff", b'{"plan_id":1,"plan_id":2,"plan_version":1,"request_id":"cfcd1fc1-84ac-43a7-b9f0-81d509087aa8"}'):
        code(a.post(CHOICES, content=raw, headers={"Content-Type": "application/json"}), 422, "validation")
    for fields in ({"plan_id": True}, {"plan_id": 1.0}, {"plan_version": "1"}, {"plan_version": None},
                   {"amount_minor": 1}, {"role": "admin"}, {"user_id": 1}, {"request_id": "secret"}):
        res = a.post(CHOICES, json={**selection(), **fields})
        code(res, 422, "validation")
        assert "secret" not in res.text
    for target in ("0", "-1", "abc", "9007199254740992"):
        code(a.delete(CHOICES + "/" + target), 422, "validation")
    for res in (a.get(HISTORY + "?user_id=2"), a.request("GET", PLANS, content="{}"),
                a.request("DELETE", CHOICES + "/1", json={}), a.post(CHOICES, content="{}")):
        code(res, 422, "validation")
    assert a.get(HISTORY).json()["checkouts"] == []


@pytest.mark.parametrize("disable_first", [True, False])
@pytest.mark.parametrize("abandon", [True, False])
def test_SC_M09_disable_race(demo, admin, monkeypatch, disable_first, abandon):
    a = demo.client("anna")
    account = find(admin, "anna")
    target = path(save(a, selection())) if abandon else None
    calls = [lambda: edit(admin, account, status="disabled"),
             lambda: a.delete(target) if abandon else a.post(CHOICES, json=selection())]
    if not disable_first:
        calls.reverse()
    results = race_in_order(demo, monkeypatch, *calls)
    disabled, outcome = results if disable_first else results[::-1]
    assert disabled.status_code == 200
    assert outcome.status_code == (401 if disable_first else 200 if abandon else 201)
    assert edit(admin, disabled.json(), status="active").status_code == 200
    code(a.get(HISTORY), 401, "unauthorized")
    rows = demo.client("anna").get(HISTORY).json()["checkouts"]
    assert len(rows) == int(abandon or not disable_first)
    if rows:
        assert rows[0]["status"] == ("abandoned" if abandon and not disable_first else "pending")


def test_SC_M10_M11_failed_commit_lock_and_reconciliation(demo, monkeypatch):
    a, data = demo.client("anna"), selection()
    demo.db.lock_timeout = 0
    with demo.db.transaction(write=True):
        code(a.post(CHOICES, json=data), 503, "storage_unavailable")
    item = None
    for command in ["INSERT", "UPDATE"]:
        with demo.db.transaction(write=True) as conn:
            conn.execute(f"CREATE TRIGGER reject AFTER {command} ON membership_checkouts "
                         "BEGIN SELECT RAISE(ABORT, 'private'); END")
        res = a.post(CHOICES, json=data) if command == "INSERT" else a.delete(path(item))
        code(res, 500, "internal_error")
        assert "private" not in res.text
        assert a.get(HISTORY).json()["checkouts"] == ([] if command == "INSERT" else [item])
        with demo.db.transaction(write=True) as conn:
            conn.execute("DROP TRIGGER reject")
        item = save(a, data)
    assert save(a, data) == item

    def offline():
        raise sqlite3.OperationalError("private")

    monkeypatch.setattr(demo.db, "connect", offline)
    for url in (HISTORY, PLANS, path(item)):
        res = a.get(url)
        code(res, 503, "storage_unavailable")
        assert "private" not in res.text
    assert a.get("/memberships").status_code == 503


def test_SC_M12_membership_boundaries_and_booking(demo):
    for username, uid in (("cyril", 3), ("dana", 4)):
        client = demo.client(username)
        original = client.get(CURRENT).json()["membership"]
        save(client, selection())
        assert client.get(HISTORY).json()["memberships"] == [original]
        code(book(client, user=uid), 403, "membership_inactive")
    a = demo.client("anna")
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_from=?,valid_until=? WHERE user_id=1",
                     (stamp(demo.now + timedelta(seconds=1)), stamp(demo.now + timedelta(seconds=3))))
    for sec, state in enumerate(["pending", "active", "active", "expired", "expired"]):
        demo.clock.set(demo.now + timedelta(seconds=sec))
        item = save(a, selection())
        current = a.get(CURRENT).json()["membership"]
        assert current["stav"] == state and a.get(HISTORY).json()["memberships"] == [current]
        if sec == 1:
            seat = book(a).json()["id_rezervacie"]
        elif sec in (0, 4):
            code(book(a), 403, "membership_inactive")
        elif sec == 3:
            code(book(a), 409, "duplicate_reservation")
            for _ in range(2):
                assert a.delete(f"/reservations/{seat}").status_code == 200
        assert a.delete(path(item)).status_code == 200
        assert count(demo) == (2 if sec in (1, 2) else 1)


def test_SC_M13_booking_waits_for_selection_across_expiry(demo, monkeypatch):
    a, b = demo.client("anna"), demo.client("anna")
    with demo.db.transaction(write=True) as conn:
        conn.execute("UPDATE memberships SET valid_until=? WHERE user_id=1", (stamp(demo.now + timedelta(seconds=1)),))
    # Advance time while the first writer holds the lock and booking queues behind it.
    writer = checkouts.writer

    def advance(*args):
        demo.clock.set(demo.now + timedelta(seconds=1))
        return writer(*args)

    monkeypatch.setattr(checkouts, "writer", advance)
    saved, booking = race_in_order(demo, monkeypatch, lambda: a.post(CHOICES, json=selection()), lambda: book(b))
    assert saved.status_code == 201
    code(booking, 403, "membership_inactive")
    assert count(demo) == 1


@pytest.mark.parametrize("version", ["0.5.0", SCHEMA_VERSION])
@pytest.mark.parametrize("damage", ["RENAME TO unavailable_memberships", "RENAME COLUMN valid_until TO missing_end"])
def test_SC_M14_refuse_unusable_memberships(demo, version, damage):
    with demo.db.transaction(write=True) as conn:
        if version == "0.5.0":
            remove_inc05_schema(conn)
            conn.execute("UPDATE metadata SET value=? WHERE key='schema_version'", (version,))
        conn.execute(f"ALTER TABLE memberships {damage}")
        before = list(conn.iterdump())
    for _ in range(2):
        with pytest.raises(ValueError, match="memberships"):
            upgrade(demo.path)
        with demo.db.transaction() as conn:
            assert list(conn.iterdump()) == before


def test_SC_M14_upgrade_rollback_restart_reset(demo):
    a = demo.client("anna")
    assert book(a).status_code == 201
    before = [a.get(url).json() for url in (CURRENT, "/reservations")]
    with demo.db.transaction(write=True) as conn:
        remove_inc05_schema(conn)
        conn.execute("UPDATE metadata SET value='0.5.0' WHERE key='schema_version'")
        conn.execute("CREATE TABLE membership_checkouts (legacy TEXT)")
    with pytest.raises(sqlite3.DatabaseError):
        upgrade(demo.path)
    with demo.db.transaction(write=True) as conn:
        assert conn.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()[0] == "0.5.0"
        assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='membership_plans'").fetchone()
        conn.execute("DROP TABLE membership_checkouts")
    assert upgrade(demo.path)
    assert [a.get(url).json() for url in (CURRENT, "/reservations")] == before
    assert a.get(HISTORY).json()["checkouts"] == []
    data = selection()
    item = save(a, data)
    done = a.delete(path(item)).json()
    assert not initialize(demo.path) and not upgrade(demo.path)
    reopened = demo.client("anna", application=create_app(demo.path, demo.clock))
    assert reopened.get(path(item)).json() == done
    assert save(reopened, data) == item
    assert initialize(demo.path, reset=True, now=demo.now)
    reset = demo.client("anna")
    assert reset.get(HISTORY).json()["checkouts"] == []
    assert len(reset.get(PLANS).json()["items"]) == 2
