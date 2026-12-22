# INC-07 implementation validation

**2026-12-22 · IMPLEMENT_CHANGE · Local sports-centre prototype**

The approved contract is INC-07-IN-APP-INBOX-HTTP v0.1.0. It records the user's authorization and DEC-C07, DEC-C21, DEC-C22 and DEC-C23. [Contract and approval](../spec/contracts/increment-07-in-app-inbox-http-v0.1.0.md#approval-record)

The Slovak inbox lists a client's or trainer's own notices and saves read state per recipient. Booking, first cancellation and real training edits capture historical facts and recipients in the same SQLite transaction. Existing booking, staff and membership HTTP operations passed regression checks. Scope covers local in-app R-06 and the confirmation portion of AC-02-1, with R-07/I-05 access enforcement and the CP-08 dependency on booking and scheduling.

## Checks

Run commands from `prototype/`. Verification used Windows, Python 3.13.7 and Node 24.13.1. Browser and migration checks used disposable SQLite files. The browser and archive scripts were local verification helpers.

| Command | Observed result |
| --- | --- |
| `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short` | 211 passed in 64.72 s, including 25 INC-07 cases and the earlier increments. The existing Starlette TestClient deprecation warning appeared. |
| `node --test tests/mutations.test.mjs tests/training-times.test.mjs` | 7 passed. |
| `node --check app/static/inbox.mjs` and `& ./.venv/Scripts/python.exe -m compileall -q app tests` | Passed. |
| `& ./.venv/Scripts/python.exe -m pip check` | No broken requirements. |
| `& ./.venv/Scripts/python.exe tmp/inc07-upgrade.py` | Upgraded archived 0.1.1, 0.2.0, 0.3.0, 0.4.0, 0.5.0, 0.6.0 and 0.7.1 databases to 0.8.0. Verified repeat migration, preserved rows, empty inboxes, foreign keys and integrity. Existing OpenAPI operations, schemas and session scheme matched the INC-06 archive. The populated 0.7.0 path was exercised by SC-Y15 in the Python suite. |
| `node tmp/inc07-smoke.mjs` | Passed in Chrome 159.0.8154.59 at 1440, 390 and 320 CSS pixels. Verified rendered booking, capacity edit and cancellation, account switching, separate unread markers and keyboard retry. A lost mark response followed by a failed inbox read recovered on the next explicit refresh. Lost edit and cancellation responses reconciled without resubmitting. A single local booking took 165 ms from the test click to reconciled confirmation. Normal-load performance is **UNKNOWN**. |

## Requirement and acceptance evidence

The contract maps N1–N8 to responsible components and BR-N01–09. The table shows where the implemented behavior was exercised. The Python cases named below are in [test_notifications.py](../tests/test_notifications.py) unless noted.

| Requirement and operations | Acceptance | Evidence |
| --- | --- | --- |
| R-06 / CP-08 and R-07 / C-39 / I-05 · N1–N3 | SC-N01, SC-N02 | Tested role navigation, empty lists, distinct recipient IDs, private projections, request validation, precedence, no-store and indistinguishable foreign/missing IDs. |
| R-06 / CP-08 · N2–N3 | SC-N03 | Concurrent marks returned one saved time, later notices stayed unread, restart kept the receipt, and Chrome recovered a lost mark response after a failed refresh. |
| R-02 / AC-02-1/2 / CP-05 and R-06 · N4–N5, N7 | SC-N04, SC-N07 | Verified original responses, expiry cancellation, first versus repeated cancellation, rebooking, no backfilled confirmation, final-seat contention and one event per successful transition. |
| R-04 / CP-03 and R-06 · N6–N7 | SC-N05 | Tested silent publish and replay, trainer-only edits on empty sessions, notices for still-confirmed participants after capacity changes and event-time labels after renaming. Chrome exercised an edit with both client and trainer recipients. |
| R-02/04/07 and R-06 · N4–N7 | SC-N06 | Tested silent no-ops, history lock, invalid booking attempts and duplicate rejection. [Booking](../tests/test_acceptance.py), [scheduling](../tests/test_trainer_schedule.py) and [purchase](../tests/test_purchases.py) regressions cover established refusal and time boundaries. A separate notice-count assertion on every baseline refusal is **UNKNOWN**. |
| R-02 / R-04 / C-60 and R-06 · N4–N7 | SC-N08 | Tested recipient sets with booking or cancellation around training edits and both capacity reduction race outcomes. The scheduling regression suite covers the original details-edit history lock. |
| R-05 / R-07 and R-06 · N2–N3, N7 | SC-N09 | Tested both first-link/booking commit orders, missing links, future assignment guards, original ownership after replacement and session revocation after role change. |
| R-02 reliability / R-06 · N1–N7 | SC-N10 | Injected event failure, later-recipient failure and commit failure for all producers. Verified full rollback. An injected inbox read or mark failure preserved a committed reservation. Chrome exercised interrupted mark, edit and cancellation, keyboard and account switching. |
| R-06 and prior increment compatibility · N8 | SC-N11 | Verified archived upgrade paths, empty inbox on upgrade, repeat migration, a failed migration, restart with mixed read state and fresh seed/reset on disposable copies. |

## Follow-up to independent verification

The independent report records the failures observed before these corrections. The checks below were run after implementing the fixes. [Independent verification](independent-verification-inc-07.md#reproducible-issues)

| Finding | Fix and regression evidence |
| --- | --- |
| 1 · Logout response lost | The inbox clears its cards and count as soon as logout starts and discards pending responses. A lost logout response triggers a fresh session check. Chrome verified logout committed with the response lost, a failed session check followed by explicit retry, and an unsent logout. The inbox stayed blank until the session check completed. |
| 2 · Session expires before mutation | Booking, first cancellation, trainer edit and mark-read recheck expiry against the UTC instant used for the mutation inside the write lock. Tests advance the clock to exact expiry after initial authorization and verify 401 and unchanged SQLite state for all four operations and a mark retry. |
| 3 · Inbox module unavailable | The app loads the inbox module when opening the inbox. Chrome blocked the module and verified the schedule and login booted normally. The inbox offered a reload and recovered after the module became available. |
| 4 · Initial inbox session read fails | The inbox installs its refresh handler before the first session read. Chrome interrupted that read and recovered with the inbox retry action. Browser cases 1, 3 and 4 ran at 1440 and 320 CSS pixels. |
| 5 · Migration accepts damaged notices | Migration validates inbox keys, references, event facts, timestamps and required recipients. Regression fixtures with a broken payload, invalid timestamp, missing recipients, missing reservation owner or missing unique key all fail without changing the database. Healthy archived upgrades and the current schema remain usable. |
| 6 · Capture receives a conflicting owner | Capture verifies reservation owner, training and transition time against the saved reservation. The regression checks conflicting owner, training and timestamp, as well as an exact replay that preserves read state. |
| 7 · Generated OpenAPI metadata | The generated N3 parameters now include the safe integer bounds and nonempty CSRF header. The new inbox error schema is closed and lists the approved codes. The archive comparison found the prior OpenAPI paths, models and session scheme identical. |

The final `& ./.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --tb=short tests` run passed **222 tests** in 75.99 s, including 36 inbox cases, with the existing TestClient deprecation warning. The seven Node tests, syntax checks, Python compilation and dependency check passed. The browser reran booking, edit, cancellation, mark recovery, account switching and narrow layouts alongside the new cases. The migration CLI returned exit 1 with a safe error for a malformed stored notice. Schema 0.8.0 requires no additional conversion for healthy inboxes.
