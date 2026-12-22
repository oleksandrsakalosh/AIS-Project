# Independent verification of INC-05

2026-12-22 · VERIFY_CHANGE · Sports-centre booking prototype

**FAIL for full acceptance.** The browser loses an unresolved save after its own timeout. The upgrade also accepts an unusable legacy database. Both failures were reproduced independently of the passing regression suite. The final section gives the steps.

The [manifest](../spec/manifest.yaml) approves [INC-05 v0.1.0](../spec/contracts/increment-05-membership-selection-http-v0.1.0.md) alongside [booking v0.1.1](../spec/prototype.md). This review covers the working tree, including untracked INC-05 files. Only this report was added. Checks used fictional accounts and disposable SQLite files. The runtime database, implementation, tests, approvals and [implementation report](validation-inc-05.md) were left intact.

## Scope and evidence

R-03 / CP-04 is **partial**. Comparing offers, retaining server terms, one pending choice per client, reopening, abandonment and history worked. Recovery and migration have the exceptions below. Entitlements remain **seeded**. Registration and selection grant no membership. Payment, activation, renewal, US-03 and external confirmation under I-03 are outside approval. R-07 client access and R-02 / CP-05 booking passed the scoped checks.

PowerShell from `prototype/` with `$env:PYTHONDONTWRITEBYTECODE='1'`. Reviewed [setup](../README.md) and [Slovak demo](../DEMO.md) against the running app.

