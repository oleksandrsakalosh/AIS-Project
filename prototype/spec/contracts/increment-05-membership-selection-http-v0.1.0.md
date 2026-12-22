# INC-05 · Membership selection and history

**INC-05-MEMBERSHIP-SELECTION-HTTP v0.1.0 · Approved for local implementation · 2026-12-22**

A client can compare fictional plans, save one choice, come back to it, abandon it and inspect their own history. **Saving a choice never buys a membership or unlocks booking.** A new client can leave with a saved checkout and still see “Nemáte evidované členstvo” on the schedule. An active client keeps exactly the period they had.

[Current manifest](../manifest.yaml) · [Prepared INC-05 scope](../drafts/course-project-preparation.md#implementation-increments) · [DEC-C05 and DEC-C06](../drafts/course-project-preparation.md#decisions-for-the-user) · [Approved baseline](../prototype.md#6-approved-api-contract) · [Approval evidence](../approval-v0.1.1.md)

The INC-05 row and linked decisions in course preparation define the scope. The user confirmed the recommended branch in §§2–5 and §7. Section 6 preserves the options presented at review.

## Approval record

On 2026-12-22 the user confirmed DEC-C05, DEC-C06 and DEC-C16, specified “Allow only one unfinished selection at a time” for DEC-C15 and directed “Note decisions and move to IMPLEMENT_CHANGE.” This authorizes this reviewed v0.1.0 for the local app.

- **DEC-C05** — Clients including active members can save an independent checkout. Entitlements and booking rules stay unchanged.
- **DEC-C06** — Defer all payment and activation work. Save the choice and its history only.
- **DEC-C15** — One pending choice per client until explicitly abandoned. Keep abandoned history.
- **DEC-C16** — Seed 30 days for €30 and 90 days for €75 and retain the saved terms.

No INC-06 payment or renewal policy is approved here. The labels below refer to the original review.

## 1. Scope, evidence and ownership

**Partial R-03, Gap A CP-04** depends on CP-01 (client registration and access) and supports CP-05 (booking). The product owner’s R-03 is draft, priority must. R-40 covers membership management and R-59 covers online choice. AC-03-1 is named without detailed steps. The SC-M examples here describe only the local slice. US-03, the gateway part of R-03, and external confirmation under I-03 remain unfulfilled. R-07/C-39/I-05 govern access. R-02/C-60/I-01/I-04/I-06 govern the existing booking integration.

| Evidence | Implication for this proposal |
| --- | --- |
| [Project PDF pp. 2, 11–19](../../../docs/Informačný_systém_pre_správu_športového_centra.pdf), [GAP pp. 5–6](../../../docs/GAP_Analysis_IS_sportoveho_centra.pdf), [Migration 07](../../../diagrams/PNG/07_Implementation_and_Migration_Viewpoint.png), [Requirements 16](../../../diagrams/PNG/16_Requirements_Realization_Viewpoint.png) | The broad iteration list includes payment. ADR-002 stages it and CP-04 excludes online payment. CP-07 follows later. Use CP-04 for membership despite the transition deliverable’s broader R-07 label. View 16’s R3 relates to R-40 and C2 to C-39. C-02 is a separate PDF interface example. |
| [Cooperation 01](../../../diagrams/PNG/01_Application_Cooperation_Viewpoint.png), [Structure 02](../../../diagrams/PNG/02_Application_Structure_Viewpoint.png), [Layered 11](../../../diagrams/PNG/11_Layered_Viewpoint.png) | **Client Portal** (Klientsky portál) presents Správa členstva via the client REST interface. **Memberships** (Modul členstiev) provides Správa členstiev and owns plans, checkouts, history and validity. **Reservations** (Modul rezervácií) provides Správa rezervácií and asks Memberships about eligibility. Payments and its external gateway under ADR-003 remain separate. |
| [Usage 03](../../../diagrams/PNG/03_Application_Usage_Viewpoint.png), [Service Realization 17](../../../diagrams/PNG/17_Service_Realization_Viewpoint.png), [Business 06](../../../diagrams/PNG/06_Business_Viewpoint.png) | The broader membership/reservation service groups those responsibilities. Keep the local owners above. **Users and Permissions** provides authentication and access. Views 06 and 17 involve Reception in broader member services. Approved DEC-C01 limits local Reception to schedule and aggregate reads. No staff proxy access. |
| [Information 08](../../../diagrams/PNG/08_Information_Structure_Viewpoint.png), [Technology 20](../../../diagrams/PNG/20_Technology_Usage_Viewpoint.png) | Client, Membership, Reservation and Payment are distinct. **Storage** provides durable reads and atomic writes in the local SQLite database. Plan, Checkout, receipt, HTTP paths and BR-M/SC-M IDs are local designs. No new service deployment, event or external call. |

The supplied exports are evidence. The archive now includes `diagrams/diagrams.zip!AIS.qea` with corresponding view names. A verified model baseline and human confirmation of export equivalence are still unavailable.

## 2. Impact on existing agreements

| Surface | Proposed effect and compatibility |
| --- | --- |
| [POC-BOOKING v0.1.1 §§1–3](../prototype.md#1-purpose-original-facts-and-prototype-boundary), DEC-P02 | **Scope extension requiring approval.** The previously read-only membership service gains plan reads and own checkout writes. Entitlements stay seeded and read-only. Add **Členstvo** to client navigation on `/schedule`, `/profile` and `/my-reservations`. Keep the schedule’s membership label tied to the existing current read. No staff navigation changes. |
| [POC-BOOKING-API v0.1.1 §6](../prototype.md#6-approved-api-contract), DEC-P03–07, BR-P01–09 | **No amendment to approved HTTP operations, payloads, errors, timing or eligibility.** Preserve `GET /memberships/current`, `GET /trainings`, reservation list, create and cancel. No new state on MembershipView, no checkout fields on existing reads, no change to booking retries. INC-05 adds the routes in §3 only. |
| [INC-01 v0.1.0, DEC-C08](../inc-01-client-account.md) | Signup still creates only an account. Even after selection the new user has no membership row. This approved decision resolves the PDF p. 18 waiting-at-registration discrepancy. Keep manual login, profile and display-name editing intact. |
| [INC-02 v0.1.0, DEC-C01/09](increment-02-account-administration-http-v0.1.0.md) | Reuse `GET /session`, `POST /login`, `POST /logout`, active roles and revocation. A pending checkout alone never blocks disabling, changes account version or appears on `/admin/accounts`. The future confirmed reservation guard stays in force. Re-enabling requires a new login and preserves history. |
| [INC-03 v0.1.0](increment-03-catalog-administration-http-v0.1.0.md), [INC-04 v0.1.0](increment-04-trainer-scheduling-http-v0.1.0.md) | Plans are outside the trainer, activity and room catalog. No change to administrative links, assignments, trainer editor or capacity. Keep DEC-C14 schedule refresh and booking against the committed training ID. The later INC-04 approval supersedes the older preparation status for DEC-C03/04. |
| Project PDF p. 18 C-02 and C-03 | **Proposed departure from an example, with no deployed C-02 to replace.** C-02 takes `id_klienta, typ_členstva` at `POST /memberships`, returns a membership ID and `pending_payment`, and refuses active members. Here the session supplies the owner, the server resolves a plan and a separate checkout receives an ID. See DEC-C05. No `POST /memberships` alias, `POST /payments`, simulated outcome, cash handling, activation, scheduled renewal, refund or notification in INC-05. |

## 3. Client interactions and HTTP operations

### Access and failures shared by the new operations

**BR-M01 · Trusted owner.** Use same-origin browser requests, the existing `poc_session` cookie and server-side checks. An active account with role `client` can act only for itself, with or without a valid membership. Authorize reads in the snapshot returned. A read authorized before revocation may finish. Send `Cache-Control: no-store` on new HTML and JSON responses. Never log secrets, raw request bodies or private history.

**BR-M02 · Failure order.** On each new JSON operation, including replays, apply the first matching outcome below. Preserve existing routes’ own validation formats.

1. Missing, invalid, expired or revoked session, including disabled accounts → `401 unauthorized`.
2. Valid `admin`, `trainer` (linked or unlinked) or `reception` → `403 forbidden`.
3. POST and DELETE require the current `X-CSRF-Token` from `GET /session` → `403 csrf_invalid` if absent or wrong.
4. Invalid input → `422 validation`. Reject unexpected query parameters, bodies on GET/DELETE, malformed UTF-8 or JSON, wrong POST media type, missing, duplicate or extra fields, invalid IDs and incorrect types. This includes attempts to set owner, role, amount, dates, currency, duration, status or payment result. Check access before parsing even a malformed path ID or body.
5. Apply the operation checks below in order. Never distinguish another owner’s checkout from an absent ID. No all-clients lookup.

Use `{"error":{"code":"…","message":"…"}}` with safe text and no rejected values. Identifiable storage failure or exhausted lock retries give `503 storage_unavailable`, other unexpected failures `500 internal_error`. Roll back uncommitted changes together. Never return synthetic data or success on failed persistence. A lost response after commit requires reconciliation (§4).

### Browser flow

| Interaction | Client input and success | Failure or exit |
| --- | --- | --- |
| M1 · Open or refresh `GET /memberships` | Select **Členstvo**. Return `200` Slovak HTML with **Moje členstvo**, **Uložený výber**, **Ponuka členstiev** and **História**. Load M2, M3 and the existing current read. Use distinct empty messages for no membership, no selection and no available plans. Show times in Europe/Bratislava and EUR prices with two decimals at desktop and phone widths. No domain write. | Visitor or revoked session → `303 /login`. Staff → `303 /staff`. Page failure → safe HTML 503/500. On a failed data read show **Skúsiť znova**, keep private data out of errors and block changes until a successful refresh. |
| Compare and save | Pick a displayed plan. Preview its name, price and duration locally. **Uložiť výber** submits M4 once. Explain “Uloženie výberu neaktivuje členstvo.” Refresh history and show the saved terms. | Leaving before submit discards only the preview. Disable repeat clicks in flight. If a pending choice exists offer reopening or abandoning it before a different save. Show field errors or a Slovak conflict message and refresh on conflict. |
| Resume and abandon | **Otvoriť výber** calls M5 for the selected ID. Show saved terms and state. **Zrušiť výber** requires explicit confirmation, then M6. Refresh M3. The old selection remains visible as abandoned and the client can choose again. | Dismissing confirmation, navigating away or signing out leaves the saved choice intact. An already abandoned choice is read-only. On 404 clear the stale detail and refresh history. Never redirect a stale action to the latest ID. |

On API 401 clear private state and offer login. On role denial clear it and return to the permitted landing page. On CSRF failure refresh session context and require fresh confirmation. Clear prior account data and pending actions on logout or account switch. Never offer payment controls or label the choice as paid, reserved or activated.

### JSON models and routes

Only POST accepts a body, a UTF-8 `application/json` object with exactly the required keys. New IDs, versions, cents and days are integers in `1..9007199254740991`. No booleans, strings, fractions or exponent notation in integer fields. Path IDs use ASCII decimal digits in range. Times are UTC RFC 3339 with `Z`. The schema in §7 gives the field names and types.

| Operation | Input | Success and durable effect | Specific refusals after BR-M02 |
| --- | --- | --- | --- |
| M2 · `GET /api/memberships/plans` | Client session | `200 {items:[Plan,…]}` with selectable seeded plans sorted by ascending plan ID. Empty list is valid. Read only. | Common failures. An unavailable store never masquerades as an empty list. |
| M3 · `GET /api/memberships/history` | Client session | `200 {memberships:[MembershipView,…],checkouts:[Checkout,…]}` from one own snapshot. Include all existing entitlements by descending start then ID and all saved choices by descending checkout ID, including pending and abandoned. Each list may be empty. No writes. | Common failures. Reject owner filters. No payment history is inferred from seeds. |
| M4 · `POST /api/memberships/checkouts` | Client session, CSRF, `{plan_id,plan_version,request_id}` | `201 Checkout`. Allocate one stable ID. Save owner, server plan snapshot, request identity, `pending`, creation instant and null abandonment time atomically. Exact authorized replay returns the original `201` receipt. | First check the owner’s receipt. A changed input under its key gives `409 create_request_conflict`. For a new key check `404 plan_not_found` (unknown or withdrawn), `409 plan_changed` (version mismatch), then `409 checkout_pending` (any pending choice, even same plan). |
| M5 · `GET /api/memberships/checkouts/{checkout_id}` | Client session and ID | `200 Checkout` in its current state, including original terms after a plan change. Reopening does not change timestamps or revive an abandoned selection. | Missing or foreign → `404 checkout_not_found`. |
| M6 · `DELETE /api/memberships/checkouts/{checkout_id}` | Client session, CSRF and ID, no body | `200 Checkout`. Change only that owned pending checkout to `abandoned`, recording the server instant. A repeat returns the same abandoned row and timestamp without writing. Retain the record. | Missing or foreign → `404 checkout_not_found`. There is no settled state in this version. |

### Example for a newly registered client

After sign-in the client selects **30 dní**. With the current session and CSRF header, M4 receives this body.

```json
{"plan_id":1,"plan_version":1,"request_id":"cfcd1fc1-84ac-43a7-b9f0-81d509087aa8"}
```

The server returns 201 with the saved choice. Only the server supplies the ID, terms and time.

```json
{
  "checkout_id": 42,
  "request_id": "cfcd1fc1-84ac-43a7-b9f0-81d509087aa8",
  "plan": {
    "plan_id": 1, "plan_version": 1, "name": "30 dní",
    "amount_minor": 3000, "currency": "EUR", "duration_days": 30
  },
  "status": "pending",
  "created_at": "2026-12-22T11:00:00.000000Z",
  "abandoned_at": null
}
```

M3 now shows an empty `memberships` array and one entry in `checkouts`. M5 for ID 42 returns the same choice until abandonment. M6 leaves the same ID and terms in history, changes `status` to `abandoned` and fills `abandoned_at`. The current membership remains null throughout.

## 4. Rules, simultaneous actions and recovery

**BR-M03 · Server terms.** Proposed fictional fixtures are plan 1 **30 dní** at 3000 EUR cents and plan 2 **90 dní** at 7500 EUR cents, both version 1. Display 30,00 € and 75,00 € respectively. Duration is a count of days. INC-05 computes no start or expiry for a checkout. Use a new version for any change of name, price, currency or duration. Never reuse a plan ID for another product. Match the displayed version and copy the server’s terms at save. No editable prices, plan administration or promise of a later charge. On changed terms reload the offer and require a new explicit choice.

**BR-M04 · Separate lifecycles.** For each client allow zero or one pending checkout, independent of plan and effective membership. The only transitions are absence → pending → abandoned. No automatic expiry, implicit replacement, reactivation or deletion. Changing plan means abandoning and then making a fresh selection. Retain the former choice even if the second save fails. Store actor (the owner), checkout ID, action, original terms and UTC time for each real transition. The retained row with its two timestamps suffices because only the owner may act. No membership, payment, reservation, account, schedule or notification write occurs.

**BR-M05 · Serial outcomes.** In one SQLite write transaction recheck the session, role, owner and applicable CSRF, read the receipt or exact target, enforce all conditions and commit together. Use fresh UTC after lock waits or retries and immediately before mutation. Return success only after commit. Competing actions must have the effect of some serial order.

- Scope a canonical lowercase UUIDv4 `request_id` to the client and M4. Retain the original successful response and comparison fields `(plan_id, plan_version)` for the database lifetime. Ignore key ordering. A refusal creates no receipt. Two identical concurrent posts give the same 201 and one record. Same key and different valid fields give one winner and one conflict. Other clients can independently use the same key.
- Different keys for available plans compete for the single pending place. One wins and the other sees `checkout_pending` unless an abandonment intervenes. Two abandonments make one transition. If M6 commits first, a fresh valid M4 can succeed. If M4 runs first while the old choice is pending, it fails and M6 can still complete. Old DELETEs cannot touch a successor. Old successful POST replays return the original receipt even after abandonment or plan withdrawal. Re-read M5 for live state.
- A disable or logout committed before the checkout write revokes the affected session and the queued request gets 401, including receipt replays. If the checkout commits first, its data survives revocation. A checkout alone creates no INC-02 `future_reservation` conflict.

**BR-M06 · Uncertain outcome.** Never automatically repeat a write. After missing, interrupted or ambiguous responses, disable mutations and refresh M3. Match a create by its request ID and an abandonment by exact checkout ID, then read M5 when present. Show committed state even if the response was lost. If reconciliation fails, keep writes blocked and offer another read. Absence on a single read does not prove that an in-flight create failed. For an unresolved intent offer an explicit retry of the identical payload and key or the same DELETE target. Never generate a fresh key for that retry. After a definitive refusal or completed abandonment a new deliberate choice gets a new key. Conflicts prompt a refresh and review, never a silent overwrite.

**BR-M07 · Existing entitlement and reservation behavior.** The current SQLite [membership constraint](../../app/schema.sql) permits at most one row per user. Keep it through INC-05. M3 therefore has zero or one membership plus any number of separate choices. Reuse the [effective state](../../app/membership.py) for both views. No membership → `200 {"membership":null}` on `GET /memberships/current`. Otherwise return `200 {"membership":MembershipView}`. Before `valid_from` use `pending`, at or after `valid_until` use `expired`, and inside the interval use the stored state. Only stored active within `[valid_from,valid_until)` qualifies. The read never writes status. A seeded pending row has no implied checkout. I-02 holds without creating a second period.

Keep the [approved booking order and repeats](../prototype.md#deterministic-processing-and-repeats). The active Client’s `POST /reservations` supplies CSRF and `{id_klienta,id_treningu}`. After existing access and validation, check client mismatch, missing training, started training, confirmed duplicate, effective membership, then capacity. A valid create commits one confirmed seat (201). Use fresh time after waits and at commit, independent of the training date. A saved checkout alone gives `403 membership_inactive` on an otherwise eligible request. `DELETE /reservations/{id_rezervacie}` with CSRF checks ownership, returns an existing cancellation unchanged or cancels an owned future seat once (200), including after expiry. Foreign or absent gives 404 and first cancellation at or after start gives 409. Refresh own reservations and availability after uncertainty, never auto-retry booking. No checkout operation may claim or release a seat.

**BR-M08 · Local data compatibility.** The local operator uses the existing explicit [migration, initialization and reset workflow](../../README.md) with the server stopped. Extend `python -m app.migrate [--db <path>]` from schema 0.5.0 and preserve earlier supported upgrades. Add the same fictional plans as a fresh seed and start with empty checkout history. Preserve account IDs, role/state, eligible sessions, all membership IDs, kinds, statuses and UTC boundaries, bookings, trainer links, catalog, training data and existing receipts. Never infer prices or payment from legacy memberships. Missing, foreign, unsupported or unusable databases fail safely with a diagnostic and no partial upgrade. Repeated upgrade, initialization and restart preserve existing choices, receipts and audit facts. Only explicit demo reset on a recognized database restores fixtures and clears choices. Physical storage layout and next schema number are implementation details.

## 5. Requirement and acceptance map

Each new M operation inherits R-07/C-39/I-05, Users and Permissions (session, Client account), BR-M01/02 and SC-M07/08/11. M2–M6 use the Memberships service in §1 through the Client Portal. Storage supports all durable effects. The scenarios below are proposed checks for later execution.

| Operation or interaction | Requirement and service owner | Data and rules | Acceptance scenarios |
| --- | --- | --- | --- |
| M1 · navigate, preview, discard, reconcile | R-03/CP-04, R-07 · Client Portal | Plan, own Membership and Checkout · BR-M01–04/06 | SC-M01/02/07/10/11 |
| M2 · list plans | R-03/CP-04, R-59 · Memberships | Plan · BR-M03 | SC-M01/03/07/08/11 |
| M3 · own history | R-03/CP-04, I-02 · Memberships | Membership, Checkout · BR-M04/06/07 | SC-M01/02/04/07/08/11/12 |
| M4 · save | R-03/CP-04, C-02 adaptation · Memberships | Plan, Checkout, receipt · BR-M03–06 | SC-M02/03/05–11 |
| M5 · reopen | R-03/CP-04 · Memberships | Checkout snapshot · BR-M03/04/06 | SC-M02/04/07/08/10/11 |
| M6 · abandon | R-03/CP-04 · Memberships | Checkout, transition time · BR-M04–06 | SC-M04/06–11 |
| Signup, login, session, logout, disable/re-enable | R-01, R-07/CP-01 · Users and Permissions | Account, session · DEC-C08/09, BR-M01/05 | SC-M01/07/09, existing SC-C01, SC-P01/16/20 and SC-A05 |
| Current read and schedule label | R-03, R-02/CP-05 · Memberships, Client Portal | MembershipView · BR-M07, BR-P04 | SC-M01/02/07/12, SC-P05/12 |
| Reserve, list and cancel | R-02/CP-05 · Reservations, Schedule and Capacity, Memberships | Reservation, Training, Membership · BR-M07, BR-P01–09 | SC-M12/13, SC-P03–10/13/14/17/20 |
| Upgrade, seed, restart and reset | R-03/CP-04, R-07 continuity · Storage and Memberships | Existing data, plans, checkouts, receipts · BR-M08 | SC-M14, SC-P15/19 |

| ID | Given, action and observable result |
| --- | --- |
| SC-M01 | Register and sign in manually. Open Členstvo from each client page on desktop and phone width. See the ordered plans and prices, two empty history lists and null current membership. Preview and leave without saving. No rows appear. With no selectable plans show an empty offer and retain access to history. |
| SC-M02 | Save plan 1 with a fresh key. Receive 201, one pending choice with 3000 cents and 30 days, and no new membership, payment or booking. Sign out, restart and sign back in. History and reopen show the same ID, terms and time. Repeat with active Anna, expired Cyril and pending Dana. Each keeps their original membership and can save independently. |
| SC-M03 | With a controlled fixture change the plan between display and save. Stale version gives 409, absent or withdrawn plan gives 404, and neither stores a choice or receipt. Reconfirm current terms and succeed. Later price changes leave earlier detail and history intact. |
| SC-M04 | Dismiss abandonment and verify no mutation. Confirm twice and get the same 200 abandoned ID and instant. Reopen read-only. Save another plan with a new key. Newest appears first. Repeat the old DELETE and verify the replacement remains pending. |
| SC-M05 | Race identical valid posts on independent connections and verify one receipt, one checkout and two identical 201s. Change plan under the same key and expect `create_request_conflict`. Replay after abandonment and verify M5 still says abandoned. Another client using the same key gets their own checkout. |
| SC-M06 | Race different keys for the same and different plans with no prior pending choice. Exactly one 201 and one `409 checkout_pending`. Race two DELETEs and see one transition. Race a fresh save and an abandonment in both commit orders and assert BR-M05 against stored history. |
| SC-M07 | Directly call each new route as visitor, expired or revoked user and each staff role. Verify M1 redirects and JSON 401/403 before invalid inputs. Client B cannot list A’s choices or memberships. A’s ID and an unknown ID give identical 404s on B’s M5/M6. A’s data survives. |
| SC-M08 | Invalid CSRF plus malformed body or path on either write gives `403 csrf_invalid` first. With valid access reject malformed JSON, extra price or owner fields, missing version, boolean IDs, bad UUID, bad path, DELETE body and unsupported filters with 422. No write or data echo. |
| SC-M09 | With no future confirmed seat, race account disable against save and abandon. Disable first → queued call 401. Write first → committed choice retained. Old sessions fail after re-enable. Fresh login sees the committed state. A future confirmed seat still blocks disabling with `409 future_reservation`. |
| SC-M10 | Lose the response after each write. Refresh history and exact detail to recover without duplicate changes. Fail reconciliation once and verify controls stay blocked until a read succeeds. If the original save never arrived, explicit same-key retry creates only one choice. |
| SC-M11 | Fail each read and verify a safe error with retry, never a fabricated empty state. Inject failure between checkout and receipt or during abandonment commit. Expect 503 for unavailable storage or sanitized 500 otherwise, no partial transition and no false success. A later healthy read shows the last commit. |
| SC-M12 | Freeze time before, at and after each validity boundary. Current, schedule and history agree. On an available future training deny absent, pending, future and expired cases with `membership_inactive` even with a pending checkout. Active Anna can book, abandon her selection and retain her seat. After expiry she can still cancel once and repeat safely. |
| SC-M13 | Race selection with booking and force expiry during a lock wait. Recheck time and deny the now-ineligible booking. A future duplicate still precedes inactive or full, and at start `training_started` wins. Two active clients racing for one place still produce one confirmation and one `capacity_full`. Only the owner sees and can cancel the booking. |
| SC-M14 | On disposable copies upgrade a populated 0.5.0 and a supported older schema, compare existing data and fresh seed, save and abandon, repeat initialization and migration, reconnect and replay. Verify BR-M08 preservation and no duplicate plans. Fail a migration and check the original remains usable. Explicit reset alone restores fixtures. |

## 6. Decisions presented for approval

DEC-C05 and DEC-C06 come from [preparation](../drafts/course-project-preparation.md#decisions-for-the-user). DEC-C15 and DEC-C16 are local additions. The [approval record](#approval-record) resolves all four rows for this increment.

| Open decision | Recommendation and effect for the client | Alternative and contract impact |
| --- | --- | --- |
| **DECISION REQUIRED · DEC-C05** — May an active client save a selection, and what does it represent? | **Allow a separate checkout for any active account with the Client role**, even with an active or pending membership. M4 records intent only. The client can prepare for a later renewal without changing eligibility or consuming a renewal slot. | Follow C-02’s active-member refusal. Add `409 membership_active` for fresh saves before the pending-choice check and disable saving until expiry. Adopting C-02 literally would also require a membership ID and `pending_payment`, an amended membership model, migration and a decision about current reads for new users. |
| **DECISION REQUIRED · DEC-C06** — Where does the checkout stop? | **End INC-05 at a durable unpaid selection.** Use server terms and retain who changed what and when. No payment attempt, activation, cash confirmation or gateway. The client sees no way to pay yet. | A reception cash workflow would expand DEC-C01 and require a staff confirmation, audit and entitlement contract. Bringing simulation forward would pull INC-06 attempt identities, outcome recovery and atomic settlement into this scope. Live gateway work would require separate authorization under ADR-003. |
| **DECISION REQUIRED · DEC-C15** — How many choices may remain pending and for how long? | **Keep one per client until explicitly abandoned**, retain abandoned choices in own history and require a fresh selection to switch. A second tab receives a conflict and cannot silently replace the first choice. | Allow multiple choices and require explicit checkout selection plus a later rule for competing purchases. Automatic replacement or expiry instead needs a new terminal state, timing or replacement rules and stale-tab feedback. Hiding abandoned rows would also change M3 and recovery. |
| **DECISION REQUIRED · DEC-C16** — Which terms should be displayed and retained? | **Use the two fictional EUR offers in BR-M03 and preserve the displayed terms at save.** Reconfirm a changed offer before saving. A past selection stays intelligible without granting a future price guarantee. | Supply different seeded prices, currency or duration units and revise fixtures, validation and display. Repricing an existing choice on reopen instead requires disclosure and renewed consent, plus distinct original and current terms in M5. |

**Reserved for INC-06.** The wider DEC-C05 proposal allows one future prepaid period starting at the active period’s exclusive end, or an initial/late period starting on successful settlement. The wider DEC-C06 proposal covers explicitly simulated success, decline, timeout, durable attempt identity and atomic settlement with entitlement. Those policies, any change to the single-row constraint, effective-period lookup and simultaneous settlement versus abandonment need a separate contract. Reviewing INC-05 does not approve them.

## 7. OpenAPI 3.1 for new JSON operations

The operation IDs match §3. Apply BR-M01–08 alongside the schema, including lexical integer checks, no unexpected inputs, the success state of each operation and error precedence. HTML and unchanged APIs are outside this fragment. This is review material, separate from the generated implementation reference.

```yaml
openapi: 3.1.0
info:
  title: INC-05-MEMBERSHIP-SELECTION-HTTP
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
    Selection:
      type: object
      additionalProperties: false
      required: [plan_id, plan_version, request_id]
      properties:
        plan_id: {$ref: '#/components/schemas/Positive'}
        plan_version: {$ref: '#/components/schemas/Positive'}
        request_id: {$ref: '#/components/schemas/RequestId'}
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
    Plans:
      type: object
      additionalProperties: false
      required: [items]
      properties:
        items: {type: array, items: {$ref: '#/components/schemas/Plan'}}
    Checkout:
      type: object
      additionalProperties: false
      required: [checkout_id, request_id, plan, status, created_at, abandoned_at]
      properties:
        checkout_id: {$ref: '#/components/schemas/Positive'}
        request_id: {$ref: '#/components/schemas/RequestId'}
        plan: {$ref: '#/components/schemas/Plan'}
        status: {type: string, enum: [pending, abandoned]}
        created_at: {$ref: '#/components/schemas/Instant'}
        abandoned_at:
          oneOf:
            - {type: 'null'}
            - {$ref: '#/components/schemas/Instant'}
      oneOf:
        - properties: {status: {const: pending}, abandoned_at: {type: 'null'}}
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
    History:
      type: object
      additionalProperties: false
      required: [memberships, checkouts]
      properties:
        memberships: {type: array, maxItems: 1, items: {$ref: '#/components/schemas/MembershipView'}}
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
                     plan_not_found, create_request_conflict, plan_changed, checkout_pending,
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
    MissingPlan:
      description: plan_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    MissingCheckout:
      description: checkout_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Conflict:
      description: create_request_conflict, plan_changed or checkout_pending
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
  /api/memberships/plans:
    get:
      operationId: M2
      summary: List selectable plans
      responses:
        '200':
          description: List selectable plans
          content:
            application/json: {schema: {$ref: '#/components/schemas/Plans'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/Denied'}
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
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
  /api/memberships/checkouts:
    post:
      operationId: M4
      summary: Save one selection or return its receipt
      security:
        - Session: []
          CSRF: []
      requestBody:
        required: true
        content:
          application/json: {schema: {$ref: '#/components/schemas/Selection'}}
      responses:
        '201':
          description: Save one selection or return its receipt
          content:
            application/json: {schema: {$ref: '#/components/schemas/Saved'}}
        '401': {$ref: '#/components/responses/Unauthenticated'}
        '403': {$ref: '#/components/responses/WriteDenied'}
        '404': {$ref: '#/components/responses/MissingPlan'}
        '409': {$ref: '#/components/responses/Conflict'}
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
        '422': {$ref: '#/components/responses/BadInput'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
```
