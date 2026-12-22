# INC-06 · Simulated purchase and renewal

**2026-12-22 · IMPLEMENT_CHANGE · Local course project**

[Approved contract v0.1.0](../spec/contracts/increment-06-simulated-purchase-renewal-http-v0.1.0.md#approval-record) · [Manifest](../spec/manifest.yaml) · [Demo walkthrough](../DEMO.md)

The approved local slice of R-03 and CP-07 is implemented. An owned checkout can record a decline, timeout or successful simulation. Only success commits a settlement and one membership period. Checkout, payment and membership writes use one SQLite transaction. Existing booking routes use the effective period at booking time and preserve reservation ownership, capacity and cancellation rules.

## Follow-up on independent verification

The findings in the [independent verification report](independent-verification-inc-06.md#reproducible-issues) were addressed in implementation and retested on disposable databases.

| Finding | Fix and evidence |
| --- | --- |
| SC-Y10 · A recorded decline still offered resend | When history contains an attempt committed after the first status lookup, the browser checks the checkout, key and scenario and reads the exact attempt again. It clears the recovery intent on confirmation. A failed second lookup keeps writes disabled. `node tmp/inc06/recovery-race.mjs` passed the held-404 reproduction in Chrome at 1440 and 320 px and the failed second lookup at 320 px. Exactly one decline was recorded in each case. The ordinary `node tmp/inc06/smoke.mjs` run also passed at 1440, 320 and 390 px. |
| SC-Y15 · A changed paid period rewrote its receipt | Migration checks the paid period against its saved terms and the membership in effect at settlement, including the exact start and number of UTC days. Schema 0.7.1 stores original dates on the settlement. Status reads and replays use those dates. Tests refused an altered 30-day grant without modifying the database, preserved the original receipt and verified that populated 0.7.0 data upgrades only when its existing dates are consistent. |
| SC-Y15 · A missing checkout index passed integrity checks | Migration verifies the pending-checkout index's uniqueness, owner column and partial predicate. Tests rejected a missing index and replacements with the wrong uniqueness, column or predicate. Refusals preserved the pre-check database. |

`& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` passed **186 tests** in 52.18 s with the existing Starlette TestClient deprecation warning. The seven Node tests, membership JavaScript syntax check and `git diff --check` passed. `& ./.venv/Scripts/python.exe tmp/inc06/upgrade.py` upgraded all six archived schemas to 0.7.1 and verified data preservation, integrity, repeat migration and unchanged booking and staff OpenAPI. The populated 0.7.0 path was exercised by the Python suite.

## Checks

The checks below are from the initial INC-06 implementation, before the 0.7.1 follow-up.

Commands ran from `prototype/`. API tests used disposable SQLite files and fictional accounts. The browser and archive harnesses are in the ignored `tmp/` directory.

| Command | Result |
| --- | --- |
| `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` | **PASS.** 175 tests, including 25 INC-06 cases. One existing Starlette TestClient deprecation warning about httpx. |
| `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short tests/test_purchases.py -k decline_and_success` | **PASS.** Two additional cases test both commit orders for a decline racing a success. |
| `node tmp/inc06/smoke.mjs` | **PASS.** Chrome 159.0.8154.59 on loopback at 1440, 320 and 390 CSS pixels with an America/New_York browser timezone. Checked simulation controls, result history after reload, stale response recovery and schedule access. Inspected the rendered 320 px purchase form. |
| `node tmp/inc05/smoke.mjs` | **PASS.** Existing selection, abandonment, recovery and responsive browser walkthrough at all three widths. |
| `& ./.venv/Scripts/python.exe tmp/inc06/upgrade.py` | **PASS.** Compared rows and references on disposable databases built from `5a321c7`, `dfb351a`, `a8c2389`, `3a57ca4`, `b1b7642` and `82da47e`. Schemas 0.1.1 through 0.6.0 upgraded to 0.7.0. Reruns reported current. Integrity and foreign-key checks passed. Live OpenAPI preserved the original booking and staff operations, added Y1/Y2 and exposed the approved membership changes. |
| `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | **PASS.** Seven existing tests. |
| `& ./.venv/Scripts/python.exe -m pip check`, `& ./.venv/Scripts/python.exe -m compileall -q app tests` and `node --check` for `app/static/app.js` and `app/static/memberships.mjs` | **PASS.** Dependencies and syntax. |

## Acceptance evidence

The test names in [test_purchases.py](../tests/test_purchases.py) carry their contract scenario IDs. Booking regressions run with the rest of the Python suite.

| Requirement and cases | Evidence |
| --- | --- |
| R-03/CP-07 · SC-Y01/02 | Signup and first purchase, durable decline and timeout reads, immutable replay, one entitlement and a separate booking. The browser exercised all three outcomes. |
| R-03/I-02 · SC-Y03/04 | Existing eligibility survives a failed or future renewal. Tested the second-renewal refusal, exact handover, late purchase, Dana's legacy pending fixture, a future legacy grant and UTC duration through daylight saving. |
| R-03/CP-04 · SC-Y05 | Rejected changed and withdrawn offers. Preserved original selection and success receipts across expiry and withdrawal. |
| R-07/I-05 · SC-Y06/07/12 | Session and role denial, same 404 for foreign and missing choices, association checks, CSRF precedence and strict input. Tested logout versus replay, disable versus purchase in both orders and history after re-enable. Existing tests cover the future reservation guard. |
| R-03 consistency · SC-Y08/09 | Independent requests covered identical keys, competing successes, a decline against a success, replay against a successor purchase, and success against abandonment in both commit orders. INC-05 tests also cover competing saves and repeated abandonment. |
| R-03 recovery · SC-Y10 | At 320 px the harness dropped a committed success response and failed its first status lookup. The next read recovered one result. At 390 px the first POST hit the browser timeout, a status read preceded explicit retry after reload and the retry reused the original key and input. API tests covered simultaneous same-key delivery. |
| R-03 audit and rollback · SC-Y11 | Forced SQLite failures in attempt, grant, settlement and checkout writes, an exhausted write lock and an actual deferred-constraint error at commit. Readback showed no partial result. Existing tests cover failed membership page reads. |
| R-02/CP-05 · SC-Y13/14 | Ran both purchase versus booking orders. Crossed expiry with and without a successor during a booking lock wait. Crossed expiry during settlement before commit and verified the recalculated period. Existing tests cover starts, final-seat contention, duplicate priority, ownership, cancellation and staff schedule privacy. |
| R-03/CP-07 · SC-Y15 | Upgraded populated 0.6.0 data with its original selection receipt and membership sequence. Verified restart and replay, missing-table refusal, demo reset and all six archived schema upgrades. |

Physical mobile devices and formal accessibility conformance are **UNKNOWN**. Browser coverage used emulated viewport widths. The working runtime database was inspected read-only and is at schema 0.1.1. Run the documented local migration before starting INC-06 against that file. [Database upgrade](../README.md#dáta-reštart-a-reset)
