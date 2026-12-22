# Independent verification of INC-06

2026-12-22 · VERIFY_CHANGE · Sports-centre booking prototype

**FAIL for full acceptance.** SC-Y10 can show an unknown result and invite a resend after history already confirms a decline. SC-Y15 accepts an inconsistent paid period and a missing uniqueness index. Ordinary purchases, renewal handover, contention and rollback passed the exercised cases.

Reviewed the working tree over `82da47e`, including untracked files, against the [manifest](../spec/manifest.yaml), [INC-06 v0.1.0](../spec/contracts/increment-06-simulated-purchase-renewal-http-v0.1.0.md), [booking and API v0.1.1](../spec/prototype.md), [README](../README.md) and [demo](../DEMO.md). This report is separate from [implementation validation](validation-inc-06.md). No source, tests, approvals, specification or working database changes. Disposable databases and fictional clients only.

## Scope and execution

R-03 / CP-04 and local CP-07 are **partial** because of the findings below. Saved choices, simulated outcomes and granted periods persist. Anna's original active period, Cyril's expired period and Dana's unpaid row are seeded. New purchases and renewals create real local rows. R-02 / CP-05 booking and R-07 client access are **implemented for the tested local scope**. R-40 and R-59 coverage is limited to own history and the local offer catalog. External I-03 confirmation, real payments, refunds and automatic renewal are outside the approved simulation.

Commands from `prototype/` in PowerShell

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q tests` | **PASS** 177 in 52.12 s. One Starlette TestClient deprecation warning about httpx. |
| `.\.venv\Scripts\python.exe -m pip check` | **PASS** No broken requirements. Fresh installation **UNKNOWN**. |
| `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | **PASS** 7 tests. |
| `node tmp/inc06/smoke.mjs` | **PASS** Chrome, 1440, 320 and 390 CSS px. Checked the rendered 320 px success screenshot, including the active period, prices and simulation history. |
| `.\.venv\Scripts\python.exe tmp/inc06/upgrade.py` | **PASS** Archived seeds at 5a321c7, dfb351a, a8c2389, 3a57ca4, b1b7642 and 82da47e upgraded and reran as current. Row comparisons, integrity, foreign keys and booking/staff OpenAPI comparison passed. |

The last two harnesses are local ignored files. Additional in-memory scripts were piped to `node --input-type=module` and `.\.venv\Scripts\python.exe -`. Used the smoke harness setup with Chrome 159.0.8154.59 on loopback port 19878 at 1440 and 320 px, and the Python demo fixture with a temporary directory. Reproduction instructions below do not require the ignored scripts.

## INC-06 checks

PASS applies to the observations listed. Test IDs refer to [purchase tests](../tests/test_purchases.py), [selection tests](../tests/test_memberships.py) and the baseline checks below.

| Scenario and rules | Result and evidence |
| --- | --- |
| Y01 · BR-Y01/03–06 · M1–5, Y1–2 | **PASS** Signup and login, all three navigation links, preview dismissal, save and €30 success at desktop and phone widths. Y01/Y02 verified null current, one linked 30-day grant, empty reservations then separate 201 booking. |
| Y02 · BR-Y02/03/05 · Y1–2, M3 | **PASS** 402 and 504 persisted with null settlements. Booking stayed forbidden until success. Both replays kept their errors. Active Anna retained access after decline and timeout. |
| Y03 · BR-Y04 · current, Y1–2 | **PASS** €75 renewal stayed pending, further attempt refused without receipt. Checked one microsecond before, at and after handover. |
| Y04 · BR-Y04/06 · M3, current, booking | **PASS** Late start, unchanged Dana fixture, future grant blocking booking and settlement, March 15 to April 14 at 12 UTC. **UNKNOWN** rendered schedule badge at each controlled instant. |
| Y05 · BR-Y02 · M4–6, Y1–2 | **PASS** Changed and withdrawn offers refused. Saved terms, pending selection receipt and paid receipt survived replay. |
| Y06 · BR-Y01 · M1–6, current, Y1–2 | **PASS** Additional matrix sent malformed requests to eight JSON operations, a timeout replay and page GET. Anonymous, logged-out and expired sessions gave 401, admin, reception and both trainer variants gave 403, pages redirected with 303. Y06/M07 checked ownership and wrong associations. |
| Y07 · BR-Y01 · Y1–2, M2–6 | **PASS** Y07/M08 covered CSRF priority, unsafe IDs, extra fields, invalid scenario, duplicate keys, encoding, media type, bodies and filters. No attempts after invalid requests. |
| Y08 · BR-Y02/03 · Y1 | **PASS** Concurrent same-key responses matched for all outcomes. Two successes gave 201 and 409. Both decline orders, cross-owner key reuse, conflicts and old replay versus successor passed. |
| Y09 · BR-Y02/03 · M4/6, Y1–2 | **PASS** Both terminal race orders, retained decline, repeat abandonment and replacement passed. M03–06 exercised competing saves and closure. **UNKNOWN** browser dismissal of abandonment in this run. |
| Y10 · BR-Y05 · M1, Y1–2, M3/5 | **FAIL** See issue 1. Dropped success, failed Y2, timeout before delivery, reload and explicit identical retry passed. Malformed committed 201 body recovered with one POST. **UNKNOWN** abort midway through a streaming body. |
| Y11 · BR-Y03/05 · writes and reads | **PASS** Triggers interrupted attempt, grant, settlement and checkout writes. Deferred constraint failed commit. Sanitized 500/503, no partial result. Browser aborted Y2, then plans/current/history together, then M5. Confirmation stayed disabled until successful reads. **UNKNOWN** independent failure of each parallel read in isolation. |
| Y12 · BR-Y01/03 · account and Y1–2 | **PASS** Both disable orders, revoked replay after logout, re-enable with old cookie denied, fresh login and future reservation guard. **UNKNOWN** full logout/disable × fresh/replay ordering matrix and live multi-tab account switching. |
| Y13 · BR-Y04/06 · Y1, booking | **PASS** Both first-purchase race orders, lock wait with and without successor, and settlement recalculation across expiry passed. P03 covered booking beyond expiry. |
| Y14 · BR-Y06 · reservations and schedule | **PASS** Booking regression checks below and S05 scheduling contention. **UNKNOWN** live edited-training reconfirmation under DEC-C14/SC-S09. |
| Y15 · BR-Y07 · migration, seed and restart | **FAIL** See issues 2–3. Healthy 0.1.1–0.6.0 archives passed. Populated 0.6.0 fixture retained selection replay, session and sequence, then grant 71 survived reopen. Reset cleared attempts. Missing settlement table rejected. **UNKNOWN** full user-created history on every earlier archive. |

