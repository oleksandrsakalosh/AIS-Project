# Independent verification of INC-07

2026-12-22 · VERIFY_CHANGE · Sports-centre booking prototype

**FAIL for full acceptance.** A lost logout response leaves private notices visible. Writes can succeed at session expiry, and migration accepts damaged inboxes. Two browser startup failures also affect recovery and availability. Ordinary booking, cancellation, training edits, delivery to the intended accounts, concurrent updates and transactional rollback passed.

Reviewed the working tree over `c34e89f`, including untracked INC-07 files, against the [manifest](../spec/manifest.yaml), [approved INC-07 v0.1.0](../spec/contracts/increment-07-in-app-inbox-http-v0.1.0.md), [booking and API v0.1.1](../spec/prototype.md) and [INC-04](../spec/contracts/increment-04-trainer-scheduling-http-v0.1.0.md). Checked the [README](../README.md), [demo](../DEMO.md) and [implementation validation](validation-inc-07.md). Only this report was added. All probes used fictional users and disposable SQLite files. No changes to application code, tests, approvals, specifications or the running demo database.

## Scope and evidence

R-06 / R-37 / CP-08 and the notification portion of R-02 AC-02-1 are **partial**. The intended notices and per-account read state persist through normal use. Reliability and access gaps remain. R-07 / C-39 / I-05 is **partial** for expiry and browser privacy. R-02 / CP-05 seat accounting, ownership and repeats, R-04 / CP-03 edit rules and R-05 / CP-02 trainer resolution are **implemented in the exercised local scope**, subject to the shared access and startup findings. Demo accounts, initial periods, classes and three reservations are seeded. Registration, paid simulation periods, links, new reservations, edits and notices were exercised as real local writes. Seed history produced no notices. External channels, real payment and native delivery are outside the approved local scope.

PowerShell from `prototype/` with Python 3.13.7 and Node 24.13.1. Used `$env:PYTHONDONTWRITEBYTECODE='1'` and UTF-8 for piped scripts.

| Command | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --tb=short tests` | **PASS** 211 in 65.97 s. One Starlette TestClient deprecation warning about httpx. |
| `.\.venv\Scripts\python.exe -m pip check` | **PASS** No broken requirements. Fresh dependency installation **UNKNOWN**. |
| `node --check app/static/inbox.mjs` and `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | **PASS** Syntax and 7 tests. |
| `.\.venv\Scripts\python.exe tmp/inc07-upgrade.py` | **PASS** Archived seeds from 0.1.1, 0.2.0, 0.3.0, 0.4.0, 0.5.0, 0.6.0 and 0.7.1 upgraded twice with preserved rows, empty inboxes, integrity and foreign keys. All earlier OpenAPI paths, models and security schemes matched INC-06. |
| `node tmp/inc07-smoke.mjs` | **PASS** Chrome 159.0.8154.59 on loopback port 19877 at 1440, 390 and 320 CSS px. Inspected desktop and 320 px screenshots. One local booking took 140 ms from click to reconciled confirmation. Normal-load target **UNKNOWN**. |

