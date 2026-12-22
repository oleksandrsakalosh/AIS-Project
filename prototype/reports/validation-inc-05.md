# INC-05 · Membership selection and history

**2026-12-22 · IMPLEMENT_CHANGE · Local course project**

**PASS** for the approved selection and history slice of R-03/CP-04. [INC-05 v0.1.0 approval](../spec/contracts/increment-05-membership-selection-http-v0.1.0.md#approval-record) · [Manifest](../spec/manifest.yaml) · [Slovak demo](../DEMO.md)

An active Client account can keep one unfinished selection. Memberships and saved choices have separate identities and lifecycles. No payment, membership activation or renewal was implemented. The full R-03 payment requirement, US-03 and external confirmation under I-03 remain outside this result.

## Follow-up on independent verification

Both [independent findings](independent-verification-inc-05.md#reproducible-issues) reproduced before correction. The original checks below did not cover the browser's own timer or a missing legacy membership table. The following results supplement that run.

| Finding | Retest from `prototype/` |
| --- | --- |
| SC-M10 · BR-M06 | **PASS**. Transport and body-read failures now become `network` before server error handling. In `node tmp/inc05/timeout.mjs`, Chrome at 390 px held Anna's first 30-day save for 11.5 seconds. At 10.5 seconds the original payload remained in tab storage, only one POST had been sent and neither plan was selectable. After reload, **Odoslať znova** sent the identical payload and request ID. History showed one checkout and the retry record cleared. The browser harness is local and ignored. Two permanent Node tests cover abort during request and body read. |
| SC-M14 · BR-M08 | **PASS**. Migration checks required membership columns before upgrading or reporting a current schema. A disposable seed from `b1b7642` with `memberships` renamed caused `python -m app.migrate --db <copy>` to exit 1 twice with a membership diagnostic. The SQLite dump stayed identical at 0.5.0 with neither new table. `test_SC_M14_refuse_unusable_memberships` checks missing tables and missing columns on 0.5.0 and 0.6.0. All five intact archived upgrades passed again with `& ./.venv/Scripts/python.exe tmp/inc05/upgrade.py`. |
| Regression suite | **PASS**. `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` passed 150 tests in 38.31 s with the existing Starlette warning. `node --test tests/mutations.test.mjs tests/training-times.test.mjs` passed 7 tests. `node tmp/inc05/smoke.mjs` passed at 1440, 320 and 390 px. Syntax checks for app.js and mutations.mjs and `git diff --check -- .` passed. |

## Original checks and commands

Commands ran in `prototype/` with fictional data and disposable databases. The two browser and archive scripts were temporary local checks in ignored `tmp/inc05/`. The repeatable API and database tests are in [test_memberships.py](../tests/test_memberships.py).

| Command or check | Observed result |
| --- | --- |
| `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` | **PASS** on Python 3.13.7. 146 passed in 37.87 s including 18 new cases. One existing Starlette TestClient deprecation warning about httpx. |
| `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | **PASS** on Node 24.13.1. All five existing tests passed. |
| `node --check app/static/app.js` and `node --check app/static/memberships.mjs` | **PASS** for both browser modules. |
| `& ./.venv/Scripts/python.exe -m pip check` and `& ./.venv/Scripts/python.exe -m compileall -q app tests` | **PASS**. No application dependency changes. |
| `python tmp/inc05/upgrade.py` | **PASS**. Used `git archive --format=zip <revision> prototype/app` from the workspace root with 5a321c7, dfb351a, a8c2389, 3a57ca4 and b1b7642. Each archived `python -m app.seed --db <file>` produced a database for two runs of the current `python -m app.migrate --db <file>`. Schemas 0.1.1 through 0.5.0 upgraded to 0.6.0 with two plans and zero checkouts. The second runs reported already current. Original business row values, SQLite integrity and foreign keys checked successfully. |
| Live OpenAPI comparison in the same archive check | **PASS**. All 17 paths and 31 schema definitions from b1b7642 were unchanged. The new four paths expose five operations M2–M6. Runtime API version 0.5.0. |
| `npm install --prefix tmp/inc05 playwright-core --no-fund --no-audit --ignore-scripts --fetch-retries=1` then `node tmp/inc05/smoke.mjs` | **PASS**. Playwright Core 1.66.1 drove headless Chrome 159.0.8154.59 on loopback Uvicorn using a fresh temporary database. Checked widths 1440, 320 and 390 CSS pixels at height 900 with America/New_York browser time. No horizontal overflow or page exceptions in the exercised flows. |
| `git diff --check -- .` | **PASS**. Git printed Windows line-ending notices. |

## Requirements and scenarios

| Local scenarios | Evidence and result |
| --- | --- |
| SC-M01/02 · R-03/CP-04, R-01 | **PASS**. `test_SC_M01_M02_new_client_empty_and_reopen` covered registration, both plans, empty history, stored terms, sign-out, new app instance, withdrawal and replay. Chrome tested manual login after signup, preview, discard, save, refresh and reopen. A checkout alone left current membership null. |
| SC-M03/04 · R-03/CP-04 | **PASS**. `test_SC_M03_M04_snapshot_conflict_and_abandon` exercised price changes, unavailable plans, stale versions, immutable receipts and ID-specific repeated abandonment. Chrome dismissed confirmation, confirmed cancellation, saved a different plan and showed both records. |
| SC-M05/06 · R-03 consistency | **PASS**. `test_SC_M05_M06_simultaneous_creates` and `test_SC_M06_save_against_abandon` used independent sessions, a barrier and controlled write lock ordering. Identical creates returned one receipt, competing keys produced one pending choice, and simultaneous deletes recorded one transition. |
| SC-M07/08 · R-07, I-05 | **PASS**. `test_SC_M07_access_and_ownership` and `test_SC_M08_strict_validation_and_precedence` checked redirects, staff including linked and unlinked trainers, expired sessions, foreign IDs, CSRF before input errors, duplicate fields, malformed bodies, unsafe IDs and attempts to override server data. |
| SC-M09 · R-07, DEC-C09 | **PASS**. `test_SC_M09_disable_race` covered both commit orders for disable against save and abandon. Re-enabling preserved data and required a new session. Existing SC-A05 covers the future booking guard. |
| SC-M10/11 · R-03 persistence and recovery | **PASS**. `test_SC_M10_M11_failed_commit_lock_and_reconciliation` injected write failures using SQLite triggers, exhausted a lock wait and interrupted reads. Chrome lost committed POST and DELETE responses without automatic replay. At 320 px a failed follow-up read locked controls until retry. At 390 px a dropped uncommitted POST was explicitly retried after reload with the identical payload and key. |
| SC-M12/13 · R-02/CP-05, I-02/I-06 | **PASS**. `test_SC_M12_membership_boundaries_and_booking` and `test_SC_M13_booking_waits_for_selection_across_expiry` verified pending/expired fixtures, exact period boundaries, a booking queued behind checkout, duplicate precedence, eligibility and cancellation. Existing booking tests covered start time, ownership and the final-seat race. |
| SC-M14 · R-03/CP-04, R-07 | **PASS**. `test_SC_M14_upgrade_rollback_restart_reset` covered a failed upgrade with rollback, preserved sessions and bookings, restart with the same database, receipt replay, repeat initialization and explicit reset. Archived upgrades are listed above. |

**UNKNOWN** for physical mobile devices and formal accessibility conformance. The browser checks used emulated viewport sizes. The existing workspace runtime database remains at 0.1.1. Use the [explicit upgrade](../README.md#dáta-reštart-a-reset) before starting the updated server against that file. No reset is required.