## Booking regression

[Acceptance tests](../tests/test_acceptance.py) ran with the full suite. Browser checks supplemented the HTML test.

| Scenarios | Result |
| --- | --- |
| P01–02 · BR-P01–03 | **PASS** Login failure and rotation, counts and trainer privacy. |
| P03–06 · BR-P01/04/05 | **PASS** Confirmed seat, full refusal, inactive states, inclusive start, exclusive end and duplicate precedence. |
| P07–09 · BR-P06/08 | **PASS** One seat released, cancellation replay after start, fresh rebooking ID and harmless old DELETE. |
| P10–12 · BR-P02/03 | **PASS** Own list, foreign cancellation 404, mismatch 403 and access before invalid input. |
| P13–14 · BR-P01/07/09 | **PASS** Exact start, independent final-seat contenders yielding one 201 and one capacity_full, simultaneous cancellation, same-client races and fresh clock after wait/retry. |
| P15–19 · BR-P03/04/09, DEC-P06/08 | **PASS** Reopen, CSRF, expired cancellation, storage rollback, repeat init, explicit reset and unrelated-store refusal. |
| P20 · browser | **PASS** At 1440 and 320 px observed login, schedule, booking, own-list cancellation, logout and wrong-password error. Separately dropped a committed booking response and aborted the next trainings read. No enabled booking buttons until refresh, exactly one POST, then cancellation worked. **UNKNOWN** past-record label in browser and physical devices. |

## Reproducible issues

### 1. A recorded decline still offers resend · SC-Y10

1. Register a client, sign in, save 30 days and open the choice. Use browser request interception on a disposable server.
2. Select decline. Capture the Y1 POST and abort it before delivery. Let the recovery Y2 GET reach the server but hold its 404 response.
3. Send the captured POST once with the same session, CSRF, checkout and JSON. Wait for 402. Release the original 404 and allow M3 and M5 to finish normally.
4. At both widths history says **Simulácia zamietnutá** while the saved choice says **Výsledok neznámy** and offers **Odoslať znova**. Reload resolves it. No double grant observed.

BR-Y05 requires reconciling the recorded outcome. [load](../app/static/memberships.mjs#L232) accepts the initial miss and [keeps the intent](../app/static/memberships.mjs#L254) when the choice is pending, even when M3 now contains that exact attempt. Check the matching history key, checkout and scenario and re-read Y2 before presenting resend.

### 2. A 31-day grant passes validation for a 30-day receipt · SC-Y15

1. On a fresh disposable database register a client and settle the 30-day plan. Retain the Y1 payload and receipt. Stop the server.
2. In the copy, update only the linked period. In the controlled fixture the new membership was 5. Run `UPDATE memberships SET valid_until='2026-12-17T10:00:00.000000Z' WHERE id=5;` and commit. Original start was November 16 at 10 UTC and original end December 16 at 10 UTC. For other fixtures add exactly one day to their original end.
3. Run `.\.venv\Scripts\python.exe -m app.migrate --db <copy>` or call `app.migrate.upgrade(path)` as in the probe. It returned False (already current). Read Y2 and repeat Y1. Both now show December 17. The replay differs from the original receipt.

BR-Y07 requires refusal of inconsistent stores. [Validation](../app/migrate.py#L143) checks links and status but misses the saved duration. [Receipt projection](../app/payments.py) reads live membership dates. This required deliberate fixture corruption. No ordinary client edit path was observed.

### 3. Missing pending-choice index goes undetected · SC-Y15

1. On a healthy disposable 0.7.0 copy, execute `DROP INDEX one_pending_checkout;` and commit. In the probe the original period end was restored first.
2. Repeat the migration check. It returned False again. BR-Y07 requires rejecting incomplete stores. The [current-schema branch](../app/migrate.py#L278) accepts the missing partial unique index. Verify its uniqueness, owner column and pending predicate during integrity checks. Application-level save checks still exist. No duplicate checkout was observed.