The last two commands use existing ignored helpers. Additional scripts ran in memory via PowerShell here-strings piped to `.\.venv\Scripts\python.exe -` and `node --input-type=module`. Python used the [controlled-clock fixture](../tests/conftest.py), independent requests and the [ordered write helper](../tests/test_trainer_schedule.py#L59). Chrome used the smoke helper's disposable seed and server setup on port 19879 with request interception. Reproduction steps below are independent of the ignored files.

Automatic approval review blocked cleanup of the browser fixtures. Four ignored directories remain under `tmp/` with the prefix `inc07-browser-` and suffixes `dHTwtz`, `ecDVMe`, `kcW8CJ` and `lm2AtM`. They contain only fictional test databases and screenshots.

## INC-07 results

Scenario numbers refer to [§5](../spec/contracts/increment-07-in-app-inbox-http-v0.1.0.md#5-consistency-and-acceptance) and the corresponding [notification tests](../tests/test_notifications.py). Results include the extra probes. A failure applies to the specific behavior identified.

| Scenario · rules · operations | Result and evidence |
| --- | --- |
| SC-N01 · BR-N04/06/07 · N1–3 | **PASS** Newly registered client without a period and unlinked trainer had empty lists. Verified all specified navigation links. Anna and trainer saw different notice IDs, correct titles and independent read state. Boris had no copy. Refresh preserved unread state. Rendered Bratislava offset despite New York browser settings. |
| SC-N02 · BR-N04/05 · N1–3 | **PASS** Redirects, no-store, anonymous and expired 401, staff 403, CSRF before validation, body/query rejection, signed, non-ASCII and out-of-range IDs. Maximum safe absent ID, foreign copy and missing notice returned 404. See issue 2 for expiry during a write and issue 7 for documentation. |
| SC-N03 · BR-N05/07/08 · N2–3 | **PASS** Two sessions got one first timestamp, including after reopen. Both orders of mark versus new booking left the new item unread. A dropped committed PUT plus failed list recovered with one PUT. An unsent PUT required manual retry. A confirmed mark plus failed list offered refresh. |
| SC-N04 · BR-N01–03/08 · N4–5/7 | **PASS** First cancellation after expiry, concurrent repeats, repeat after start, fresh rebooking ID, harmless old DELETE and seeded cancellation. Training 1 produced confirmation and cancellation for accounts 1 and 5. Separate internal consistency finding in issue 6. |
| SC-N05 · BR-N02/03/06 · N6–7 | **PASS** Publish and replay were silent. Multi-field edit had one prior-value set. Increases and reductions followed confirmed occupancy. An expired but confirmed Anna still received version 2 with Boris and the trainer. Cancelled-only clients were excluded. Room rename changed live display while the notice retained the old label. |
| SC-N06 · BR-N01/02/08 · N4–7 | **FAIL** at session expiry, issue 2. In a separate matrix, 36 refusals or no-ops left both notification tables unchanged. Covered each named N4–6 business error, bad access, CSRF, invalid input, conflicting publish and equivalent UTC precision. Decline, timeout, success and their replays were silent. An edit waiting over start returned 409 without capture. P14 and Y13 exercised booking waits and handover. |
| SC-N07 · BR-N01–03/08 · N4–7 | **PASS** Last seat and same-client contention each gave one success and one refusal. Two first cancellations gave two 200 responses and one event. Version competitors produced 200 and 409 with one edit event. |
| SC-N08 · BR-N02/03/08 · N4–7 | **PASS** Both orders of booking or cancellation against edits gave the expected audience. Reduction versus second booking produced capacity_full or capacity_below_occupancy. First booking locked room changes. An earlier room edit appeared in the booking notice. |
| SC-N09 · BR-N03–05/08 · N2–3/7 | **PASS** Both binding orders, no backfill on repeat capture, current link on cancellation, assignment guard, replacement and original history. A queued mark lost to a role change with 401. Fresh Reception got 403. A prior committed mark survived revocation and restoration. |
| SC-N10 · BR-N05–08 · N1–7 | **FAIL** Issues 1, 3 and 4. Event and final-recipient failures rolled back each producer. A deferred foreign key forced actual commit failures for all three producers and a mark. Each gave sanitized 500 and identical before/after SQL dumps. Simulated unavailability gave 503. HTML rendering failure gave a safe 500 retry page. Broken list rendering recovered without undoing a booking. Keyboard retry, interrupted DELETE and edit PUT with failed refresh, and a delayed list across account switch passed. |
| SC-N11 · BR-N08/09 · N8 | **FAIL** Issue 5. Healthy upgrades above and the Y15 0.7.0 path passed. A populated 0.7.1 fixture retained all 15 non-metadata tables including sessions and sequences, booking, trainer link, edited version, purchase and publish receipts. Replays matched without backfill. Mixed read state survived reopen, initialization and migration. Injected upgrade failure left the original dump intact. Reset cleared notices and sessions. Missing, foreign, unsupported, non-SQLite and incomplete 0.7.1 files exited 1. |

## Regression results

| Scenarios | Result and evidence |
| --- | --- |
| [SC-P01–06](../tests/test_acceptance.py) · BR-P01–05 | **PASS** Authentication, role projections, confirmed counts, full class, absent and inactive periods, inclusive start, exclusive end and duplicate precedence. |
| SC-P07–12 · BR-P02/03/06/08 | **PASS** Own history, one release, cancellation replay, delayed POST, foreign and unknown IDs, mismatch and access ordering. |
| SC-P13–14 · BR-P01/07/09 | **PASS** Exact start, last seat on independent connections, same-client create and cancellation contention, fresh clock after wait and retry. |
| SC-P15–19 · BR-P03/04/09 | **PASS** Reopen, CSRF, expired membership cancellation, rollback, repeat seed, explicit reset and unrelated-store refusal. |
| SC-P20 · browser | **PASS** At 1440 and 320 px checked wrong password, login, schedule, booking, cancellation and normal logout. Dropped a committed POST response and aborted the reservations refresh. Booking stayed disabled until refresh with exactly one POST. A controlled past reservation rendered as confirmed and past. |
| [SC-S04–10](../tests/test_trainer_schedule.py) and INC-02–06 | **PASS** Automated account, catalog, scheduling, selection and purchase regressions. For S09, changed the room while Anna viewed an old card. The first click required reconfirmation with zero POSTs. The second booked the updated room once. A lost trainer PUT followed by failed refresh blocked editing until refresh verified the saved version. |

**UNKNOWN** Physical devices, assistive technology output, a fresh environment install, full user-created histories on every archived schema, and load or long-duration reliability. Browser checks used headless Chrome. No claim of production readiness or independent EA baseline verification.

## Reproducible issues

### 1. Private notices remain visible after a committed logout · BR-N07

1. Sign in as Anna, book and open the inbox. In Chrome intercept `POST /logout`. Forward it to the server, verify 204, then discard the response before the browser receives it. In Playwright use `await route.fetch()` followed by `await route.abort()`.
2. Click **Odhlásiť sa**. Issue a separate GET to `/api/notifications` with that browser session.
3. GET returns 401. The page still shows the cards and count, plus a message about a reservation request. Reproduced at 1440 and 320 px. Clicking inbox refresh finally clears the data.

The [logout handler](../app/static/app.js#L419) only rechecks the session for a CSRF error. Clear private content on logout intent and reconcile an uncertain outcome before redisplaying it.

### 2. Mutation time can be at or beyond session expiry · BR-N05/08

1. Use a fresh demo fixture per operation. Link trainer 5 to catalog trainer 1. Prepare an unread notice or future reservation as needed. Set the acting session's `expires_at` to `2026-11-16T10:00:05.000000Z` in the fixture.
2. Immediately before each request set `d.db.clock` to return one microsecond before expiry for its first two calls and exactly expiry thereafter. This covers middleware and transaction entry, then advances the clock before the write.
3. Separately mark Anna's notice, book training 1, cancel her booking or edit capacity to 4 as the trainer. Observed 200, 201, 200 and 200 respectively. The stored read or event time equalled expiry. The next N2 returned 401 in every case.

[Mark](../app/notifications.py#L123), [booking and cancellation](../app/booking.py#L19) and [edit](../app/trainer_schedule.py#L117) authorize earlier than the final clock sample. Recheck session validity at the same instant used for mutation. The producer behavior predates INC-07. The mark path is new. This is a controlled boundary case, separate from revocation while queued.

### 3. A missing inbox script prevents unrelated pages from starting · BR-N07

1. Block only `/static/inbox.mjs` in Chrome and reload a signed-in schedule with network caching disabled.
2. After network idle there are zero schedule cards. Navigate to `/login` with the same block. Submit stays disabled. Restore the file and reload.

The [shared entry point](../app/static/app.js#L5) imports the module on every page. Load it within the inbox branch and handle a failed import there. Ordinary N2 failures did leave unrelated pages usable.

### 4. A failed initial session read leaves the inbox loading indefinitely · BR-N07

1. On a working inbox, abort just the first `GET /session` during reload. Allow subsequent requests normally.
2. At both widths the page stayed on **Načítavam oznámenia…** with **Obnoviť** disabled. The message concerned reservation processing. A full reload restored the inbox.

[Boot](../app/static/app.js#L389) exits before installing the inbox retry handler. Provide an actionable startup retry and inbox-specific feedback.

### 5. Migration reports a damaged inbox as current · BR-N09

On separate disposable 0.8.0 copies, book once as Anna without a trainer link, stop the server and commit one of these changes. Run `.\.venv\Scripts\python.exe -m app.migrate --db <copy>` for each and reopen the same copy.

| Fixture change | Actual result after exit 0 and “Demo database is already current.” |
| --- | --- |
| `UPDATE notification_events SET training='{}'` | N2 returned 500. Own reservation still returned 200. |
| `UPDATE notifications SET read_at='nonsense'` | N2 and N3 returned 500. |
| `DELETE FROM notifications` | The confirmation event remained without recipients. N2 reported an empty inbox. |
| Recreate `notifications` with identical columns and foreign keys but omit `UNIQUE(event_id, account_id)`. Copy the original row, then insert the same event and account again with an automatically assigned ID. | N2 counted two unread copies of a single event. |

The [current-version check](../app/migrate.py#L337) checks column presence and general SQLite integrity. Validate notice payloads, timestamps, required recipients and uniqueness guarantees before accepting the store. These cases required deliberate fixture damage. No normal write was observed causing it.

### 6. Internal capture ignores a conflicting reservation owner · BR-N03

1. With the fixed demo clock, book training 1 as Anna. Keep the reservation ID and timestamp.
2. Inside a write transaction call `notifications.reservation_changed(conn, "reservation_confirmed", rid, 2, 1, d.now)` for that same reservation, substituting Boris's ID for Anna's.
3. The call returned normally and only Anna retained the notice. Conflicting source facts should raise an internal consistency error. No transfer or external route to supply an owner was observed.

[Capture](../app/notifications.py#L72) compares only timestamp, training projection and previous values. Check the immutable reservation owner independently of the trainer link, which legitimately changes. Repeating the original owner after a new link correctly preserved recipients and read state.

### 7. Generated N3 documentation understates validation · contract §6

Inspect `GET /openapi.json` under `/api/notifications/{notification_id}/read`. The ID is a digit string with no numeric limits and the required CSRF string has no minimum length. The approved fragment uses integer 1–9007199254740991 and a nonempty header. Both new operations reuse an [open error model](../app/models.py#L254) with unrestricted code strings. The fragment closes those objects and enumerates codes. Runtime boundary and envelope checks passed. Align generated metadata while retaining the existing runtime checks and prior schemas.