| Commands | Result |
| --- | --- |
| `& ./.venv/Scripts/python.exe --version` and `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` | **PASS** Python 3.13.7, 146 passed in 37.00 s. One Starlette TestClient deprecation warning for httpx. |
| `node --version` and `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | **PASS** Node 24.13.1, five passed. |
| `node --check app/static/app.js`, `node --check app/static/memberships.mjs`, `& ./.venv/Scripts/python.exe -m pip check`, `git diff --check -- .` | **PASS** Syntax, installed dependencies and tracked diff whitespace. |
| `& ./.venv/Scripts/python.exe tmp/inc05/upgrade.py` | **PASS** for intact fixtures from 5a321c7, dfb351a, a8c2389, 3a57ca4 and b1b7642. All five upgraded twice to 0.6.0 with preserved business row values, clean integrity and foreign keys, two plans and zero choices. OpenAPI retained 17 paths and 31 schemas from b1b7642 and added M2–M6. |
| From `tmp/inc05`, PowerShell here-strings piped to `node --input-type=module` | **PASS** for the standard demo. Used the local smoke.mjs harness in memory with screenshots omitted and navigation from profile and own reservations added. Chrome 159.0.8154.59 on loopback Uvicorn, 1440, 320 and 390 × 900 CSS pixels, America/New_York. All three passed without overflow or page exceptions. Additional probes below used the same launch and login setup. |

The two tmp helpers are local, ignored files. Browser checks used the installed environment. **UNKNOWN** for a clean install, physical devices, formal accessibility and a full interactive administrator bootstrap.

## Requirement and scenario results

Scenario numbers correspond to the named tests in [test_memberships.py](../tests/test_memberships.py), supplemented by browser and archive checks.

| Requirement → rule → operation | Scenarios | Result |
| --- | --- | --- |
| R-03 / CP-04, R-59 → BR-M03/04/07 → M1–M5 | SC-M01/02 | **PASS** Registration, manual login, three navigation links, €30 and €75 offers, preview and discard, empty lists, withdrawn offers, restart and reopen. Anna, Cyril and Dana kept their membership states. |
| R-03 → BR-M03/04/05 → M2–M6 | SC-M03/04 | **PASS** Stale and unknown plans refused, terms preserved, dismissal sent no DELETE, repeated abandonment kept the timestamp and left a successor untouched. |
| R-03 → BR-M04/05 → M4/M6 | SC-M05/06 | **PASS** Independent concurrent posts, same-key conflict, owner-scoped replay, one pending winner, simultaneous abandonment and both save versus abandon orders. |
| R-07 / I-05 → BR-M01/02 → M1–M6 | SC-M07/08 | **PASS** Session and staff denials, owner filtering, indistinguishable foreign and absent IDs, CSRF precedence and strict input rejection. |
| R-07 / DEC-C09 → BR-M05 → M4/M6 | SC-M09 | **PASS** Both disable race orders, session revocation and retained choices. Account tests also covered the future reservation guard. |
| R-03 → BR-M06 → M1/M3–M6 | SC-M10 | **FAIL** Dropped committed POST and DELETE responses reconciled. A failed history read blocked changes. A dropped unsent POST survived reload with the same key. The app timeout failed separately below. |
| R-03 → BR-M02/05/06 → M1–M6 | SC-M11 | **PASS** Injected write failures rolled back, lock exhaustion and interrupted reads returned safe errors. Chrome offered read retry after failed history retrieval. |
| R-02 / CP-05, I-02/I-06 → BR-M07 → M3/current/reservations | SC-M12/13 | **PASS** Effective period boundaries, no entitlement from selection, preserved seat, cancellation after expiry, expiry during lock wait, duplicate and start precedence. |
| R-03 / CP-04 → BR-M08 → migration and restart | SC-M14 | **FAIL** Valid upgrades, injected table collision rollback, replay, restart and explicit reset passed. Missing entitlement storage went undetected. |

### Booking regressions

[Acceptance tests](../tests/test_acceptance.py) use the matching SC-P identifiers. The browser check also used [mutation tests](../tests/mutations.test.mjs).

| Scenarios | Result |
| --- | --- |
| SC-P01–05 | **PASS** Login, schedule and trainer reads, persisted booking, full training and eligibility boundaries. |
| SC-P06–09 | **PASS** Duplicate precedence, cancellation history, repeat after start, rebooking and old cancellation isolation. |
| SC-P10–13 | **PASS** Owner scoping, client mismatch, authentication and role precedence, exact start boundary. |
| SC-P14 | **PASS** One final-seat winner, one capacity refusal, same-client contention, cancellation races and fresh clock after waits. |
| SC-P15–19 | **PASS** Reopen, CSRF, expired owner cancellation, rollback, unavailable storage, initialization and reset protections. |
| SC-P20 | **PASS** Chrome at 1440 and 320 px. Signed in as Anna, saw past training labels, intercepted one booking POST after commit and dropped its response. A Slovak warning appeared, exactly one POST was sent, own-list cancellation showed ZRUŠENÁ and logout succeeded. Node covered failed reconciliation. |

## Reproducible issues

### 1. A timed-out save loses its retry identity

**FAIL · BR-M06 / SC-M10.** [app.js lines 58–71](../app/static/app.js#L58) passes through errors with a truthy code. Chrome's AbortError has a numeric code. [memberships.mjs lines 205–210](../app/static/memberships.mjs#L205) recognizes only three string codes as uncertain and clears the intent for other failures.

1. Start a fresh demo on loopback. Sign in as Anna in Chrome at 390 px and open Členstvo with no pending choice.
2. In Playwright intercept the first POST to `**/api/memberships/checkouts`. Record its JSON, hold it without forwarding for 11,500 ms and then abort it. Allow history and all other reads through.
3. Choose 30 days and save. At 10,500 ms, after the app's 10-second timeout, inspect the page and session storage.
4. The page showed “Operáciu sa nepodarilo dokončiť. Obnovte údaje.” and “Nemáte uložený výber.” Both plan buttons returned. The key `pohyb.membership-action` was absent. Choosing the same plan and saving again produced a different request_id on the second POST.

Expected an explicit **Odoslať znova** with the original payload and key until the result is resolved. An empty history read cannot rule out a late commit. No duplicate pending row was observed.

### 2. Migration reports success without a usable memberships table

**FAIL · BR-M08 / SC-M14.** [migrate.py lines 129–150](../app/migrate.py#L129) checks metadata and training data but misses this broken prerequisite.

1. From the repository root extract `git archive --format=zip b1b7642 prototype/app` into a temporary directory. From its prototype directory run the project virtual environment's Python with `-m app.seed --db <disposable-file>`.
2. On that copy alone run `ALTER TABLE memberships RENAME TO unavailable_memberships` and commit. This simulates a damaged 0.5.0 schema while retaining the rows.
3. From the current prototype run `& ./.venv/Scripts/python.exe -m app.migrate --db <disposable-file>` twice. The probe used a Python here-string piped to `& ./.venv/Scripts/python.exe -` to run these steps and query metadata and sqlite_master.
4. Observed “Demo database upgraded.” then “Demo database is already current.” Metadata advanced to 0.6.0 and both membership_plans and membership_checkouts existed while memberships was absent. Current membership and history require that table.

Expected a diagnostic and failed upgrade with version 0.5.0 and neither new table created. No loss of rows on a healthy upgrade was observed.
