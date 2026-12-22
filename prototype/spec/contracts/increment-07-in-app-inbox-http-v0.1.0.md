# INC-07 · In-app inbox

**INC-07-IN-APP-INBOX-HTTP v0.1.0 · Approved for local implementation · 2026-12-22**

A client who books a class can find the confirmation after signing in again. The assigned trainer sees that a place was booked, without seeing who booked it. A first cancellation and a saved change to a future class also leave notices. Each person marks their own notices read. The schedule and reservation history remain authoritative for current availability and booking state.

[Active manifest](../manifest.yaml) · [Prepared INC-07 scope](../drafts/course-project-preparation.md#implementation-increments) · [Prepared DEC-C07](../drafts/course-project-preparation.md#decisions-for-the-user) · [Booking approval](../approval-v0.1.1.md)

## Approval record

On 2026-12-22, after review of this exact version, the user said “Confirming suggested decisions, record it. Proceed with IMPLEMENT_CHANGE.” This approves the prepared INC-07 scope, both parts of DEC-C07, DEC-C21–23 and the local behavioral amendments in §2. It authorizes implementation in the sports-centre prototype. Sections 2–6 describe the approved behavior. Section 1 preserves the choices presented for review.

## 1. Decisions for review

| Decision | Recommendation in v0.1.0 | Alternative and effect |
| --- | --- | --- |
| **DECISION REQUIRED · DEC-C07 · Events and recipients** | Adopt the prepared recipient policy in §3. Include first client cancellation, the trainer's own edits and only accounts eligible at the change. Skip a missing trainer link. Exclude Admin and Reception, preserving DEC-C01. | Limit notices to the two events named in R-06. Remove cancellation capture from N5 and clients would need to check history to distinguish an old confirmation from a live booking. Suppressing self-notices would leave an empty class edit invisible in the trainer's inbox. Giving Reception access based on view 17 would require amending INC-02 and defining whose notices staff can see. |
| **DECISION REQUIRED · DEC-C07 · Delivery and failure boundary** | Follow Gap B sequencing and accept durable local inbox availability on the next read as the demo version of sending. Commit the event and all addressees with the source change. A failed core write can therefore refuse a booking. A subsequent inbox outage cannot undo it. Approve both behavioral amendments in §2. | Keep the original write independent and save notices best-effort afterward. A booking could succeed during capture failure, but a crash could permanently lose notices and the exact recipients. That weakens the prepared guarantee. Requiring the external channel in view 20 instead would defer delivery to a separate integration and reliability contract. |
| **DECISION REQUIRED · DEC-C21 · Meaningful edits** | Count every actual INC-04 edit, including capacity increases and reductions. With booking history, capacity is the only permitted change, so confirmed clients can receive a change notice. | Limit alerts to time, activity and room. Only trainers would see changes under today's history lock. Rescheduling booked sessions to reach clients would require a separate amendment to DEC-C04. |
| **DECISION REQUIRED · DEC-C22 · Access after a link or role change** | Keep history with the original account. Require the current active recipient role to list or mark. A trainer may read old notices after unlinking. Restoring the role and signing in restores access. A replacement inherits nothing. | Require the original effective trainer link as well. Former trainers would lose access to their own history on unlink or catalog deactivation. N2 and N3 would need an extra visibility check and hidden items would return 404. |
| **DECISION REQUIRED · DEC-C23 · Historical wording and read state** | Preserve event-time facts for the demo database lifetime, labelled as historical. Only an explicit action marks one item read. Catalog corrections appear on live pages. | Resolve current labels as in DEC-C10 and older notices would change after renames. Marking all on open would also clear unseen items and require a new, CSRF-protected batch operation with a defined cutoff. Neither behavior is implicit in R-06. |

DEC-C07 has two parts so that recipient coverage and failure behavior can be reviewed independently. A different choice needs corresponding revisions to the operations, schemas and scenarios before approval.

## 2. Scope, evidence and compatibility

[Project specification, pp. 2, 10–18](../../../docs/Informačný_systém_pre_správu_športového_centra.pdf) traces **R-06** (product owner, should, draft) to R-37. It names AC-06-1 without detailed steps. The scenarios below define local acceptance. R-02 / US-02 / AC-02-1 explicitly includes confirmation. AC-02-2 still rejects a full class. First cancellation notices, read tracking and the exact recipients are local extensions. Page 18 requires a confirmed reservation to survive notification failure. Its two-second target lacks a defined normal load. Record local booking latency with capture during implementation without claiming a formal pass.

The broad iteration list on p. 2 includes notifications. [GAP pp. 5–6](../../../docs/GAP_Analysis_IS_sportoveho_centra.pdf) and [Migration 07](../../../diagrams/PNG/07_Implementation_and_Migration_Viewpoint.png) stage them later. CP-08 depends on CP-03 scheduling and CP-05 booking. D-Notifikácie is proposed in GAP. [Requirements 16](../../../diagrams/PNG/16_Requirements_Realization_Viewpoint.png) calls notifications R4, booking R1, capacity C1 (C-60) and access C2 (C-39). C-01 is the PDF's booking interface example.

| Supplied EA evidence | Local ownership and limits |
| --- | --- |
| [Cooperation 01](../../../diagrams/PNG/01_Application_Cooperation_Viewpoint.png), [Layered 11](../../../diagrams/PNG/11_Layered_Viewpoint.png), [Structure 02](../../../diagrams/PNG/02_Application_Structure_Viewpoint.png) | Reservations and Schedule and Capacity supply changes to **Notifikácie / Modul notifikácií**. The Client and Staff Portals present the inbox through same-origin HTTP. No public event submission. |
| [Usage 03](../../../diagrams/PNG/03_Application_Usage_Viewpoint.png), [Service Realization 17](../../../diagrams/PNG/17_Service_Realization_Viewpoint.png), [Business 06](../../../diagrams/PNG/06_Business_Viewpoint.png), [Organization 14](../../../diagrams/PNG/14_Organization_Viewpoint.png) | Some views group payments and notifications and involve Reception. Use the separate notification owner in views 01/11/16. Users and Permissions supplies trusted access. Data Management supplies the trainer link. Neither payment nor Reception participates in delivery. |
| [Information 08](../../../diagrams/PNG/08_Information_Structure_Viewpoint.png), [Technology 20](../../../diagrams/PNG/20_Technology_Usage_Viewpoint.png) | A confirmation represents a reservation. The local event and individual read state add history in the shared SQLite store. Keep loopback FastAPI/Jinja2 and a small browser layer. No email, push, notification server, background jobs, broker, native app or external traffic. |

The supplied exports have no verified current EA baseline. URLs, event keys and transaction rules are local design choices.

### Changes to approved agreements

| Agreement | Proposed effect |
| --- | --- |
| [POC-BOOKING v0.1.1 §§1–5 and API §6](../prototype.md#6-approved-api-contract) | **Behavioral amendment.** Narrow the exclusions on notifications and separate persistent confirmation in §§1 and 3. Allow one historical event with recipient records for a real create or cancellation. The reservation alone controls ownership, state and occupancy. Extend the synchronous write boundary to include N7, so its storage failure can prevent success under existing BR-P09. Retain DEC-P03–08, BR-P01–09 and the exact C-01 and cancellation wire contracts. |
| [INC-04 v0.1.0 §§1–4](increment-04-trainer-scheduling-http-v0.1.0.md) | **Behavioral amendment.** Replace the explicit absence of notice side effects for a real edit with N6 and N7, including rollback on capture failure. Preserve publish receipts, editor access, history locks, versions, occupancy, overlap rules and DEC-C14. Creation remains silent. |
| [INC-01](../inc-01-client-account.md), [INC-02](increment-02-account-administration-http-v0.1.0.md#7-approval-and-decisions), [INC-03](increment-03-catalog-administration-http-v0.1.0.md#7-approval) | **Additive access and navigation** for Client and Trainer personal inboxes. No expansion of scheduling or account powers. Preserve account revocation, future assignment guards, explicit one-to-one links and current labels in schedule and history. No changes to admin screens or their data. |
| [INC-05](increment-05-membership-selection-http-v0.1.0.md#approval-record), [INC-06](increment-06-simulated-purchase-renewal-http-v0.1.0.md#approval-record) | No membership or checkout change. Keep effective periods for booking. No notice for selection, abandonment, simulation, settlement, renewal or expiry. |

**No existing HTTP request, response, error code or precedence changes.** Only N2 and N3 add JSON operations. No inbox data on session, schedule, editor, membership, account or reservation responses. Staff schedule reads remain aggregate with `moja_rezervacia_id: null`.

## 3. Which actions create a notice?

**BR-N01 · Existing guards first.** Retain [booking checks and repeats](../prototype.md#deterministic-processing-and-repeats) and [scheduling checks](increment-04-trainer-scheduling-http-v0.1.0.md#3-browser-and-http-operations). Authenticate, check role and any required trainer link, verify CSRF for writes, validate the original inputs, then apply business checks in order. Preserve existing 401, 403 and 422 formats. Only a new transition invokes N7.

| Operation and caller | Accepted input, success and recipients | Refusal or repeat |
| --- | --- | --- |
| **N4** · Client books from `/schedule` via `POST /reservations` | `{id_klienta,id_treningu}`. Commit a new confirmed ID and consume one seat. Return 201 `{id_rezervacie,stav:"confirmed"}`. One `reservation_confirmed` for the owner and assigned trainer. | In order, 403 `client_mismatch`, 404 `training_not_found`, then 409 `training_started`, 409 `duplicate_reservation`, 403 `membership_inactive`, 409 `capacity_full`. No event. A delayed POST after cancellation can pass all checks, creating a **new ID and event**. |
| **N5** · Client cancels from `/my-reservations` via `DELETE /reservations/{id_rezervacie}` | Exact owned ID, no body. First future cancellation retains the row, records cancellation and releases one seat even after membership expiry. Return 200 `{id_rezervacie,stav:"cancelled"}`. One `reservation_cancelled` for owner and assigned trainer. | Missing or foreign → 404 `reservation_not_found`. Already cancelled → same 200 even after start, no release or notice and no effect on a rebooking. Otherwise at or after start → 409 `training_started`. |
| **N6** · Effectively linked Trainer edits their own future class on `/staff/training-schedule` via `PUT /api/trainer/schedule/{id_treningu}` | Full `{activity_id,room_id,starts_at,ends_at,capacity,expected_version}`. Return 200 `TrainingEditorItem`. A changed activity ID, room ID, start/end instant or capacity advances the version once and creates **one** `training_changed` for the assigned trainer, including the editor, and each currently confirmed client. | Missing link → 403 `trainer_link_required` before CSRF. After validation, 404 `training_not_found` for absent or foreign, then 409 `training_changed` for stale version, `training_started`, `training_details_locked`, `training_start_not_future`, activity then room missing/inactive (404/409), 409 `capacity_below_occupancy`, trainer then room overlap (409). A valid matching-version no-op returns 200 with no increment or notice. |

**BR-N02 · Exact trigger set.** Compare normalized UTC instants and IDs, even when labels coincide. An edit that reverses a previous edit is a new change. Any reservation history, including cancelled history, permanently locks time, room and activity. Trainer assignment stays fixed. Capacity must be positive and at least confirmed occupancy. An empty class edit reaches the trainer alone. A publication (`POST /api/trainer/schedule`, 201), its receipt replay or conflict, occupancy changes alone, account and catalog maintenance, passage of time, reads, failures and fixtures never generate a training-change event. No staff cancellation, rescheduling of booked sessions, reminders or broadcasts.

**BR-N03 · N7, internal capture.** Only Reservations (N4/N5) and Schedule and Capacity (N6) call Notifications within their write transaction. Supply the trusted transition, its UTC time (`created_at` on the notice), the training as saved, the prior training for an edit and the source identity below. Resolve recipients from the same transactional state. No browser-provided recipient, text or delivery flag.

| Unique source key | Recipient resolution at the change |
| --- | --- |
| `(reservation_confirmed, reservation_id)` or `(reservation_cancelled, reservation_id)` | Use the reservation's owner even on cancellation. Resolve the trainer separately for each event. No other clients. |
| `(training_changed, training_id, resulting_version)` | Distinct owners of confirmed reservations on that training, regardless of current membership, plus its trainer. Exclude cancelled-only owners. |

For the trainer use only the assigned active catalog record's effective link to an active `trainer` account under BR-CAT04. Without one, omit that recipient and continue. Never infer identity from names or a seed login. A lookup failure is a storage error, distinct from a missing link. A later binding never backfills earlier events.

Persist one immutable event per key with the §4 facts, and one initially unread row per distinct `(event, account)` with a stable individual notice ID. Enforce both uniqueness rules durably. A second capture of the same transition reuses the saved outcome without recalculating recipients or resetting read state. Conflicting source facts for one key are an internal consistency failure. No independent commit or network call. Return control to the source operation, which reports success only after commit.

## 4. Inbox interactions and HTTP contract

**BR-N04 · Access.** Active `client` and `trainer` sessions only. Scope every lookup to the trusted account, including direct requests and repeats. Membership and a current trainer link are unnecessary for reading one's own history. INC-02 keeps Client and staff account types separate. An unlink, role change, disable or later reassignment never transfers or deletes a notice. A disabled account cannot sign in. Disabling or changing role revokes sessions. An active Admin or Reception session cannot use this inbox.

| Operation | Input and success | Failure and recovery |
| --- | --- | --- |
| **N1** · Open **Oznámenia** at `GET /inbox` | Session only. Add a link to shared navigation for these roles, including `/schedule`, client `/my-reservations`, `/profile`, `/memberships`, trainer `/staff` and `/staff/training-schedule`. Return 200 Slovak page and load N2. Opening, refreshing and leaving change no domain state. | Anonymous, expired or revoked → 303 `/login`. Other active roles → 303 `/staff`. No protected content on redirect. Show a safe Slovak retry page on server failure (503 or 500). |
| **N2** · List or refresh `GET /api/notifications` | Session only. 200 `{items:[Notice,...],unread_count:integer}`. All own rows in descending `created_at`, then descending notice ID. Count null `read_at` values in that same snapshot. Empty → `{"items":[],"unread_count":0}`. No write, filtering, cursor or implicit marking. | Common errors below. A failed read is unavailable, never an empty inbox or zero count. Offer **Skúsiť znova**. Keep the rest of the app usable. |
| **N3** · **Označiť ako prečítané** via `PUT /api/notifications/{notification_id}/read` | Session, one notice ID and CSRF header. No body. On first mark set just that recipient's `read_at` to server UTC. Return 200 `{notification_id,read_at}` after commit. Repeats and simultaneous marks return the original time. | After common checks, absent and another person's ID both return 404 `notification_not_found`, including a different recipient of the same event. No writes on refusal. On a lost response reload N2 before offering another mark. |

**BR-N05 · JSON processing order.** Use same-origin `poc_session` and `Cache-Control: no-store` on inbox pages and responses. Use the existing `GET /session` user and token, login rotation and logout revocation. No caller-supplied identity. For N2 and N3 use sanitized `{"error":{"code":"...","message":"..."}}` without input echoes, SQL, tokens or private data in errors or logs.

1. Missing, invalid, expired, disabled or revoked session → `401 unauthorized`.
2. Active disallowed role → `403 forbidden`.
3. N3 missing or invalid `X-CSRF-Token` from the current session → `403 csrf_invalid`.
4. Either route with any query parameter or nonempty body, or an N3 ID outside 1–9007199254740991 or other than ASCII decimal digits → `422 validation`. Reject even `{}`, caller-provided read times and owner filters.
5. Apply the scoped lookup. Authorize reads in the returned snapshot. An already authorized read can finish after revocation. Recheck session, role, CSRF and ownership within the write transaction after waiting or retrying, even for an already read item.

**BR-N06 · Notice contents.** The closed model in §6 uses UTC RFC 3339 instants ending in `Z`. Store the activity and room labels, start and end, capacity and training ID at the event. For an edit, `previous` contains only the former values of changed fields, at least one. Use the associated label for an activity or room ID change. For confirmations and cancellations `previous` is null. Render catalog text as plain text. Keep source keys, account and reservation IDs, editor identity, participant details, links between recipients, membership and payment information out of both projections. Never expose a participant list. No delete, mark-unread or bulk action.

An example N2 response for the last remaining confirmed client after a capacity reduction follows.

```json
{
  "items": [{
    "notification_id": 41,
    "kind": "training_changed",
    "created_at": "2026-12-22T09:00:00Z",
    "read_at": null,
    "training": {
      "id_treningu": 8, "aktivita": "Joga", "priestor": "Sála A",
      "starts_at": "2026-12-28T15:00:00Z", "ends_at": "2026-12-28T16:00:00Z",
      "capacity": 2
    },
    "previous": {"capacity": 3}
  }],
  "unread_count": 1
}
```

**BR-N07 · Browser behavior.** Show an inbox-local count, event and training times in Europe/Bratislava with offset, activity, room, event kind and explicit **Neprečítané** or **Prečítané**. A client sees “Vaša rezervácia bola potvrdená” and the trainer sees “Pribudla rezervácia”. Distinguish cancellation from confirmation. For the example show “Kapacita sa zmenila z 3 na 2”. Identify the facts as of the event. Use existing schedule and own-history links for current state. Support keyboard use, accessible status feedback and phone width. Provide distinct loading, empty, error and refresh states.

Disable the pending action. Apply a confirmed N3 result and refresh N2 for the count. If refresh fails, show that the list needs refreshing. Never infer a successful mark from a timeout, decrement twice or let an older response replace a newer snapshot. After an uncertain attempt, hold marks until refresh succeeds and require explicit retry if still unread. Clear private data on account change, logout or access loss, discard stale responses and return to the permitted page. Do not retain inbox content in browser storage.

Keep immediate booking, cancellation and editor feedback independent of N1–N3. Before booking, refresh `GET /trainings` and require fresh confirmation of changed details under DEC-C14. After rejection or uncertainty reconcile availability and `GET /reservations`, block repeat submission on failed reconciliation and never automatically replay a booking POST. For an uncertain edit read `GET /api/trainer/schedule` and compare current values and version under BR-S04. Keep saves blocked on failed refresh. An inbox entry cannot prove the current state or authorize a retry.

## 5. Consistency and acceptance

**BR-N08 · One commit.** Serialize producers, marks, account, catalog and membership writes in the existing SQLite boundary. Use fresh UTC after waits and retries and immediately before mutation for the original authorization, time and eligibility checks. Resolve the effective period again at handover. Never commit a partial recipient set. Failure before commit, including event, recipient or mark storage, rolls back the entire affected transaction. Unavailable storage or exhausted lock retries → `503 storage_unavailable`. Other unexpected failures → sanitized `500 internal_error`. An ordinary lost business race must return its specified result. Once committed, a lost response, list failure, render failure or failed mark never reverses the source change. No compensating cancellation or second delivery.

**BR-N09 · N8, local lifecycle.** The local operator stops the server and uses the existing explicit `python -m app.migrate [--db <path>]` on a supported database. Extend [the 0.7.1 baseline](../../README.md#dáta-reštart-a-reset) and preserve earlier supported upgrades, including [settlement validation](../../reports/validation-inc-06.md). First upgrade adds empty inbox storage. Preserve identifiers, linked accounts, eligible sessions, bookings, versions, catalog references, periods, checkouts, attempts and receipts. No historical events. Successful migration or repeat exits zero. Refuse missing, foreign, unsupported, corrupt or unavailable stores safely with nonzero exit and no partial upgrade. Normal restart, repeat migration and initialization preserve notices and read times. Fresh seed and explicit `python -m app.seed --reset-demo` on recognized demo data give empty inboxes. Only explicit reset clears existing demo history and sessions. No automatic reset or delivery on startup.

### Operation map

All notice operations trace to R-06 / R-37 / CP-08 / local AC-06-1. Access uses R-07 / C-39 / I-05 throughout. N numbers identify the interfaces above. Each row cites local BR-N rules and SC-N scenarios by number.

| Operation | Additional trace and responsible service / component | BR-N | SC-N |
| --- | --- | --- | --- |
| N1 · Navigation, open and exit | Client and Staff Portals with Users and Permissions | 04, 07 | 01, 02, 10 |
| N2 · List, count, refresh | Notifikácie / Notifications with Users and Permissions | 04–08 | 01–03, 05, 09–11 |
| N3 · Mark and reconcile | Notifikácie / Notifications with Users and Permissions | 04–08 | 01–03, 09–11 |
| N4 · Book and reconcile | R-02, AC-02-1/2, CP-05, C-01, C-60, I-01/04/06 · Client Portal and Reservations with Memberships and Schedule and Capacity | 01–03, 07–08 | 04, 06–10 |
| N5 · Cancel and reconcile | R-02, US-02, CP-05, BR-P03/06/07/08 · Client Portal and Reservations | 01–03, 07–08 | 04, 06–10 |
| N6 · Edit, distinguish publish, refresh | R-04, US-04, AC-04-1, CP-03, R-02, C-60 · Staff Portal and Schedule and Capacity with Reservations | 01–03, 07–08 | 05–10 |
| N7 · Capture and resolve recipients | R-02/04, R-05 / CP-02 trainer link, R-07 / CP-01 account status · Notifications with Data Management, Users and Permissions, Reservations, Schedule and Capacity and SQLite | 01–04, 06, 08 | 04–11 |
| N8 · Upgrade, seed, restart and reset | R-02/03/04/05/07 compatibility · SQLite storage and Notifications | 08–09 | 11 |

### Acceptance scenarios for IMPLEMENT_CHANGE

Use disposable databases, a controlled clock and independent connections for contention. Compare responses, source state, exact event keys, recipient sets and read times. These are proposed checks.

| ID | Action and expected outcome |
| --- | --- |
| SC-N01 | A new client without membership and an unlinked trainer each open an empty inbox. Book as Anna with a linked trainer. Each recipient sees one unread item, with different IDs. Boris sees none. Repeat GETs leave both unread. Mark Anna's, verify 200 and count zero. The trainer still has one unread. Inspect both projections for private fields. |
| SC-N02 | Exercise the HTML redirects and both JSON routes directly. Combine revoked session, wrong role, bad token, invalid ID and body to verify 401 → 403 role → 403 CSRF → 422 precedence as each earlier fault is removed. Reject owner queries, GET bodies, zero, signed, oversized or non-decimal IDs and PUT bodies. Valid foreign and absent IDs give identical 404, including the trainer's copy. No changes. |
| SC-N03 | Two sessions mark the same item concurrently. Both receive the same first timestamp. Repeat after restart. Race marking an old notice with a new event. The new one stays unread. Drop a successful mark response, fail the first refresh and then recover the stored result without another write. |
| SC-N04 | Verify N4 and N5 with the exact existing responses and one event each. Cancel after membership expiry, then repeat concurrently and after start. No extra release. Rebook while eligible before start on a separate fixture, including delayed POST replay. Expect a new confirmation. Deleting the old ID again leaves it intact. First cancellation of a seeded reservation produces only the cancellation event. |
| SC-N05 | Publish and replay a training with no alerts. Edit several unlocked fields together and get one trainer-only notice with the correct prior values. Book two clients and cancel one. Change capacity up and down to occupancy. Only the trainer and still-confirmed client get each edit. Cancel the last seat. Details remain locked and the next valid capacity edit reaches just the trainer. Rename a room. Old notices retain the prior wording while schedule and history show the new name. |
| SC-N06 | For every N4–N6 refusal in §3, access or CSRF denial, invalid input, stale edit, matching no-op and failed publish, assert no new events or recipient changes. Check inactive membership, duplicate before full, first cancellation at start, valid equal UTC instants and booking or editing across a start boundary during lock wait. Check a membership handover after retry. Exercise all INC-06 outcomes with no alerts. |
| SC-N07 | Race two active clients for the last place. One 201 and one 409 capacity_full produce one confirmation event. Race the same client twice for one 201 and one duplicate. Concurrent first cancellations produce two 200 responses and one cancellation event. Two real edits with one version produce one event and one stale 409. Never exceed capacity. |
| SC-N08 | Exercise both serialization orders. Booking before a permitted capacity edit includes the owner, booking after excludes them from that edit. Cancellation before the edit excludes them, cancellation after preserves their notice. With one of two seats taken, reducing capacity to one first makes the next booking fail with `capacity_full`. Booking first makes that reduction fail with `capacity_below_occupancy`. A first booking locks details, or the earlier edit wins and the booking snapshot uses revised details. Only successful changes produce events. |
| SC-N09 | With no effective link, book for the client alone. Race first binding with booking and verify trainer inclusion only if binding wins. Later cancellation uses the then-effective link. Confirm future assignment guards. After start, unlink and replace the trainer account. Only the original trainer retains old history. Change its role or disable it before a queued mark. Old session gets 401, a new disallowed role gets 403. Restoring Trainer and signing in restores its own state. A mark committed first survives revocation. |
| SC-N10 | Fail event insertion, the last recipient insert and commit separately on each producer. Verify 503 or sanitized 500 and no partial source or inbox state. Fail a mark and verify no read transition. After a successful commit drop the response, break listing and rendering, then restore them. Booking, capacity, version and notices survive. Exercise §4 recovery, including interrupted DELETE and PUT, no automatic booking retry and failed refresh. Check Slovak desktop and phone layouts, keyboard use and account switching. |
| SC-N11 | Upgrade populated 0.7.1 and earlier supported copies. Verify all prior data and replay behavior with zero backfill. Create events, mark one and leave another unread. Reload, restart, rerun migration and initialize. Both states survive. Inject upgrade failure and check the original store. Verify invalid-store refusal, clean seed and explicit reset on disposable copies. |

Retain applicable SC-P01–20 and INC-02–06 regressions, especially SC-S04–10. Compare existing HTTP schemas and error ordering with the approved contracts. The historical generated API file describes the original baseline only.

## 6. OpenAPI 3.1 fragment

Only the new JSON operations are shown. Sections 3–5 govern cross-field rules, ordering, access, empty bodies, rejection of query parameters and transactional behavior.

```yaml
openapi: 3.1.0
info:
  title: INC-07-IN-APP-INBOX-HTTP
  version: 0.1.0
security:
  - Session: []
paths:
  /api/notifications:
    get:
      operationId: listOwnNotifications
      description: N2. An authorized snapshot of all notices for this account.
      responses:
        '200':
          description: Newest first with the count of unread items
          content:
            application/json:
              schema:
                type: object
                additionalProperties: false
                required: [items, unread_count]
                properties:
                  items:
                    type: array
                    items: {$ref: '#/components/schemas/Notice'}
                  unread_count: {type: integer, minimum: 0}
        '401': {$ref: '#/components/responses/Unauthorized'}
        '403': {$ref: '#/components/responses/Forbidden'}
        '422': {$ref: '#/components/responses/Invalid'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
  /api/notifications/{notification_id}/read:
    put:
      operationId: markOwnNotificationRead
      description: N3. Set the first read time once. No request body.
      parameters:
        - name: notification_id
          in: path
          required: true
          description: ASCII decimal digits only
          schema: {$ref: '#/components/schemas/Positive'}
        - name: X-CSRF-Token
          in: header
          required: true
          schema: {type: string, minLength: 1}
      responses:
        '200':
          description: Original read time including on repeats
          content:
            application/json:
              schema:
                type: object
                additionalProperties: false
                required: [notification_id, read_at]
                properties:
                  notification_id: {$ref: '#/components/schemas/Positive'}
                  read_at: {$ref: '#/components/schemas/Instant'}
        '401': {$ref: '#/components/responses/Unauthorized'}
        '403': {$ref: '#/components/responses/WriteDenied'}
        '404': {$ref: '#/components/responses/Missing'}
        '422': {$ref: '#/components/responses/Invalid'}
        '500': {$ref: '#/components/responses/Failure'}
        '503': {$ref: '#/components/responses/Unavailable'}
components:
  securitySchemes:
    Session: {type: apiKey, in: cookie, name: poc_session}
  schemas:
    Positive: {type: integer, minimum: 1, maximum: 9007199254740991}
    Instant: {type: string, format: date-time, pattern: 'Z$'}
    Previous:
      type: object
      additionalProperties: false
      minProperties: 1
      properties:
        aktivita: {type: string}
        priestor: {type: string}
        starts_at: {$ref: '#/components/schemas/Instant'}
        ends_at: {$ref: '#/components/schemas/Instant'}
        capacity: {$ref: '#/components/schemas/Positive'}
    Training:
      type: object
      additionalProperties: false
      required: [id_treningu, aktivita, priestor, starts_at, ends_at, capacity]
      properties:
        id_treningu: {$ref: '#/components/schemas/Positive'}
        aktivita: {type: string}
        priestor: {type: string}
        starts_at: {$ref: '#/components/schemas/Instant'}
        ends_at: {$ref: '#/components/schemas/Instant'}
        capacity: {$ref: '#/components/schemas/Positive'}
    Notice:
      type: object
      additionalProperties: false
      required: [notification_id, kind, created_at, read_at, training, previous]
      properties:
        notification_id: {$ref: '#/components/schemas/Positive'}
        kind: {enum: [reservation_confirmed, reservation_cancelled, training_changed]}
        created_at: {$ref: '#/components/schemas/Instant'}
        read_at:
          oneOf:
            - {type: 'null'}
            - {$ref: '#/components/schemas/Instant'}
        training: {$ref: '#/components/schemas/Training'}
        previous:
          oneOf:
            - {type: 'null'}
            - {$ref: '#/components/schemas/Previous'}
      if:
        properties:
          kind: {const: training_changed}
      then:
        properties:
          previous: {$ref: '#/components/schemas/Previous'}
      else:
        properties:
          previous: {type: 'null'}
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
              enum: [unauthorized, forbidden, csrf_invalid, validation,
                     notification_not_found, internal_error, storage_unavailable]
            message: {type: string}
  responses:
    Unauthorized:
      description: unauthorized
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Forbidden:
      description: forbidden
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    WriteDenied:
      description: forbidden or csrf_invalid
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Missing:
      description: notification_not_found
      content:
        application/json: {schema: {$ref: '#/components/schemas/Error'}}
    Invalid:
      description: validation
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
```
