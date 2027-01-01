# Client Portal Open Product Questions

## Status

**Open; no decision is made by this requirements baseline**

1. What is the complete lifecycle of an approved presupuesto, including the
   point of immutability, replacement, withdrawal, and retention?
2. What is the detailed relationship between an approved presupuesto and a
   factura, given that approval and invoice creation are distinct facts?
3. Which actor or external system is authorized to publish an approved
   presupuesto to Client Portal?
4. How are approved snapshots versioned, selected, superseded, retained, and
   addressed?
5. How does a project move from a manual portal budget to an imported approved
   snapshot without losing history or misrepresenting existing data?
6. Who has authority to approve a presupuesto for client publication, and what
   future approval workflow supplies that decision?
7. Does Client Portal need a separate client-access close or revoke action in
   addition to Registry archival?
8. How are changes in a later approved presupuesto reflected when the portal
   already contains Expenses, allocations, progress, and payments?
9. How are internal PresuPro zones mapped to stable client-facing Budget
   Sections?
   **Owner 2026-12-01:** the agent decides it. The mapping is a function the
   agent writes and proves in Cabinet Kernel, in the flow that publishes an
   estimate to the portal; neither PresuPro nor the portal holds a mapping
   rule. What this asks of the services is completeness of description: the
   estimate's zones and items are described as ports in PresuPro's manifest
   record (done 2026-12-01), and the snapshot the portal accepts must be
   described the same way (Q32).

## Operational questions discovered after the baseline

### Q10 — Recovery after one-time service credential delivery is lost

Observed on 2026-11-04 while onboarding the PresuPro estimate producer for
`Proyecto Demo Facebook`:

- creating a service principal succeeds independently of credential issuance;
- credential issuance persists an active credential and returns its plaintext
  exactly once;
- the administrative HTTP surface exposes create, issue, revoke, grant and
  status-change operations, but no operation to list or read service
  principals and their non-secret credential metadata;
- if the response is lost, or the operator fails after issuance but before
  durably recording `principal_id` and `credential_id`, the plaintext is
  correctly unrecoverable, yet the administrator also cannot address the
  unknown active credential through the supported HTTP API to revoke it.

Questions requiring an explicit product/security decision:

1. Must the administrative API expose a list/read projection for service
   principals, credential metadata, and producer grants so an administrator
   can locate and revoke an orphaned credential?
2. Should credential issuance require an operator-supplied idempotency key or
   a prepare/confirm protocol, or is recovery by listing metadata and rotating
   credentials sufficient?
3. Must the one-time-secret response contract be shared by operator tooling so
   a response-shape mismatch cannot silently strand an active credential?
4. What recovery procedure and audit evidence are required when principal
   creation and credential issuance succeed but local secret custody fails?

Until this is decided, an operator must not blindly repeat principal or
credential creation after an ambiguous or lost response. The incident must be
reconciled and the orphaned credential revoked through an authorized
administrative recovery procedure first.

### Q11 — Accepted snapshot cannot reach human activation

Observed on 2026-11-04 with the accepted PresuPro snapshot for `Proyecto Demo
Facebook`:

- `snapshot.publish` accepted and durably stored the immutable snapshot;
- the accepted import deliberately does not create `PortalSection`,
  `SectionPlan`, or `BudgetVersion` records;
- `activate_budget_version` requires an already existing `version_id` and is
  correctly restricted to a human staff capability;
- no public operation materializes an accepted snapshot into an inactive
  candidate BudgetVersion for that human to review and activate.

Which boundary owns materialization?

1. Does an accepted import atomically create an inactive snapshot-backed
   BudgetVersion and its stable sections/plans, while leaving activation to a
   human?
2. Or must staff explicitly call a separate idempotent "prepare budget from
   snapshot" operation before activation?
3. What identity makes materialization replay-safe, and what happens when the
   active manual budget already has progress, allocations, expenses, and
   payments?

