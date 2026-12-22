# INC-06 · Simulated purchase and renewal

**INC-06-SIMULATED-PURCHASE-RENEWAL-HTTP v0.1.0 · Approved for local implementation · 2026-12-22**

A client opens their saved choice on **Členstvo**, chooses a simulated result and confirms once. A successful simulation buys one period in the local demo. A decline or simulated timeout leaves a visible attempt and the choice open. The client can return later to see exactly what happened. **No money moves.** Booking remains a separate action.

[Manifest](../manifest.yaml) · [Prepared INC-06 scope](../drafts/course-project-preparation.md#implementation-increments) · [Decision proposals](../drafts/course-project-preparation.md#decisions-for-the-user) · [INC-05 approval](increment-05-membership-selection-http-v0.1.0.md#approval-record) · [Booking approval](../approval-v0.1.1.md)

## Approval record

On 2026-12-22, after reviewing v0.1.0, the user said “I accept recommended decisions. Record it and move to IMPEMENT_CHANGE.” This approves this exact contract and its proposed amendments for the local course project and authorizes IMPLEMENT_CHANGE.

- **DEC-C05 and DEC-C06** approve one future prepaid renewal and durable local simulation with a terminal timeout.
- **DEC-C17 and DEC-C18** require current offer terms and allow purchase alongside an unchanged legacy pending fixture.
- **DEC-C19 and DEC-C20** set duration in elapsed UTC days and approve the coordinated API and browser update.

Sections 3–7 specify the approved behavior. Section 1 preserves the options presented at review. DEC-C15/16 still govern one unfinished choice and the saved terms.

## 1. Decisions for review

| Decision | Recommended behavior in this version | Alternative and consequence |
| --- | --- | --- |
| **DECISION REQUIRED · DEC-C05** — May a client renew early? | Allow one manually prepaid period after the effective one, even for a different plan. First or late purchases start at settlement. A second future period is refused. This preserves continuous access and I-02. | Apply the C-02 example at payment. Return `409 membership_active` until expiry. Clients may still save under INC-05 but must return after expiry and may lose access between periods. Remove the early-renewal branch. |
| **DECISION REQUIRED · DEC-C06** — What confirms a purchase? | Adopt the prepared local simulation. One synchronous, durable result per attempt. Only simulated success settles and grants atomically. A recorded simulated timeout is final for that attempt. Permit another deliberate attempt after either negative result. | Treat timeout as unresolved. Add a processing state, resolution operation and authority, and block retries and abandonment until resolved. If actual external confirmation is required, defer activation and design a separate ADR-003 integration. The local demo cannot verify external I-03. |
| **DECISION REQUIRED · DEC-C17** — What if the offer changed after saving? | Require the saved plan to remain selectable with identical version and terms. Refuse stale purchases before simulation and keep original history. The client abandons and selects again to consent to new terms. | Honor the immutable saved offer indefinitely, including withdrawn plans. Clients keep the old price and duration. Remove the offer checks in §4 and accept the resulting price guarantee. DEC-C16 alone promises only retention. |
| **DECISION REQUIRED · DEC-C18** — How does a legacy pending membership affect purchase? | Keep Dana's unpaid fixture unchanged and ineligible. Allow a separate purchase now. A future **stored active** grant, unlike that fixture, occupies the renewal slot. | Block purchase while an unexpired stored pending row exists. Add `409 membership_pending`. Dana must wait for expiry or a separately designed resolution process. There is no checkout or price proving that row was paid. |
| **DECISION REQUIRED · DEC-C19** — What does a plan day mean? | Use 24 elapsed hours per day in UTC. The client sees exact boundaries and may see the local expiry hour shift at daylight saving changes. | Use Bratislava calendar days at the same local time. Terms then vary by an hour across clock changes and require rules for missing or repeated local times and revised boundary examples. |
| **DECISION REQUIRED · DEC-C20** — How should INC-05 callers transition? | Approve the in-place changes in §2 for the local server and its bundled UI together. Refresh open tabs on upgrade. This keeps one history and one abandonment route. | If strict older callers must continue, version the affected reads and abandonment operation separately and define a legacy projection and write guard before rollout. Old callers cannot represent a settled choice or multiple periods. |

DEC-C17–20, operation IDs Y1–Y2 and BR-Y/SC-Y identifiers are local proposals. Changing a branch requires reconciling its affected rules, schemas and scenarios before approval.

## 2. Scope, evidence and impact

**Partial R-03** (product owner, must, draft), R-40 and R-59. [Project pp. 2–5, 11–19](../../../docs/Informačný_systém_pre_správu_športového_centra.pdf) names AC-03-1 without detailed steps. The scenarios below exercise a local analogue of US-03 and T-03. [GAP pp. 5–6](../../../docs/GAP_Analysis_IS_sportoveho_centra.pdf), [Migration 07](../../../diagrams/PNG/07_Implementation_and_Migration_Viewpoint.png) and ADR-002 stage payments in Gap B after CP-04, despite the broad iteration list on p. 2. INC-06 adapts CP-07 after INC-05. It does not deliver the external gateway, external confirmation under I-03 or full R-03. [Requirements 16](../../../diagrams/PNG/16_Requirements_Realization_Viewpoint.png) uses R3 for R-40 and C2 for C-39. The PDF's C-02 is a different identifier.

| Evidence and service | Responsibility in the local application |
| --- | --- |
| [Cooperation 01](../../../diagrams/PNG/01_Application_Cooperation_Viewpoint.png), [Structure 02](../../../diagrams/PNG/02_Application_Structure_Viewpoint.png), [Layered 11](../../../diagrams/PNG/11_Layered_Viewpoint.png) | Client Portal presents **Správa členstva** through the client REST interface. Memberships (Modul členstiev, Správa členstiev) owns plan, checkout, periods and eligibility. It asks Payments (Modul platieb, Evidencia a spracovanie platieb) for an attempt result. Payments owns attempts and simulated settlements. Reservations (Správa rezervácií) consumes eligibility and Schedule and Capacity supplies training availability. |
| [Usage 03](../../../diagrams/PNG/03_Application_Usage_Viewpoint.png), [Service Realization 17](../../../diagrams/PNG/17_Service_Realization_Viewpoint.png), [Business 06](../../../diagrams/PNG/06_Business_Viewpoint.png) | These group services more broadly and involve Reception in member or payment workflows. Users and Permissions supplies authentication and authorization. DEC-C01 limits local Reception to schedule and aggregate reads. No staff proxy, reservation charge, cash, refund, automatic renewal or INC-07 notification. |
| [Information 08](../../../diagrams/PNG/08_Information_Structure_Viewpoint.png), [Technology 20](../../../diagrams/PNG/20_Technology_Usage_Viewpoint.png) | Keep Client, Membership, Payment and Reservation distinct. Storage provides the local SQLite transaction. Sharing this store with simulated Payments is a proposed local decision under DEC-C06. No independent commit, event bus, gateway, webhook, credentials, card data or external traffic. Keep the loopback FastAPI/Jinja2 application. |

These are supplied EA exports without a verified current model baseline. [Product 15](../../../diagrams/PNG/15_Product_Viewpoint.png) and PDF p. 18 show **examples**. C-02 takes a client and type at `POST /memberships`, returns an ID with `pending_payment` and rejects active members. INC-05 already separates the checkout. C-03 takes an entitlement or reservation ID and amount at `POST /payments`, returning a settled payment ID or 402/504. Y1 uses an owned checkout, server terms and a simulation selector, retains the error codes and adds recoverable identity. Neither example path becomes a local alias. ADR-003's external boundary stays intact.

### Impact on approved contracts

| Existing agreement | Change requiring approval |
| --- | --- |
| [POC-BOOKING v0.1.1 §§1–3, DEC-P02 and API §6](../prototype.md#6-approved-api-contract) | Extend the seeded, read-only scope to simulation-driven grants. **Semantic extension** of `GET /memberships/current` and the membership lookup for booking to multiple rows (§5). Keep its wire shape and all reservation operations, DEC-P03–07 and BR-P01–09. No direct edit of membership data. |
| [INC-05 v0.1.0 M1, M3, M5 and §7](increment-05-membership-selection-http-v0.1.0.md) | Replace the payment-unavailable message and add simulation and result controls. **Breaking** for closed schemas. M3 removes `memberships.maxItems: 1` and adds required `attempts`. M3/M5 Checkout gains `settled`. A settled row retains `abandoned_at:null`. Old UI logic that tests only for abandonment could offer cancellation incorrectly. |
| INC-05 M4, M6 and BR-M03–08 | Extend `pending → abandoned` with the alternative `pending → settled`. Either terminal state frees the pending slot. **New M6 refusal** `409 checkout_settled`. Preserve original M4 receipts, M2 and the M4/M6 success schemas. Replace the single-row limitation and extend recovery and migration. Selection alone still grants nothing. |
| [INC-01](../inc-01-client-account.md), [INC-02](increment-02-account-administration-http-v0.1.0.md#7-approval-and-decisions), [INC-03](increment-03-catalog-administration-http-v0.1.0.md#7-approval), [INC-04](increment-04-trainer-scheduling-http-v0.1.0.md#7-approval) | **No contract changes.** DEC-C08 keeps signup account-only despite the waiting membership on PDF p. 18. Retain manual login, staff restrictions, revocation, DEC-C10 labels, DEC-C14 schedule refresh and capacity rules. Keep Členstvo links from `/profile`, `/my-reservations` and `/schedule`. No new fields on account, staff, training or reservation screens. |

## 3. Client interactions and HTTP operations

**BR-Y01 · Access and error order.** Use same-origin `poc_session`. Only an active `client` may use these membership operations, exclusively against their own data, regardless of current membership. Apply INC-05 BR-M01/02 to Y1/Y2 and M2–M6, including replays. Authorize reads in the returned snapshot. A read authorized before revocation may finish. Use `Cache-Control: no-store`. Keep secrets, raw payloads and private history out of logs.

1. Missing, invalid, expired or revoked session, including disabled account → `401 unauthorized`. Valid admin, reception or trainer, linked or unlinked → `403 forbidden`.
2. POST and DELETE require the current `X-CSRF-Token` from `GET /session` → `403 csrf_invalid` before parsing.
3. Return `422 validation` for unexpected query parameters, bodies on GET/DELETE, malformed UTF-8/JSON, wrong POST media type, duplicate, missing, mistyped or extra keys, invalid path IDs or enum values. POST accepts exactly the specified `application/json` object. Reject owner, role, amount, currency, dates, duration, reservation ID, payment ID and supplied outcome/status. The scenario is only a local test input. The server alone determines whether an attempt can run and resolves the recorded result.
4. Apply the route checks below. Use the same safe `404 checkout_not_found` for absent and foreign checkout IDs. No information about another owner's keys or attempts.

Numeric IDs introduced here and plan numbers are integers 1–9007199254740991, ASCII decimal digits in paths, with no boolean, fraction, exponent or quoted number in numeric body fields. `request_id` and `attempt_id` are canonical lowercase UUIDv4 strings. Times are UTC RFC 3339 with `Z`. All membership API errors here use `{"error":{"code":"…","message":"…"}}` with safe text. Unavailable storage or exhausted lock retries → `503 storage_unavailable`, other unexpected errors → `500 internal_error`. Roll back uncommitted changes. Only the two recorded simulation outcomes below use 402/504. Existing baseline APIs keep their own validation formats.

### Reused access interactions

Keep [session and login operations](../prototype.md#operations) and [account administration](increment-02-account-administration-http-v0.1.0.md#4-operations-and-payloads). `GET /session` returns 200 with user or null and CSRF context. `POST /login` with username, password and CSRF rotates the session on 200 or returns 401 invalid_credentials for bad or disabled credentials. `POST /logout` with current CSRF clears that session on 204. A repeat with fresh anonymous CSRF is harmless. Invalid CSRF precedes validation. Only an active admin can change account status with target ID, status, expected version and CSRF. A real change advances the version on 200. Preserve 404 for missing account, 409 for stale version and the INC-02 disable guards, including `409 future_reservation`. No staff account projection includes payment data.

### M1 · Browser journey

| Interaction on `GET /memberships` | Input, result and exit |
| --- | --- |
| Open, refresh or revisit | An authenticated client receives 200 Slovak HTML. Load plans, history and current state. Distinguish no membership, no selection, no offers and no attempts. Show **Moje členstvo**, **Uložený výber**, **Ponuka členstiev**, **História** at desktop and phone widths. Show EUR to two decimals and Europe/Bratislava times, including offset where ambiguous. Visitor/revoked → 303 `/login`, staff → 303 `/staff`. Page error → safe 503/500. |
| Select, resume or abandon | Preview a plan locally. **Uložiť výber** submits M4. Keep “Uloženie výberu neaktivuje členstvo.” **Otvoriť výber** reads M5. Confirm **Zrušiť výber** before M6. Dismissing a preview or confirmation makes no write. A pending choice blocks another save. Show both terminal states read-only. |
| Purchase or manually renew | For the exact pending ID display saved terms, whether success would start now or at current expiry, and “Simulácia platby. Nebudú vám účtované žiadne peniaze.” Indicate a blocked renewal or stale plan and let the client wait or abandon. Require an explicit **Úspech**, **Zamietnutie** or **Časový limit** choice and **Potvrdiť simuláciu**. Explain that settlement time determines the actual period. Send Y1 once. Leaving before confirmation preserves the selection. |
| Inspect result, retry or return to schedule | Show simulation labels on each outcome, price, attempt time and, on success, the linked period and whether scheduled or effective. Use Y2 for exact status and M3/M5/current for live state. Offer **Nový pokus** only after a known failure on a still eligible pending choice. Never claim active access from a receipt. Refresh current state on return to `/schedule`. No implicit booking. |

On 401 or role denial clear private state and route to login or the permitted landing page. Clear old account data and pending actions on logout or account switch. On CSRF failure refresh the session and require reconfirmation. Explain invalid input in Slovak. Clear stale checkout detail on checkout_not_found. Keep saved terms visible on plan_not_found. Handle attempt_not_found under BR-Y05. On conflict refresh and show the reason. Never retarget another choice. On unavailable or inconsistent reads block mutations and offer **Skúsiť znova**. Do not invent empty history.

### JSON operations

For the operation table, `C` means `/api/memberships/checkouts` and `D` means `C/{checkout_id}`. All reads are side-effect free. §7 defines the changed and new wire models.

| Operation | Input and successful result | Refusal or other outcome after BR-Y01 |
| --- | --- | --- |
| M2 · `GET /api/memberships/plans` | Session only → 200 `{items:[Plan,…]}` selectable plans by ascending ID. Keep 30 days at €30 and 90 at €75, initially version 1. | Empty list valid. Failed lookup is a read error. |
| M4 · `POST C` | `{plan_id,plan_version,request_id}` + CSRF → 201 original pending Checkout. Save owner, unique selection key, immutable server terms and time once. Replay same owner/key/fields even after settlement, withdrawal or abandonment returns the original 201. | In order, changed fields under a saved key → `409 create_request_conflict`, absent/withdrawn → `404 plan_not_found`, stale version → `409 plan_changed`, existing pending → `409 checkout_pending`. No receipt on refusal. A prepaid period does not block saving. |
| M5 · `GET D` | Exact ID → 200 live Checkout with saved terms in any state. | 404 checkout_not_found. |
| M6 · `DELETE D` | Exact ID + CSRF → 200 abandoned Checkout. Record owner and abandonment time once. Repeating returns the same row. Retain all attempts. | 404 checkout_not_found, then 409 checkout_settled. Never undo settlement or affect a successor. |
| **Y1 · `POST D/attempts`** | Exact ID + CSRF + `{attempt_id,scenario}`. For `success`, return **201 Attempt** with `outcome:settled`, settlement ID and period after one atomic commit. | §4 checks in order. `decline` → **402 payment_declined**, `timeout` → **504 gateway_timeout**. Commit the failed Attempt before returning the error. Both leave checkout pending, grant nothing and have no settlement. Read Y2 with the submitted key. |
| **Y2 · `GET D/attempts/{attempt_id}`** | Exact IDs → 200 immutable Attempt for any recorded outcome, including after abandonment, another attempt or expiry. | 404 checkout_not_found first. No matching attempt on this owned checkout, including wrong association → `404 attempt_not_found`. Absence alone cannot rule out an in-flight write. |
| M3 · `GET /api/memberships/history` | Session only → 200 `{memberships,checkouts,attempts}` in one own snapshot. All periods by descending start then ID, all choices by descending checkout ID, all attempts by descending recorded time then descending key. Each list may be empty. Link by IDs. | Common errors including 422 for client filters. Show legacy rows without invented payments. |

For example, the owner of checkout 42 submits this Y1 body for a 30-day choice after a previous decline, using a fresh key.

```json
{"attempt_id":"a98d5368-806e-48fd-81d0-ad160785f732","scenario":"success"}
```

With a current period ending on 15 January, the 201 receipt and subsequent Y2 body are identical, even after the renewal has expired.

```json
{
  "attempt_id":"a98d5368-806e-48fd-81d0-ad160785f732",
  "checkout_id":42,
  "simulated":true,
  "scenario":"success",
  "outcome":"settled",
  "amount_minor":3000,
  "currency":"EUR",
  "recorded_at":"2026-12-22T12:00:00Z",
  "settlement":{
    "settlement_id":17,
    "id_clenstva":21,
    "valid_from":"2027-01-15T12:00:00Z",
    "valid_until":"2027-02-14T12:00:00Z"
  }
}
```

## 4. Settlement, races and recovery

**BR-Y02 · Ordered attempt checks.** Serialize all related writes in the existing SQLite database. Recheck session, active role and CSRF inside the transaction, including receipt replay. After any wait or retry and immediately before mutation and commit, use fresh server UTC and re-evaluate time-dependent checks. Perform the following in order.

1. Resolve exact checkout and trusted owner or return 404. Look up `(owner, Y1, attempt_id)` independently of M4 keys. Ignore JSON property order. A recorded key with the same numeric checkout ID and scenario returns the original HTTP status and body, including 402/504, before live-state checks. Changed scenario or different owned target → `409 attempt_conflict`. Other clients can use the same UUID independently.
2. New key on an abandoned choice → `409 checkout_abandoned`, on a settled choice → `409 checkout_settled`.
3. Plan missing or withdrawn → `404 plan_not_found`. Mismatch of version, name, cents, currency or days against the server snapshot → `409 plan_changed`. Do not reprice. A confirmed fresh selection requires explicit abandonment first.
4. Any future stored-active grant → `409 renewal_scheduled`. Refuse all scenarios until the slot opens. The choice remains pending. Determine the proposed interval under BR-Y04. Fail closed on corrupt data or impossible bounds with sanitized 500.
5. Only now execute the chosen simulation. No validation, authorization or business refusal above creates an attempt or reserves a key.

**BR-Y03 · Single commit and audit.** Memberships passes Payments the trusted client, checkout, immutable plan snapshot, key, scenario and transaction time. Payments returns exactly one simulated outcome to Memberships within that transaction. Retain the immutable Attempt, original response and actor ID for the database lifetime. A declined or timed-out result records `declined` or `timed_out` with `settlement:null`. It can never later succeed. A success must commit all of the following together.

- One successful attempt and one distinct simulated settlement, linked one-to-one to that attempt, checkout and new period. Use the saved EUR cents. Only one settlement and grant per checkout.
- One membership with a new stable ID, kind from the saved plan name and stored state `active`. Store the interval from §5. Change only this checkout from pending to settled at `recorded_at`. Preserve the original M4 receipt.
- Durable evidence of who did what and when for each transition. Keep owner/actor, operation, linked IDs, plan/version and terms, scenario, result, UTC time, checkout transition and granted boundaries. Immutable linked records suffice. Time-derived changes are reconstructible without background writes. Replays produce no extra audit entries. No public audit endpoint.

Publish nothing before commit. An attempt write, settlement, period, checkout, audit or commit failure rolls the entire action back, including a failed-result receipt. After a lost commit response reconcile. A replay never reruns eligibility or changes the live state. No payment operation changes account version, reservation, training or occupancy.

| Simultaneous actions | Required serial outcomes |
| --- | --- |
| Same key | Matching requests get the same response and one attempt. Conflicting valid inputs get one recorded result and one key conflict if both targets are owned and otherwise eligible. |
| Different keys, same pending checkout | Two successes yield one 201 and one checkout_settled. Negative results committed first remain visible and allow a later success. Two negatives may both persist. No new key records an attempt after success. |
| Attempt vs M6 or M4 | If abandonment wins, fresh attempts fail as abandoned. If success wins, M6 fails as settled. A negative first still allows abandonment. A valid new selection can commit only after the pending slot is freed. Old replays never touch a later checkout. |
| Logout, disable or session expiry vs write | Lost authorization first → 401, including replays. Write first → retain its effects. Logout affects that session, disable revokes all. A paid period alone does not block disable or pause time. Existing future confirmed reservations still block disable. Fresh sign-in after re-enable shows history. |

**BR-Y05 · Recovery.** Generate a fresh UUIDv4 per deliberate simulation, independent of the M4 key. Before sending, retain account, exact target, key and scenario in tab storage across reloads. If the intent cannot be retained, block submission and explain. Disable duplicate clicks. Never automatically repeat a mutation. On transport abort, unreadable body, ambiguous 5xx or missing response, show **Výsledok neznámy**. Read Y2 first, then live M3/M5/current. Even a 504 requires verification. A stored `timed_out` is a terminal simulation result. A browser timeout may conceal success.

- Match both target and scenario. Show the recorded result, even if a different attempt later succeeded. Clear resolved intent. After a recorded decline or simulated timeout, use a fresh key only for a new explicit attempt. A definitive precondition refusal creates no attempt. Refresh and resolve the cause before confirming again.
- If the status service is unavailable, keep writes blocked and retry reads. On attempt_not_found with a still pending, eligible choice, allow only explicit resubmission of the identical key and payload. Late delivery and resend converge. If the offer is now invalid or the future slot occupied, do not resend. Show the refusal reason and allow deliberate abandonment or a later refresh. If the choice closed, show the live terminal state and its history, without resending. If the key conflicts, stop and review history. Never convert a refusal into a simulated decline.
- Reconcile M4 and M6 separately by INC-05 BR-M06. Use the original request ID or exact DELETE target. On a new login or lost tab use server history and exact detail before starting another action. Never transfer an intent to another account.

## 5. Periods, booking and persistence

**BR-Y04 · One effective period (I-02).** For settlement at the final transaction instant `t`, an effective grant has stored state `active` and `valid_from ≤ t < valid_until`. With none, start at `t`. With one, start exactly at its exclusive end. End at start plus `duration_days × 24 hours` in UTC. Never backdate a gap, extend an old row or overlap stored-active intervals. Adjacent intervals are valid. At a handover the successor is effective and a new future slot opens. Enforce at most one future stored-active grant and non-overlap across all checkout identities, including legacy grants. An unpaid stored pending or expired fixture is never a grant.

For each row, before start show `pending`, at or after end show `expired`, otherwise use stored state. For **GET /memberships/current** return 200 `{"membership":null}` only for no rows. Otherwise return `{"membership":MembershipView}` using the first applicable rule below. Return 401 for a missing or invalid session and 403 for staff. Use the same effective-state calculation in M3, the schedule badge and booking. Reads never mutate status.

1. The unique effective grant. Multiple effective grants are an integrity error, never a choice by row order.
2. The nearest future stored-active period, shown as pending. Otherwise an effectively pending legacy row, earliest start first.
3. The expired row with latest end. Break equal dates by highest membership ID.

A future prepaid period is identified in history by its settlement link. A legacy row has no such link. A future legacy row may also appear pending. The server distinguishes stored states, so the page must handle renewal_scheduled even when no settlement link was visible. Neither kind of pending row displaces current access. For example, a 30-day purchase at `2027-03-15T12:00:00Z` ends at `2027-04-14T12:00:00Z`, moving from 13:00 to 14:00 on the Bratislava clock.

**BR-Y06 · Booking integration.** Reuse [approved routes and order](../prototype.md#deterministic-processing-and-repeats). `GET /trainings` returns the authenticated schedule, with aggregate-only staff visibility. `GET /reservations` returns the client's own history including cancellations. Both return 200 `{items:[…]}`. Before booking refresh the selected training and reconfirm changed details under DEC-C14. Stop if unavailable or started.

- Client `POST /reservations` with CSRF and `{id_klienta,id_treningu}` checks access and validation, 403 client_mismatch, 404 training_not_found, 409 training_started, 409 duplicate_reservation, 403 membership_inactive, then 409 capacity_full. Commit one confirmed seat and return 201 with ID and state. Resolve the effective period **again** at the final fresh time after waits or retries. Do not retain a stale period across handover. Membership need not cover the training date.
- Purchase first allows a later otherwise eligible booking. Booking first without active access fails and stays failed. Never retry automatically. Reconcile own history and availability after uncertainty. A later POST after cancellation can create a new reservation ID.
- Client `DELETE /reservations/{id_rezervacie}` with CSRF and no body → 404 reservation_not_found for foreign or missing, 200 same cancellation on repeats even after start, 409 training_started for first cancellation at/after start, otherwise 200 cancelled with ID. Release one seat once, even after expiry. Retain history. No payment effect.

**BR-Y07 · Local compatibility.** Extend the [operator workflow](../../README.md#dáta-reštart-a-reset) with server stopped. `python -m app.migrate [--db <path>]` upgrades populated schema **0.6.0** and supported earlier versions 0.1.1–0.5.0 atomically. Preserve IDs, roles, credentials, eligible sessions, account versions, catalog and trainer links, trainings, reservations, memberships including all stored states and UTC boundaries, offers, pending/abandoned choices, original terms, timestamps and receipts. Add no synthetic attempts or settlements. Replace [one membership per user](../../app/schema.sql) with BR-Y04 and [the abandonment-only pending test](../../app/migrate.py) with uniqueness for genuinely pending choices. Replace single-row assumptions in [current](../../app/membership.py), [history and detail](../../app/checkouts.py) and [booking](../../app/booking.py).

Missing, foreign, unsupported, incomplete or inconsistent stores, invalid intervals, broken references or migration failure must produce a safe diagnostic without partial upgrade. Check integrity even on repeat. Fresh `python -m app.seed` installs the same plans and fictional memberships with empty choices and attempts. Restart, migration rerun and repeated initialization preserve committed data. Only explicit `python -m app.seed --reset-demo` on a recognized demo restores fixtures and clears sessions and purchase history. No automatic reset. These are future implementation checks on disposable copies.

## 6. Traceability and acceptance

M1–M6 and Y1–Y2 inherit R-07/C-39/I-05 and the Users and Permissions service. Apply BR-Y01 and SC-Y06/07/11 to their JSON calls and the §3 redirects to HTML. Service names and providing components are paired in §2. Storage supports all durable changes. SC-Y numbers below are proposed acceptance cases, with no execution claimed.

| Interaction | Requirement and responsible component | Data and rules | SC-Y success / adverse cases |
| --- | --- | --- | --- |
| M1 open, preview, confirm, exit, retry | R-03/CP-04/07 · Client Portal | Plan, Checkout, Attempt, Membership · BR-Y01/04/05 | 01, 02 / 06, 10, 11 |
| M2 list | R-03/R-59/CP-04 · Memberships | Plan · BR-M03 | 01, 03 / 06, 07, 11 |
| M4 save | R-03/R-59/CP-04 · Memberships | Plan, selection receipt · BR-M03–06 as amended | 01, 03 / 05, 09 |
| M5 reopen | R-03/CP-04 · Memberships | Checkout · BR-M03/04, BR-Y05 | 01, 05 / 06, 07, 11 |
| M6 abandon | R-03/CP-04 · Memberships | Checkout, audit · BR-M04–06, BR-Y02/03/05 | 05, 09 / 06, 07, 09 |
| Y1 initial or late purchase | R-03/CP-07, C-03 adaptation, local I-03 · Memberships and Payments | Checkout, Attempt, settlement, period, audit · BR-Y02–05 | 01, 04 / 02, 05–12 |
| Y1 manual renewal | R-03/CP-07, C-02 adaptation, I-02 · Memberships and Payments | Same records and prior period · BR-Y02–05 | 03, 04 / 03, 08, 09, 13 |
| Y2 status | R-03/CP-07, auditability · Payments with Memberships ownership check | Attempt, checkout, settlement · BR-Y02/03/05 | 01, 02, 09 / 06, 07, 10, 11 |
| M3 history | R-03/R-40, auditability · Memberships with Payments | Attempt, checkout, settlement, periods · BR-Y02–05 | 01–04 / 06, 07, 11 |
| Current, schedule and booking reads, create, cancel | R-02/CP-05, C-01/C-60, I-01/02/04/06 · Client Portal, Memberships, Schedule and Capacity, Reservations | Membership, Training, Reservation · BR-Y04/06, BR-P01–09 | 01, 03, 13 / 02, 04, 13, 14 |
| Signup, login, session, logout, disable/re-enable | R-01/07, CP-01 · Users and Permissions | Account, session · DEC-C01/08/09, BR-Y01/03 | 01, 12 / 06, 12 |
| Upgrade, seed, restart, reset | R-03/CP-04/07, R-07 continuity · Storage, Memberships, Payments | Existing records and new ledger · BR-Y07 | 15 / 15 |

| Case | Action and observable result |
| --- | --- |
| SC-Y01 | Register, sign in, open Členstvo from all three links at desktop and phone width. See empty histories and null current. Preview and dismiss without writes. Save 30 days, reopen, confirm success. Verify 201, one linked €30 settlement and period starting now, visible simulation labels, no booking. Refresh and book separately. |
| SC-Y02 | With no membership submit decline then timeout with distinct keys. Verify 402 then 504, two immutable negative Y2 results and M3 entries, zero settlements or grants, 403 membership_inactive. Explicit new success grants once. Replaying both negatives returns their original errors. Repeat negatives on an active account and verify access unchanged. |
| SC-Y03 | Anna renews for 90 days at €75. Current stays Anna's earlier ID. The scheduled ID is pending in history. Save again, receive renewal_scheduled on attempt with no new receipt. Check one tick before, exactly at and after handover. Current switches once and the pending choice can now settle for the next boundary. |
| SC-Y04 | Cyril buys after expiry without backdating. Dana can buy without altering the pending fixture. A future stored-active fixture alone blocks additional settlement and early booking. Check null, pending, expired, exact start/end and the DST example against current, M3 and schedule. |
| SC-Y05 | Save, then change or withdraw the plan. Fresh attempt gets plan_changed or plan_not_found without rewriting terms. Abandon and reselect. Stale M4 version fails. Repeat original M4 after settlement and withdrawal → original pending 201, M5 still settled. Replay the successful Y1 after withdrawal and period expiry and compare the unchanged Y2 receipt. |
| SC-Y06 | Directly call each client-only membership route as anonymous, expired, revoked and every staff role. Check redirects and 401/403 before bad input, including replay. Another client sees no records. Foreign and unknown checkout IDs give identical 404s. Wrong attempt association gives attempt_not_found. |
| SC-Y07 | Bad CSRF beats bad JSON/ID. With valid access reject invalid UUID, scenario, unsafe ID, duplicate fields, supplied price, owner, dates or status, invalid encoding/media, GET or DELETE bodies and owner filters. Expect 422, no data echo or writes. |
| SC-Y08 | Race independent connections with identical keys for each outcome. One attempt, identical responses. Change scenario or reuse on another owned checkout → attempt_conflict. Another client may reuse the key. Race two success keys → one settlement, one grant, one checkout_settled. Exercise both orders with a decline. Race the previous success replay against a successor purchase. The old key returns only its receipt and the successor can add at most one future period. |
| SC-Y09 | Dismiss abandonment, then race confirmed M6 with success in both orders. Verify one terminal transition, opposing 409 and no partial grant. Decline then abandon retains Y2. Repeat M6 and race fresh M4 with closure. Confirm M4 create_request_conflict on changed input and checkout_pending for a competing fresh save before closure. Confirm only one pending slot and old IDs never affect replacement. |
| SC-Y10 | Lose a committed response, abort during body read and interrupt before delivery. Reload. Verify Y2 before retry, no automatic POST, failed read keeps controls blocked. Race explicit same-key retry after a transient 404 with late delivery. Verify one outcome. A bare timeout cannot unlock a new key. |
| SC-Y11 | Fail each read, exhaust write locks and inject failures between attempt, settlement, grant, transition, audit and commit, including failed-attempt persistence. Verify safe 503/500, no false receipt or partial state. Healthy reads show only complete commits with who, what and when. |
| SC-Y12 | Race success and replay against logout and eligible disable in both orders. Verify 401 after revocation, preservation if purchase won, no exposure on account switch, old cookies fail after re-enable and fresh login sees history. Future confirmed booking still yields future_reservation. |
| SC-Y13 | Race booking against first purchase both ways. Cross expiry with and without a successor during lock wait and retry. Confirm at handover only with effective access. Queue renewal across expiry and verify fresh settlement start. Booking beyond membership end is allowed while currently active. |
| SC-Y14 | Repeat a confirmed future booking when expired and full → duplicate_reservation. At start → training_started. Race eligible clients for one seat → one 201 and one capacity_full. Check foreign cancellation, own cancellation after expiry, repeats and rebooking. Recheck DEC-C14 and staff privacy. Preserve SC-P03–14/17/20 and SC-S05/09. |
| SC-Y15 | Upgrade populated 0.6.0 and each earlier supported schema on copies. Compare identities, boundaries, terms, references, sessions and replay. Settle, restart and rerun migration/init. Check Y2, M3 and identical receipts. Reject broken tables, bad references and interrupted upgrade without changes. Compare fresh seed and explicit reset. |

## 7. OpenAPI 3.1 proposal

This fragment covers Y1/Y2 and the amended M3/M5/M6. M2 and M4 retain [INC-05 §7](increment-05-membership-selection-http-v0.1.0.md#7-openapi-31-for-new-json-operations), including the pending-only M4 response. Apply §§3–5 for input syntax, ordered checks, cross-record constraints, retries and timing. This review artifact does not replace generated API documentation.

```yaml
openapi: 3.1.0
info:
  title: INC-06-SIMULATED-PURCHASE-RENEWAL-HTTP
  version: 0.1.0
  x-status: approved
security:
  - Session: []
components:
  securitySchemes:
    Session: {type: apiKey, in: cookie, name: poc_session}
    CSRF: {type: apiKey, in: header, name: X-CSRF-Token}
  parameters:
    CheckoutId:
      in: path
      name: checkout_id
      required: true
      schema: {$ref: '#/components/schemas/Positive'}
  schemas:
    Positive: {type: integer, minimum: 1, maximum: 9007199254740991}
    Instant: {type: string, format: date-time, pattern: 'Z$'}
    RequestId:
      type: string
      format: uuid
      pattern: '^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
    Plan:
      type: object
      additionalProperties: false
      required: [plan_id, plan_version, name, amount_minor, currency, duration_days]
      properties:
        plan_id: {$ref: '#/components/schemas/Positive'}
        plan_version: {$ref: '#/components/schemas/Positive'}
        name: {type: string, minLength: 1, maxLength: 80}
        amount_minor: {$ref: '#/components/schemas/Positive'}
        currency: {type: string, const: EUR}
        duration_days: {$ref: '#/components/schemas/Positive'}
    Checkout:
      type: object
      additionalProperties: false
      required: [checkout_id, request_id, plan, status, created_at, abandoned_at]
      properties:
        checkout_id: {$ref: '#/components/schemas/Positive'}
        request_id: {$ref: '#/components/schemas/RequestId'}
        plan: {$ref: '#/components/schemas/Plan'}
        status: {type: string, enum: [pending, abandoned, settled]}
        created_at: {$ref: '#/components/schemas/Instant'}
        abandoned_at:
          oneOf:
            - {type: 'null'}
            - {$ref: '#/components/schemas/Instant'}
      oneOf:
        - properties: {status: {enum: [pending, settled]}, abandoned_at: {type: 'null'}}
        - properties: {status: {const: abandoned}, abandoned_at: {$ref: '#/components/schemas/Instant'}}
    Saved:
      allOf:
        - {$ref: '#/components/schemas/Checkout'}
        - properties: {status: {const: pending}}
    Abandoned:
      allOf:
        - {$ref: '#/components/schemas/Checkout'}
        - properties: {status: {const: abandoned}}
    MembershipView:
      type: object
      additionalProperties: false
      required: [id_clenstva, typ, stav, valid_from, valid_until]
      properties:
        id_clenstva: {type: integer, minimum: 1}
        typ: {type: string}
        stav: {type: string, enum: [active, pending, expired]}
        valid_from: {$ref: '#/components/schemas/Instant'}
        valid_until: {$ref: '#/components/schemas/Instant'}
    Simulation:
      type: object
      additionalProperties: false
      required: [attempt_id, scenario]
      properties:
        attempt_id: {$ref: '#/components/schemas/RequestId'}
        scenario: {type: string, enum: [success, decline, timeout]}
    Settlement:
      type: object
      additionalProperties: false
      required: [settlement_id, id_clenstva, valid_from, valid_until]
      properties:
        settlement_id: {$ref: '#/components/schemas/Positive'}
        id_clenstva: {$ref: '#/components/schemas/Positive'}
        valid_from: {$ref: '#/components/schemas/Instant'}
        valid_until: {$ref: '#/components/schemas/Instant'}
    Attempt:
      type: object
      additionalProperties: false
      required: [attempt_id, checkout_id, simulated, scenario, outcome, amount_minor, currency, recorded_at, settlement]
      properties:
        attempt_id: {$ref: '#/components/schemas/RequestId'}
        checkout_id: {$ref: '#/components/schemas/Positive'}
        simulated: {type: boolean, const: true}
        scenario: {type: string, enum: [success, decline, timeout]}
        outcome: {type: string, enum: [settled, declined, timed_out]}
        amount_minor: {$ref: '#/components/schemas/Positive'}
        currency: {type: string, const: EUR}
        recorded_at: {$ref: '#/components/schemas/Instant'}
        settlement:
          oneOf:
            - {$ref: '#/components/schemas/Settlement'}
            - {type: 'null'}
      oneOf:
        - properties: {scenario: {const: success}, outcome: {const: settled}, settlement: {type: object}}
        - properties: {scenario: {const: decline}, outcome: {const: declined}, settlement: {type: 'null'}}
        - properties: {scenario: {const: timeout}, outcome: {const: timed_out}, settlement: {type: 'null'}}
    SuccessfulAttempt:
      allOf:
        - {$ref: '#/components/schemas/Attempt'}
        - properties: {outcome: {const: settled}}
    History:
      type: object
      additionalProperties: false
      required: [memberships, checkouts, attempts]
      properties:
        memberships: {type: array, items: {$ref: '#/components/schemas/MembershipView'}}
        attempts: {type: array, items: {$ref: '#/components/schemas/Attempt'}}
        checkouts:
          type: array
          items: {$ref: '#/components/schemas/Checkout'}
          contains: {$ref: '#/components/schemas/Saved'}
          minContains: 0
          maxContains: 1
    Error:
      type: object
      additionalProperties: false
      required: [error]
      properties:
        error:
          type: object
          additionalProperties: false
          required: [code, message]
          properties:
            code:
              type: string
              enum: [unauthorized, forbidden, csrf_invalid, validation, checkout_not_found,
                     plan_not_found, plan_changed, attempt_not_found, attempt_conflict,
                     checkout_abandoned, checkout_settled, renewal_scheduled, payment_declined, gateway_timeout,
                     storage_unavailable, internal_error]
            message: {type: string, minLength: 1}
  responses:
    Unauthenticated:
      description: unauthorized
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Denied:
      description: forbidden
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    WriteDenied:
      description: forbidden or csrf_invalid
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    BadInput:
      description: validation
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    MissingCheckout:
      description: checkout_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    MissingTarget:
      description: checkout_not_found or plan_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    MissingAttempt:
      description: checkout_not_found or attempt_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Conflict:
      description: attempt_conflict, checkout_abandoned, checkout_settled, plan_changed or renewal_scheduled
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Settled:
      description: checkout_settled
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Declined:
      description: payment_declined (recorded simulation)
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Timeout:
      description: gateway_timeout (recorded simulation)
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Failure:
      description: internal_error
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Unavailable:
      description: storage_unavailable
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
paths:
  /api/memberships/history:
    get:
      operationId: M3
      summary: Read own history
      responses:
        '200':
          description: Read own history
          content:
            application/json: {schema: {$ref: '#/components/schemas/History'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/Denied'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
  /api/memberships/checkouts/{checkout_id}:
    parameters:
      - {$ref: '#/components/parameters/CheckoutId'}
    get:
      operationId: M5
      summary: Read own saved selection
      responses:
        '200':
          description: Read own saved selection
          content:
            application/json: {schema: {$ref: '#/components/schemas/Checkout'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/Denied'}
        '404': {$ref: '#/components/responses/MissingCheckout'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
    delete:
      operationId: M6
      summary: Abandon own selection or return prior abandonment
      security:
        - Session: []
          CSRF: []
      responses:
        '200':
          description: Abandon own selection or return prior abandonment
          content:
            application/json: {schema: {$ref: '#/components/schemas/Abandoned'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/WriteDenied'}
        '404': {$ref: '#/components/responses/MissingCheckout'}
        '409': {$ref: '#/components/responses/Settled'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
  /api/memberships/checkouts/{checkout_id}/attempts:
    parameters:
      - {$ref: '#/components/parameters/CheckoutId'}
    post:
      operationId: Y1
      summary: Simulate purchase or renewal of the client's saved choice
      security:
        - Session: []
          CSRF: []
      requestBody:
        required: true
        content:
          application/json: {schema: {$ref: '#/components/schemas/Simulation'}}
      responses:
        '201':
          description: Simulated settlement and one period committed
          content:
            application/json: {schema: {$ref: '#/components/schemas/SuccessfulAttempt'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '402': {$ref: '#/components/responses/Declined'}
        '403': {$ref: '#/components/responses/WriteDenied'}
        '404': {$ref: '#/components/responses/MissingTarget'}
        '409': {$ref: '#/components/responses/Conflict'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
        '504': {$ref: '#/components/responses/Timeout'}
  /api/memberships/checkouts/{checkout_id}/attempts/{attempt_id}:
    parameters:
      - {$ref: '#/components/parameters/CheckoutId'}
      - in: path
        name: attempt_id
        required: true
        schema: {$ref: '#/components/schemas/RequestId'}
    get:
      operationId: Y2
      summary: Read the recorded outcome for one own attempt
      responses:
        '200':
          description: Immutable result of a simulated attempt
          content:
            application/json: {schema: {$ref: '#/components/schemas/Attempt'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/Denied'}
        '404': {$ref: '#/components/responses/MissingAttempt'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
```