Until this is decided, a kernel scenario may publish and report an accepted
snapshot, but must not claim that the client-visible budget was updated.

Observed again on 2026-11-18 with estimate v2 of Guifré 9
(`b13c5547-fe49-439d-a7d8-0a02b2c19a7b`): the producer received a grant, but
the client budget could only be changed through the manual path. The project
has one manual `BudgetVersion`; `put_section` edits it in place, so the v1
amounts were overwritten and the portal keeps no client-visible trace of v1
(only audit entries). Open question 5 and 8 are therefore live, not
theoretical. Owner position 2026-11-18: delivering the approved estimate is the
job of a separate deliverer, not of the portal; the open part is the
materialization of an accepted snapshot into a candidate budget (questions 1–3
above).

### Q12 — The binary intake the design relies on was never built

The former `spec/30_modules.md` (State 3, "Binary storage boundary"; now `30_modules.md` `binary_storage`) makes
`binary_storage` an opaque read boundary: "OCR/Telegram intake remains
responsible for placing the binary and supplying a stable reference; the
portal does not become an upload or recognition system." No such intake
exists.

Observed on 2026-11-05 while giving the client of the Registry project
`52b132d7-0a94-44e7-9aab-63a77ca770f2` (Ponent 13) access with three progress
photos:

- `photo.publish` correctly accepts only a `file_ref` and is replay-safe by
  `intake_id`;
- the bytes behind that `file_ref` were placed by an operator over SSH and
  `docker cp` into the portal binary volume, outside every declared surface;
- expense documents arrive the same way through `tools/portal_import` (an
  operator package copied into the container);
- the owner's workplace (cabinet_kernel on the owner's PC) reaches the portal
  only over HTTPS and therefore cannot supply a photo at all.

Owner decision 2026-11-06: **keep the State 3 decision.** The portal stays a
read boundary for binaries; a separate intake service places binaries and
supplies references. Uploading into the portal itself was considered and
rejected as the larger architectural change.

Questions this leaves to the portal contract:

1. How does the intake service hand a placed binary to the portal: a shared
   binary store the portal reads, or a portal-owned "accept reference"
   operation that verifies existence, size and media type before any record
   points at it?
2. Who owns the `file_ref` namespace (`photos/<project_id>/…`,
   `expenses/…`), and may two services write into it?
3. Which principal calls `photo.publish` and expense intake for intake-placed
   binaries: the staff member, or a `ServicePrincipal` with an intake-only
   capability and project grants (as for snapshot producers)?
4. What does the portal do with a `file_ref` whose bytes are absent, replaced,
   or larger than `binary_max_read_bytes`?
5. What is `intake_source` for the new path, and is it a closed vocabulary?

Until this is decided, operator placement stays the declared temporary route,
marked as outside the API in `platform/manifest/client_portal.json`.

Observed again on 2026-11-18 (Guifré 9): eight photos and five expense
documents were placed by the operator the same way. Owner position
2026-11-18: the object folders already reach the VPS through Syncthing-fork
(`obras/<object>/foto`, `…/Facturas`); the deliverer connects those folders to
the portal. Questions 1–5 above still define the contract it must meet.

### Q13 — A viewer's access codes cannot be listed

Observed on 2026-11-05 for viewer `9636b10b-f170-465d-8cf7-fd0c75bc2842`: the
one-time access code was shown once and missed by the owner; a new code was
issued. The API exposes no list or read of a viewer's credentials, so the old
`credential_id` could only be found by reading the portal database.

Corrected 2026-11-06 (owner): issuing a code does **not** leave older codes
valid. `issue_viewer_access` (Factory `application/viewer_access.py`
lines 200–217, accepted spec note "MUST revoke every non-revoked prior
credential") revokes every prior code and every session of the viewer in the
same transaction, as `01_models.md` M02 designs. The remaining gap is only
that codes cannot be listed through the API (question 1); question 2 is
already the service's behaviour.

1. Must the administrative API expose a read projection of a viewer's
   credential metadata (id, created_at, revoked_at; never the secret)?
2. Should issuing a code for a viewer optionally revoke that viewer's previous
   active codes in the same transaction?
3. Is this one decision with Q10 (service credentials), i.e. one recovery
   model for every one-time secret?

### Q14 — Onboarding a client is not replay-safe

`viewer.create` has no key and no list route for a project's viewers;
`budget.put_section` without a `section_id` creates a new section on every
call; replay of `budget.open_manual` and `budget.activate` is unverified.
On 2026-11-05 the operator tooling had to guard these by intent flags and by
looking up its own section by display name.

1. Must a project's viewers be listable (display name, status, grant), so a
   tool can ask whether a client already has access?
2. Does a manual budget section need a caller-supplied stable key, like
   `source_key` for imported snapshots, instead of the display name?
3. What is the intended replay behaviour of opening and activating a manual
   budget version?

**Q14.1 — owner requirement, 2026-12-26.** Yes. When the owner selects
an existing project in Cabinet, find its viewers even if the grants predate
Cabinet. The owner should not need a viewer id or a client's access code.
The interim owner-only check with a known code covers only that viewer.
Questions 2 and 3 remain open.

Design input for the next authoring pass. Preserve administrator-only
access management (R0-14, A1, A2) and the absence of Registry catalogue
discovery (R0-26). Query the supplied project only. Return every active
grant of an active viewer under A11, with the viewer and grant ids.
Do not expose a credential, hash, session, address or contact. Distinguish
multiple viewers, a viewer without a usable code, an empty result and a
failed read. Cabinet must not create another viewer on a failed check or
silently choose between viewers. Discovery must leave all keys and grants
unchanged. Check on a pre-existing grant with an empty Cabinet journal,
on revoked grants and viewers, and on a different project. An operator or
viewer must receive no directory. This is a requested change, not an
operation in the accepted Factory spec.

### Q15 — Review of the case against the current Workbench standard

Recorded 2026-11-06. The case predates the current authoring standard:

- the Workbench gateway reports State 1 as "not indexed as canonical models"
  and cannot read the case text (`design_context`, `find_absence` fail);
- `90_factory_target.json` is absent, so the case names no Factory project,
  and Factory `client_portal_sandbox` names no Workbench case;
- the Factory spec was accepted on 2026-08-17 (32 inspector WARN, 456
  partially parsed or unparsed notes, OTK verdict WARN);
- unlike every other case, the canonical ref `product-decisions-and-reassembly`
  is not an `agent/…` branch.

Before Q11–Q14 or new functionality are designed, the case must be migrated to
the current standard and linked to its Factory project, so that portal changes
can follow the Workbench → Factory route.

Migration findings (2026-11-06, branch `agent/client-portal`; `SOURCE.md`):

- the authoritative design text is the authoring pass of 2026-07-18/19
  (former `spec/`); the former top-level `01_…`–`09_…` are the frozen
  requirements baseline, now under `baseline/`;
- the accepted Factory spec (sha256 `459ac96c…`, 2026-08-17) is 45 accepted
  Factory changes ahead of that text (565 contracts against 318, 39 modules
  against 20). The migration carries the accepted spec's meaning, each change
  into its earliest owning state with its Factory commit cited;
- `PROJECT_INDEX.json` on `main` still names `product-decisions-and-reassembly`
  as this case's canonical ref; until it names `agent/client-portal`,
  `tools/authoring.py` and the Workbench gateway read the old layout.

### Q16 — Estimate capability box for the client's own chat agent

Owner requirement 2026-11-06. For every accepted estimate version the client
can download, from the cabinet, an **estimate box**: one self-describing
package the client hands to their own chat agent (ChatGPT or similar) to get
explanations and reports in the form they want. It is the counterpart of the
Cabinet Estimator Box (`box_index`, `scope_manifest`, `agent_task_markdown`),
which prepares an estimate; this box follows an accepted one and carries no
open uncertainty.

Intended content (to be closed in State 1):

- the accepted estimate version: zones, lines, quantities, units, unit prices,
  IVA rate and amounts, totals;
- the owner's open-book model (owner, 2026-11-06): materials carry their
  purchase price and a disclosed margin of 5–10 %, and every purchase invoice
  of the object is listed with its amount and a reference the client can open
  in the cabinet;
- provenance: Registry project, PresuPro estimate id and revision, acceptance
  date, the Holded invoice reference when one exists;
- verification facts: what was checked and how (estimate accepted, totals
  recomputed and equal, IVA rates supported, invoice issued from this
  version, purchases reconciled against the plan by Cabinet: bought outside
  the plan, planned but not bought, net variance), each as data, not prose;
- an agent guide: what the box is, how to read it, what is verified, what is
  not (no legal or tax advice, no recomputation under other rules), and the
  contact for questions;
- a content hash over everything above.

It is produced by a cabinet_kernel scenario: read the accepted PresuPro
estimate → a pure, admitted function builds the box → publish to the portal
as a producer. The same input yields the same box and the same hash.

Questions for the portal:

1. Where does the box live: inside the immutable snapshot (Q11), as its own
   versioned record next to it, or as an ExpenseDocument-like downloadable
   document? A JSON record avoids the binary intake of Q12.
2. Open book is the rule, so purchase prices, margins and invoices are in the
   box. What still stays out, and who decides it per field: supplier account
   or contact data on invoices, internal notes, labour cost breakdown, store
   links? How is a purchase invoice referenced so that the box and the
   cabinet's ExpenseDocument show the same document (same hash)?
3. Visibility: a box becomes client-visible only after a staff decision, like
   photos and documents, or on publication?
4. Download contract for viewers: format (one Markdown file with an embedded
   JSON block, or an archive), media type, file name, and whether earlier
   versions stay downloadable after a later one is accepted.
5. The guide is text the portal hands to a third-party agent. What keeps it
   descriptive only — generated from data by the admitted function, never
   free text from staff — so that the box cannot instruct the client's agent
   beyond explaining the estimate?
6. Personal data: the client's own name, NIF and address may be in the box;
   nothing about other clients, staff accounts or internal notes may.

### Q17 — Dependency vulnerability and update policy

Raised 2026-11-06 by the State 2 security review of the migration
(`02_rules.md` A31, OQ-17). The portal is reachable from the internet and runs
on externally maintained libraries pinned in the Factory deployment
(`projects/client_portal_sandbox/deploy/requirements.txt`: fastapi, pydantic,
argon2-cffi, uvicorn). No design state and no accepted spec change says how a
vulnerability in them is noticed, who updates the pins and how fast, or that
no such policy is needed.

1. Is a dependency vulnerability and update policy required for the portal?
2. If yes: what source is watched, who decides an update, and within what
   time does a fix reach production?

Answered 2026-11-06 (owner: current service behaviour accepted; technical
decisions delegated): `02_rules.md` A32 — the exact pins are the only
dependencies, change only through the Factory route, and are checked against
known vulnerabilities before a deploy; no runtime feature is added.

### Q18 — Tie-break order of the derived views

Found 2026-11-06 by the migration (`02_rules.md` A27, OQ-18). For records with
equal dates the case and the accepted Factory spec order differently:

| list | State 1 (`01_models.md`, text of 2026-07-19) | accepted Factory spec (`rules.derived_view_ordering`, `d2c4511e`) |
|---|---|---|
| expenses | `(document_date, expense_id)` descending | document date desc, created at desc, id desc |
| allocations of an expense | `allocation_id` | created at asc, id asc |
| payments | `(payment_date, payment_id)` descending | payment date desc, recorded at desc, id desc |
| photos | `(photo_date, photo_id)` ascending | photo date asc, published at asc, id asc |

The Factory commit calls these values "undeclared", so they were chosen
without the case text. Which order does the client see?

Answered 2026-11-06 (owner: current service behaviour accepted; technical
decisions delegated): the accepted `rules.derived_view_ordering` is adopted
as it is (`02_rules.md` A27).

### Q19 — Email challenges and security notices are not carried out

Found 2026-11-06 by the State 0 round-03 (T23) and the State 3 migration. In
the accepted Factory spec (sha256 `459ac96c…`) the challenge operations of
`02_rules.md` A10 "remain inert while StaffChallengeRepository is deferred":
`issue_email_verification`, `confirm_email_verification`,
`request_email_change`, `confirm_email_change` and `complete_password_reset`
answer with the concealed authentication rejection and change nothing, and
`request_password_reset` returns without doing anything (Factory code
`application/staff_challenges.py`). The three token-free notices of A10
(`password_changed_notice`, `email_changed_notice`,
`account_security_notice`; A11 "security notice sent") have no sending
function at all; the former State 3 gave `staff_identity` a
`send_staff_security_notice` capability. The running service sends no email.

1. Should the portal carry out the email challenges and send these notices (a
   missing feature, outside the migration)?

Kept for now (owner 2026-11-06: current service behaviour accepted; technical
decisions delegated): `00_product.md` R0-19 and R0-23; an administrator
activates a new staff account, no State 3 module sends a notice, and A10
stays the design the challenges follow once built.

Closed 2026-11-07 by the owner: "remove the staff email/password challenge
feature from the spec. There are no human staff; the owner opens portal
sessions himself and an agent works through cabinet_kernel; no e-mails are
ever needed." Answer to 1: no. The challenges, the email delivery and A10 are
removed from the design (`00_product.md` R0-03, R0-23; `SOURCE.md`, deviation
of 2026-11-07).

### Q20 — Access-refused snapshot imports are not recorded

Found 2026-11-06 by the State 4 round-01 and the State 2 round-18 re-asks. The
running import route (Factory code `api/router.py` `publish_snapshot_endpoint`,
lines 311–312; accepted `rules.http_router_backend`, route
`publish_snapshot_endpoint`, its `authorize` entries) calls
`authorize_producer_scope` and `authorize_snapshot_import` before
`import_snapshot`. An unknown, ungranted or archived project or a refused
capability is answered there with the access error and records nothing.
`import_snapshot` itself would record such an attempt as `unknown_project`,
`archived_project` or `scope_denied` (`application/snapshot_import.py` lines
155–164; accepted notes of `import_snapshot`), but only an attempt that passed
the route reaches it. The accepted spec 459ac96c therefore promises in its
notes what its route table prevents.

1. Should a producer's access-refused import attempt be recorded as an import
   result and audited (a missing feature, outside the migration)?

Kept for now (owner 2026-11-06: current service behaviour accepted; technical
decisions delegated): `00_product.md` R0-25, `02_rules.md` A7, A12, A13 and
`flow:import_estimate_snapshot` follow the route. Deferred until designed.

### Q21 — Mixed photo date forms break the photo list

Found 2026-11-18 on Guifré 9 (`b13c5547-…`). `photo.publish` now stores
`photo_date` as naive UTC (`2026-11-09T16:15:12`); the photo published on
2026-11-03 had been stored with its offset (`2026-11-04T00:02:25+01:00`).
`list_progress_photos` sorts by `(photo_date, photo_id)` and raised
`TypeError: can't compare offset-naive and offset-aware datetimes`:
`GET /staff/projects/{id}/photos` answered 500 and the overview returned
`photos: null`, so the client saw no photos. Ponent 13 and Proyecto Demo
Facebook still hold only offset dates and fail the same way on their next
photo. Worked around by rewriting the one old row to naive UTC after a database
backup (`portal.sqlite3.bak-20261118-guifre9-photodate`); recorded as
`photo-date-mixed-offsets` in `platform/manifest/client_portal.json`.

1. Which single stored form does `photo_date` have, and how are existing rows
   brought to it?
2. Must ordering of derived views compare instants rather than stored
   representations (see Q18)?

This is a defect of the running service, not a product decision.

### Q22 — A manual budget section cannot be removed

Found 2026-11-18 on Guifré 9: the manual budget holds seven empty sections
(sort order 101–107, zero amounts) left by an earlier import, next to the real
ones. The surface offers `budget.open_manual`, `budget.put_section` and
`budget.activate`; nothing removes or hides a section or its plan, so the
client sees the zero rows.

1. May staff remove a section plan, or mark a section not client-visible, and
   under which conditions (no allocations, no progress)?

Owner 2026-11-18: add the removal of a section that no allocation or progress
record references. INV-028 protects referenced sections only, so this removal
does not contradict it. To be designed.

### Q23 — The overview does not name a photo's section

Found 2026-11-18 on Guifré 9: photos published with `section_id` keep it
(`GET /staff/projects/{id}/photos`), but the project overview returns
`section_display_name: null` for each of them.

1. Is the section name of a photo part of the overview projection (defect), or
   deliberately left out?

### Q24 — Who paid for the materials

Found 2026-11-18 on Guifré 9: the client paid most materials directly
(1 534,47 €) and the contractor three receipts (58,29 €). The portal knows only
client payments and completed work; the client's material purchases had to be
recorded as a payment, and the work balance then shows them as an unused
advance (−1 199,47 €). Pedreres 35 records materials the same way.

1. Should an expense carry who paid it (client directly, contractor, refund to
   contractor), and the balance distinguish work from materials? Owner
   2026-11-18: a future feature, not a defect.

### Q25 — The client cannot download the estimate

Found 2026-11-18: an accepted snapshot carries only section totals and is not
shown to the viewer; the viewer reads the overview, photos and expense
documents only. The estimate document (PresuPro PDF) is therefore sent outside
the portal (WhatsApp); v1 was shown as a summary image published as a photo.

1. Should the portal show and serve the approved estimate document (lines and
   PDF) per approved version, delivered by the same deliverer as Q11/Q12?
   Owner 2026-11-18: a feature to record.

### Q26 — A mistaken payment cannot be cancelled

Found 2026-11-18 while reviewing what the portal can remove. A registered
`WorkPayment` does not change (M33), `amount` must be positive and the surface
offers only `payment.record` and `payment.list`. A payment recorded by mistake
therefore stays in the payments total, and only a manual database edit removes it.

Owner 2026-11-18: add a cancellation with a reason. A cancelled payment leaves
the totals and stays in the history. To be designed.

1. Who may cancel a payment, and does the client see a cancelled payment?
2. May a payment of an archived project be cancelled? Archived records are
   immutable today (`00_product.md`).

### Q27 — A hidden photo cannot be removed

Found 2026-11-18 while reviewing what the portal can remove. A `ProgressPhoto`
can only be hidden (M35): its record and file stay on the server, even for a
photo published by mistake or showing something it should not. No rule forbids
removal; the operation was never designed, and external binary deletion and
retention are still open in `00_product.md`.

Owner 2026-11-18: add a real removal of a hidden photo, record and file
together. To be designed, before real photos are first delivered to a client.

1. What stays in the audit after the removal?
2. May the same `intake_id` be published again after a removal? The Portal
   Deliverer keeps a publication mark for each delivered photo (case
   `portal-deliverer`), and it must not keep pointing at a removed photo.

### Q28 — Viewer entry is rate limited for all clients at once

Found 2026-11-22 by the security pass on the Portal test stand
(code-factory `tools/portal_zap`, `authz_gaps.py`). A25 identifies a viewer
entry attempt by the client address of the connection, never a forwarded
header. The service runs behind the deployment proxy, so every client arrives
with the proxy's address and shares one bucket: whoever sends
`VIEWER_ENTRY_RATE_LIMIT_ATTEMPTS` wrong codes in a window locks every client
out of entry for that window. The pass did not reach the limit (the malformed
codes broke connections first, fixed in `5175229f`); this is read from A25 and
`transport_guard`, not observed.

1. (a) Keep A25 and limit viewer entry at the proxy by the real client
   address (nginx `limit_req`); the service limit stays as a backstop.
   No spec change. Recommended.
2. (b) Revise A25: trust a forwarded client address only from a configured
   proxy address. A spec change with a new setting.

Owner 2026-11-22: (a). A25 stays; viewer entry is limited at the proxy by the
real client address. An operations change, no spec change.
Applied 2026-11-22 on the production proxy: `limit_req_zone` in
`/etc/nginx/conf.d/portal-viewer-entry-limit.conf` (10 per minute per address,
burst 10, answer 429) on `location = /api/auth/viewer/enter` only; backup
`client-portal.conf.before-entry-limit-20261122`. Checked: 22 attempts gave
11 passed to the service and 11 × 429; the portal answered 200.

### Q29 — Access cannot be given again after it was revoked

Found 2026-11-22 by the same pass. Re-assigning an operator to a project after
the assignment was revoked answers 500: `assign_staff_project` inserts a new
`StaffProjectAssignment`, and the table holds `UNIQUE (staff_id, project_id)`
beside the revoked row (`PersistenceError`). The note refuses only a duplicate
*active* assignment, and A3 makes `revoked` terminal, so the note and the
persistence contract disagree. `grant_viewer_project` follows the same pattern;
not yet checked against its table.

1. (a) Allow it: uniqueness only among active rows, the revoked row stays as
   history. Recommended.
2. (b) Forbid it: answer 409 and require a new operator.

Owner 2026-11-22: (a). A revoked assignment or grant stays as history and a
new one may be given; uniqueness holds only among active rows. To be designed
(persistence contract and the notes of the grant operations).

Found on the stand 2026-11-22 while preparing it: the schema change alone is
not enough. With the grant table rebuilt (uniqueness among active rows) and
the current code, a re-grant answered 201 and the operator still got 404:
`get_staff_assignment` reads one row by staff and project and met the revoked
one first. The design must therefore also say which row the reads return
(`get_staff_assignment`, `get_viewer_grant`, `get_producer_grant`): the active
one, else the latest revoked. Existing databases get the new schema from
code-factory `deploy/migrate_db.py` (#250, a mandatory step of `release.sh`);
its grant-table rebuild is written and tested but registered only in the
release that ships the Q29 code.

### Q30 — A foreign object under the own project path tells that it exists

Found 2026-11-22 by the same pass. An operator of project Alpha who names an
expense or document of project Beta under Alpha's path gets 409
(`ExpenseConflictError`), while an unknown id gets 404. A viewer naming
another project's photo under its own project path gets 422. Both answer
differently from "not found" and so confirm the object exists elsewhere.
Exploiting it needs a UUID, so the risk is low. Proposed: an object that is not
of the path's project is `ScopedNotFoundError`, as an unknown one.

### Q31 — An unmapped exception resets the connection

Found 2026-11-22 by the same pass. `70_router_context.json` declares
`error_policy.default_status: 500` for any exception the mapping does not
name, but the Factory router emitter (`tools/generate_router_draft.py`)
registers handlers only for the mapped exceptions. An unmapped one escapes the
ASGI app, uvicorn resets the connection and the proxy answers 502, also to the
next request on the pooled connection. The design already says the right
thing; this is a Factory emitter change (surface `factory`), not a case
change. The malformed viewer code that showed it is fixed in `5175229f`.

### Q32 — The portal still reads the v1 Registry on the VPS

Found 2026-12-01. Registry moved to the owner's home server as the generated
Registry v2 (case `registry`, Factory `projects/registry`), and the VPS
Registry v1 was imported into it. The portal still reads the VPS Registry v1
on almost every call (A5, A6): a project created in the home Registry is
unknown to the portal, and a project now has to be created in both.

What the home Registry v2 answers differs from what A5, A6, A15, A30 and
M16/M17 rely on:

- one JSON envelope `{"operation", "inputs"}` with the portal's own bearer
  token (Registry R0-26), not REST paths without a token (A6, A30);
- `validate_project_reference` answers `exists`, `active`, `reason`; there
  is no `is_active` and no `status` (A5, M16);
- refusals come in the body with Registry's own codes, not as HTTP 404 (A6);
- the portal's token allows `validate_project_reference`,
  `read_project_context`, `read_project`, `list_rooms`, `list_artifacts`,
  `read_latest_artifact` (Registry A09); there is no `list_projects`, which
  `list_active_projects` (A15) needs for staff project discovery;
- the service API listens only on the home server's loopback.

Owner 2026-12-01, revised the same day: **no tunnel.** The portal stops
reading Registry itself; the agent, through Cabinet Kernel, delivers to the
portal what it needs of a project and its updates, and the portal keeps that
copy (Registry R0-80 "Client Portal's offline projection", R0-88). The
clients' portal then does not depend on the owner's home connection, and
staff discovery (A15) is replaced by the project the owner picks in Cabinet.
The name and the address are delivered too: one client (an investor) has
several objects and must tell them apart, so an alias is not enough. That
makes Kernel a carrier of Registry's personal data, which needs Registry
R0-74 changed and two Kernel leaks closed first (case `cabinet-kernel`,
`TECH_DEBT_DISCLOSURE_20261201.md`). **All of this is technical debt**: until
it is done the portal keeps reading the VPS Registry v1 as today, and a
project that must reach the portal is also created there.

Owner 2026-12-02, **revised again: tunnel.** The decision of 2026-12-01 is
withdrawn. The portal reads the home Registry v2 itself, over the WireGuard
tunnel the home server opens (Registry R0-39), with its own service token
(Registry A09). Kernel carries no Registry personal data, and Registry R0-74
stays as it is. The name and the address reach the portal as Registry's answer
to `read_project_context` under the portal's own token, so an investor's
objects stay distinguishable. When home is unreachable, the portal serves the
last projection it was permitted to keep (Registry R0-39); what that holds and
how old it may be is the portal's design. The portal's Registry contract (A5,
A6, A15, A30, M16, M17) is rewritten against v2 by the differences listed
above. Staff discovery of projects (A15) is dropped: a project to grant is
the one the owner picks in Cabinet, and the portal receives only its
`project_id`, which it validates and reads from Registry. Registry's A09 is
not widened with `list_projects`: the portal on the VPS learns only the
projects it is given, never the catalogue with every address (Registry
privacy matrix P3). Decided 2026-12-02 by the agent on the owner's
instruction to choose the rational answer. Until the tunnel and the rewrite are done, the interim of 2026-12-01 holds:
the portal reads the VPS Registry v1 and a project is created there too.

Before the design starts, completeness of description: the portal's
operations the agent binds (at least `snapshot.publish`, `viewer.create`,
`viewer.grant_project`, `viewer.issue_credential`) are described as ports with their classes in
`platform/manifest/client_portal.json`, as PresuPro's are; the zones to
sections mapping is the agent's (Q9).

### Q33 — Removal in the portal: one design

Owner 2026-12-01: the portal needs a removal function or module, designed
once. The removals asked so far stand apart: a section with nothing
referencing it (Q22), a mistaken payment as a cancellation (Q26), a hidden
photo with its file (Q27); external binary deletion and retention are open
(`00_product.md`). Registry erases a customer and leaves the remaining copies
to the owner to follow (Registry R0-95); the portal holds such copies.

1. Which removals the design covers: Q22, Q26, Q27, and the erasure of a
   client's portal data when Registry erases the customer?
2. One rule for all: what is removed for real, what is only withdrawn from
   the client, and what the audit keeps.
