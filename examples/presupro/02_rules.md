# State 2 — PresuPro rules and decisions

Draft. R0 refers to the frame including the full texts in owner_rules_20261223.md, OR to that source, § to the marked brief. The examples below exercise decisions. A model reference identifies a subject and does not ratify an author's inference. Open questions block closure.

## Accepted decision A1 — Access to the owner's data

### Normative rules

1. PresuPro checks every caller's token itself. Neither window state, scenario declarations nor knowledge of an identity grants access. Distinguish the owner's window from Kernel acting for the agent. Refuse unauthorized reads and writes for the exact estimate and its records even with valid identifiers. The agent works only through Kernel on assigned work. Enforce the owner-only restrictions below even when the agent edits. Kernel pauses for owner approval on the exact inputs of state changes, external and destructive actions. Approval does not confer the owner's role. Preparations awaiting the owner are shown as such. No standing approval for publication or Holded (R0-04–07, R0-23, R0-34, §8).
2. Keep the interface local. No internet connections in either direction, including shops. Use only the platform counterparts of the frame. Without the platform the local window works as owner, the agent has no access, local estimates, calculations, versions and catalogues continue, and an action needing an unavailable service is refused naming it. Registry display failure leaves the project number visible and work continues (R0-27, R0-33).
3. Store no client name, address or fiscal details. Only the window reads the display name from Registry for display without saving it. The project number remains identifying while Registry links it. No personal values pass to Kernel. Comments and reasons carry no names or addresses, with a reminder at entry. The agent reads them and edits them as it does lines (R0-02, R0-37).
4. Own tokens stay in the system keyring or protected installation configuration. Holded and portal tokens belong to «Documents». Installation isolation of the agent from service data and tokens, encryption of the Registry and «Documents» disk and exclusion of internet callers there are external obligations (R0-06). Only installation inspection can establish them, as PresuPro cannot observe host permissions or those services' disks.

### Formal invariants

- INV-05: Access control binds each read and change to the authorized actor and exact subject independently of the caller's claims.
- INV-06: Client data separation keeps personal values out of the store and Kernel outputs.

### Required tests

- INV-05: an invalid token, an agent naming another unassigned estimate and an agent editor requesting an owner action all fail without disclosing protected data or changing the target. An authorized read succeeds.
- INV-06: after Registry display and document issue, neither saved data nor Kernel results contain client details or the display name. The agent can still read a nonpersonal comment on its assigned estimate.

### Consequence

The owner can continue local work during a platform outage.

## Accepted decision A2 — Estimate and editor

### Normative rules

1. Owner or agent creates an unlinked draft and becomes its first editor (§8). Keep unfinished work across closing, restart and switching objects. Only the owner links the draft to a known Registry project, refusing an unknown project. Linking starts versioning. There can be several estimates for one project, one per part, with zones grouping lines only. The owner can archive a linked estimate with history intact and restore it to linked. Refuse direct deletion except by the owner of an unlinked draft (R0-07–08, OR-13, OR-41, §3).
2. Each entity keeps its State 1 identity throughout its life. The estimate's permanent identity is independent of personal details and survives linking, object renaming, fixing and archiving. Address a line within its estimate by identity. M04 and M14 are values within their holders, without separate mutation, identity or history. M09 remains an entity identified by the original decision record.
3. Only the owner hands editing to the agent or takes it back. Show the confirmed editor to both parties. Offer to save unsaved input or stay editing before transfer. Each confirmed transfer changes the persistent assignment number once. Only indicate control after confirmation with the state at transfer. Opening an object and recording an answer leave control unchanged. An answer leaves the working revision unchanged (R0-22, §8).
4. A working edit, including price application, requires the current editor, assignment and revision of the whole estimate together at the change. Advance the revision on edit. No per-edit approval for agent draft writes. A competing write either completes in full before transfer or fails as a write after it. Refuse stale assignments even if the actor returns. Refuse stale revisions even on a different line (§8, R0-29).
5. Both can read, calculate and propose. Show proposed values beside current ones. Only the owner decides. Explicit application in owner editing mode changes waiting to applied. Rejection deletes the proposal without history (OR-48). For reconciliation either can give Cabinet the plan as read and receive a proposal. Refuse a result on a changed plan. Keep no purchases and neither keep nor show spent (R0-26, R0-38).

### Formal invariants

- INV-07: Estimate lifecycle preserves the identity and history of linked work and bars its deletion.
- INV-08: Editorial control owns atomic exclusion of edits outside the current assignment and revision of each estimate.
- INV-09: Proposal handling leaves the plan untouched until authorized application and excludes stale reconciliation results.

### Required tests

- INV-07: link a reopened draft twice by one command, archive, refuse deletion and restore. One original identity and its history remain alongside a second estimate of the project.
- INV-08: race two writes at one revision and observe at most one success. Race a write against handover in both orders. After agent–owner–agent and restart the first assignment still fails. Another estimate keeps its editor and revision.
- INV-09: an unchanged plan receives a proposal only. Reject it and find no proposal history. Apply another explicitly as owner and see the new value. Return a result after changing the plan and observe refusal.

### Consequence

The owner can review a suggestion without surrendering the current plan.

## Accepted decision A3 — Lines and explanations

### Normative rules

1. Show changes in name, material, quantity, unit, ready client price, separate visible discount and total as client differences. Waste and markup are already in the price. Keep material, labour and delivery costs internally. Internal changes alone are not presented to the client. Replacement changes material and price on the same line, retaining comments and showing before and after. Removal ends the working line permanently. Adding it again creates another line. Existing versions keep their copies (OR-09, OR-42, OR-46, OR-52, OR-54).
2. A change can have a reason and a comment shared by several lines. The agent carries over a given reason and leaves an unknown reason open. The owner adds and renames reason categories. Seed with «забытая работа или доставка», «ошибка количества», «материал недоступен или заменён», «другое» (OR-12, OR-49, §4).
3. When the client refuses a difference, keep the last agreement. Only the owner marks the difference as borne with its reason. Preserve the earlier client price and internal actual price on the line. Carry the earlier terms for disputed positions into the next version. Show the sum borne for the object (OR-12, §4).
4. PresuPro sets no retention term. The owner reviews erasure in Registry and «Documents». The estimate remains for analysis with lines, prices, sums, versions, borne amounts and categories. Consent retains version, date and channel. Only the owner can clear comment and reason text, reaching the working estimate and every fixed version. This takes precedence over snapshot text preservation. External erasure completion depends on expiry of the last affected «Documents» backup, outside PresuPro's visibility (OR-14, OR-31, §4).

### Formal invariants

- INV-10: Line history distinguishes replacement from removal and separates client differences from internal costs.
- INV-11: Text clearing removes explanation text throughout the estimate without rewriting financial facts or categories.

### Required tests

- INV-10: replace material on a commented line and observe one identity with both values and its comment. Change cost only and observe no client change. Remove and add again and find the old identity only in earlier snapshots.
- INV-11: clear a shared explanation including a borne reason across working and fixed copies. Text disappears, categories, prices, lines and totals remain. An agent's attempt fails.

### Consequence

The owner can explain a refusal and retain its financial effect after clearing text.

## Accepted decision A4 — Reproducible calculation

### Normative rules

1. Recalculate on volume, composition or price change, identifying the line responsible for a changed total. Preserve full decimal precision of quantities and unit prices across storage. Convert a shop price including IVA to its base at full precision. For an undiscounted line round quantity times the net unit price to cents. Use half up at every specified rounding (§5, R0-15).
2. At most one separate client organisation line per estimate. Keep its percentage and list of base lines as client conditions. Apply the percentage to the sum of those rounded lines and round once to cents. Use the estimate, never receipts. Include the fee in the tax base. Compute IVA once per rate on its aggregate base and round to cents. Total equals base plus IVA (OR-16, OR-53, §5).
3. Only the owner changes mode and marks. Default 21 %. For 10 % require both owner marks for private own dwelling use and a house older than two years. Count each ordinary line wholly as material or work. Split mixed work into two lines. Exclude marked client purchases from the base. Show materials as a share of the base against 40 %, using client material prices by default. When crossing above the threshold in reduced mode show 21 % on the whole job and the client difference before fixing. The owner decides. Do not verify facts, stages or previous invoices (§5, OR-18, OR-55).
4. For «inversión del sujeto pasivo» require the owner's marks for an entrepreneur or professional and urbanisation, construction or rehabilitation under direct contract. Charge no IVA, suppress the indicator and preserve the mode for documents. Consent rules stand.
5. The owner changes numbers. Only software updates change calculation order. Keep the applied rules edition and algorithm version on the snapshot without a separate history of rule sets (OR-44, R0-17).

### Formal invariants

- INV-02: Calculation reproduces line breakdown, tax per rate, rounding and total for identical inputs and algorithm and rules editions.
- INV-12: Tax selection reserves mode and marks to the owner and preserves the fixed mode across later changes.

### Required tests

- INV-02: before and after reopening, two net lines of €0.03 at 21 % give €0.01 IVA. On €1,000 net, 5 % organisation gives €50, base €1,050, IVA €220.50 and total €1,270.50. At €7.35 per 100, consumption of 30 costs €2.205 before rounding, independent of the billing choice.
- INV-12: at €10,000 base in marked 10 % mode, €3,000 materials gives €1,000 tax. At €4,200 show €2,100 and +€1,100 before fixing. In marked reverse charge show €10,000 total without indicator. Refuse agent switching. Owner switching to 21 % gives €12,100 while the fixed total stays €10,000.

### Consequence

The owner sees threshold effects before committing a version.

## Accepted decision A5 — Applied prices and catalogues

### Normative rules

1. Owner and agent can connect and load independent shop, regional and own catalogues together. Search loaded sources. Only the importer fetches and parses supplier publications, including refresh of one item. Connecting makes prices available, disconnecting removes that source from use. A malformed or interrupted load leaves the prior edition in use. Keep supplier observations within their edition (R0-20, R0-27, §6).
2. The current editor applies a price as a separate edit. Preserve price, currency, unit, base quantity, IVA information, source and edition. A manual price carries «введено вручную» without catalogue or edition. An own price refers to the item and its change date, with no common edition. An update may propose replacement only (OR-47, OR-51).
3. Owner and agent can add and change own items individually and load the catalogue. Matching owner code updates the same item. A missing or unknown code adds a new item. Failed save shows failure and keeps the previous item. Only the owner changes offered to archived and back. Never delete an item or offer an archived one for a new line (OR-36, OR-43, OR-45).
4. Only the owner writes the public edition to a chosen file. Show failure without a partial file. PresuPro sends nothing to the public estimator (R0-28).

### Formal invariants

- INV-04: Applied pricing preserves the values chosen independently of catalogue availability or later changes.
- INV-13: Catalogue maintenance protects the previous usable edition on load failure and keeps archived items out of new selection.

### Required tests

- INV-04: disconnect a €12.10 gross pack source at 21 % and recalculate two packs at €24.20 gross. A new €13.20 edition proposes €26.40 without changing €24.20. Editing an own item preserves the applied price and original date.
- INV-13: interrupt an update and find previous prices. Load a matching code and observe one updated item. Owner archive removes it from selection while retaining history. Agent restoration fails and owner restoration returns it to selection.

### Consequence

The estimate can be reopened and repriced independently of the supplier.

## Accepted decision A6 — Versions, publication and agreement

### Normative rules

1. An explicit fixing by owner or by agent for comparison issues a numbered snapshot of the linked estimate. Edits spend no numbers. History shows number, date, sum and note. Keep lines, applied values, explanations, inputs, mode and marks, fee conditions, calculated amounts and applied editions as fixed. Only A3 text clearing changes snapshot contents. Correct errors by a new version. Archiving an individual version leaves other numbers intact (§3–4, R0-08, R0-17).
2. Both actors can compare versions by line and total, see agreed versus plan, and see agreed absent before any acceptance. Show unconfirmed amount and waiting duration from publication. New client terms reach the client only through a new offer covering the whole version. Local edits and fixing do not publish or cancel an offer.
3. Owner publication through «Documents» opens waiting and simultaneously replaces the previous offer of that estimate from waiting, accepted or refused. Another estimate is unaffected. Waiting has no timeout and does not block work. A client's answer or owner mark takes waiting to accepted or refused. Neither viewing, access, PDF receipt, silence nor a small difference grants consent. Until new acceptance the last agreement stands despite replacement, waiting or refusal (R0-08, R0-10–11, §3).
4. The decisions service holds the first answer and checks current client access to the project. Its access key and evidence of the snapshot shown stay under external control, beyond local verification. The agent can transfer a copy only with its source record identity and exact version. Refuse missing bindings. Never create or alter an answer for the agent, duplicate a delivered answer or apply an old answer to a new offer.
5. The owner records either outcome separately with channel (telephone, WhatsApp, in person) and decision date. Only the owner withdraws an erroneous mark. In force becomes withdrawn, no longer counts and remains visible with withdrawal time (OR-30, OR-50).

### Formal invariants

- INV-01: Agreement binds consent to exactly one entire fixed version and preserves prior agreement until superseding acceptance in the ordinary publication cycle.
- INV-14: Version custody preserves the financial snapshot despite changes to work, sources or calculation.
- INV-15: Decision recording keeps one copy per source decision and keeps withdrawn marks visible without force.

### Required tests

- INV-01: accept version 1, edit and publish version 2. Offer 1 becomes replaced. During silence and after refusal of 2 the agreed amount remains that of 1. Acceptance of 3 changes the whole agreement. Another estimate stays untouched.
- INV-14: fix, make several edits, change source prices and update calculation. The earlier inputs, edition, breakdown and totals remain unchanged and edits have spent no numbers.
- INV-15: deliver the same answer twice and find one copy on its version. Refuse missing source identity. Withdraw a separate mistaken mark and see its original outcome and withdrawal time without effective consent from it.

### Consequence

The owner can continue changing the plan while a client considers a fixed offer.

## Accepted decision A7 — Outside actions

### Normative rules

1. Only the owner hands a fixed snapshot and project number to «Documents» for separate actions of PDF issue, offer publication or Holded creation. No automatic chain. That service joins client details, keeps files and reaches the portal and Holded. PresuPro makes no estimate file, including spreadsheets. At the exact version retain the returned link, amount and checksum (R0-03, R0-39, §7).
2. Show the unconfirmed difference before Holded creation. Refuse handover for a version without acceptance. Show the options to obtain confirmation, use an accepted version or record actual acceptance manually. Preview does not create a document.
3. An outside action awaiting an answer ends in confirmation or refusal. Loss of the answer puts it in «needs reconciliation» until its actual outcome is established. No duplicate creation on repeat, restart or editor transfer (R0-21). M11's «sent» and «refused» are model labels for these situations.

### Formal invariants

- INV-16: Document handover excludes unaccepted Holded versions and protects uncertain outcomes against duplicate issue.

### Required tests

- INV-16: after nine waiting days refuse Holded and show all three options. Following a valid manual acceptance lose the response, repeat and restart. Observe one creation, uncertainty until reconciliation and the confirmed link, amount and checksum on the original version.

### Consequence

The owner can distinguish an uncertain issue from a confirmed refusal.

## Accepted decision A8 — Durable results and recovery

### Normative rules

1. Keep one local SQLite store on the workstation. Show saved only for a durable complete change. Show save failures. Interruption leaves the previous or complete new revision. One command delivered repeatedly has one result, including fixing, handover and external action. Preserve that guarantee across restart (R0-19, R0-21).
2. Back up changes hourly and take a copy at closing. Show failed copies to the owner. Tolerate at most one hour of lost work on disk failure. Keep hourly copies for a day and daily copies for 30 days. Include the owner's list and recover external catalogues by reimport. Monthly test restoration and daily encrypted VPS copy are §5 obligations subject to the network conflict below.
3. Only the owner restores the whole store as of the copy. Refuse unreadable copies without replacing current data. Reconcile outcomes of newer external actions with their receivers before resending (R0-19).

### Formal invariants

- INV-03: Durable change control owns atomic whole revisions and one result per command despite interruption and repetition.
- INV-17: Recovery preserves the live store on unreadable input and prevents blind replay after rollback.

### Required tests

- INV-03: interrupt a save and observe matching quantity, price, total, comment and revision from one state. After acknowledgement see the complete new state. Repeat a fixing and a handover concurrently and after restart and observe one version and one assignment change respectively.
- INV-17: a failed backup is visible. An unreadable restore leaves live data intact. Restore a readable copy predating a confirmed outside creation and observe reconciliation before any resend and no duplicate.

### Consequence

The owner can tell a failed save from a completed one.

## Accepted decision A9 — One-time move

### Normative rules

1. Only the owner starts the move once. Give each moved estimate a new permanent identity and retain its earlier number for lookup. Omit agent aliases and old comments. Bring working state, fixed versions, client decisions, document references and transitional states present at adoption (R0-25, OR-35, OR-40).
2. Preserve amounts shown to clients or invoiced even where current arithmetic differs. Report moved and unmoved estimates with individual reasons. Leave an unmovable original untouched. Repetition moves nothing twice.

### Formal invariants

- INV-18: Migration preserves historical amounts and transfers each source estimate at most once.

### Required tests

- INV-18: move an estimate with an outstanding offer and a historical amount differing from current calculation alongside one unmovable estimate. Repeat and find a single new identity searchable by earlier number, old amount, pending offer, no old comments or aliases, unchanged failed original and reasons for both outcomes.

### Consequence

Earlier financial commitments remain recognizable after adoption.

## Accepted decision A10 — Policy values and security review

### Normative rules

1. Closed alternatives belong to enumerations for actors, action classes, editors, estimate and offer states, proposal and decision outcomes, mark status, document kinds and outcomes, catalogue kinds and availability, line kinds and tax modes.
2. Data-provider policy constants or tables supply rate values and default, material threshold and default basis, required marks, cent step and rounding direction, fee limit, initial category names and backup schedule, retention and loss limits. User edits to prices, categories, percentages and selected modes are business data. Installation-specific protected locations are environment settings supplied through the settings module. External obligations, source precedence and control examples remain design facts.
3. Treat runtime values, including catalogue fields, imported text, search terms and comments, as data. They cannot supply query structure, commands, executable expressions, template directives or instructions authorizing agent tools. Only a deliberately closed vocabulary can select a supported operation. This is the input boundary required by the security review.
4. State 2 remains open until the unresolved guarantees below have decisions.

### Formal invariants

- INV-19: Policy management gives each decided value read by code exactly one authoritative source of the kind specified above.
- INV-20: Input handling preserves the selected operation and its authorization boundary regardless of the supplied data.

### Required tests

- INV-19: trace the offer states, material threshold and protected installation location to one enumeration, one provider constant and one environment setting respectively. Verify that changing a catalogue price leaves policy unchanged.
- INV-20: supply text resembling a query clause, template expression, command and tool instruction in search, imports and comments. Each is treated literally or rejected. No search scope expands, expression runs or additional operation occurs. An authorized choice from the closed list still works.

### Consequence

A catalogue update can change available prices without changing the calculation rules or granting a caller new powers. Unresolved categories prevent entry into State 3.

### Security review

Security review: PERFORMED

- authentication_credential_abuse: UNRESOLVED; references: A1, OQ-220; affected: M01–M16, owner window, Kernel, platform callers
- secrets: UNRESOLVED; references: A1, OQ-221; affected: installation, tokens, diagnostics, exported files
- authorization: UNRESOLVED; references: A1, A2, A7, OQ-222; affected: M01–M16, estimate grants and owner actions
- injection_interpreted_input: APPLICABLE; references: A10; affected: M01–M16, search, store, files and agent
- external_callbacks_webhooks: UNRESOLVED; references: A6, A7, OQ-224; affected: M06, M08, M09, M11, Cabinet, Registry, decisions service and «Documents»
- browser_boundary: NOT_APPLICABLE; rationale: the product exposes a local desktop service with no browser client of its own and the client portal belongs to external services
- files_artifacts: UNRESOLVED; references: A5, A8, A9, OQ-225; affected: M01–M16, catalogues, migration, backups and public edition
- concurrency: UNRESOLVED; references: A2, A6, A8, OQ-226; affected: M01–M16, competing changes and retries
- dependencies: UNRESOLVED; references: OQ-227; affected: local runtime and SQLite

## Open question OQ-201 — Line billing and rounding

The first two open questions in the State 0 frame cover partial packs (brief §5, T1) and line calculations (brief §9). Should the client be billed for consumption or full packs? With waste and markup inside the ready price, what discount form, calculation order, rounding and canonical line total apply? What values, units and currency conversions are allowed?

## Open question OQ-202 — Material valuation and fee basis

Which material valuation alternatives are permitted? How do zero base, threshold precision, client purchases in a fee selection, deleted base lines and missing or contradictory source tax facts affect calculation and fixing?

## Open question OQ-203 — Draft lifecycle and project link

May a draft be archived and restored, or a link changed or removed? What happens to dependent records on draft deletion and what can be done while archived?

## Open question OQ-204 — Revision and control

Which changes beyond working edits advance revision? When the agent edits or goes offline, how do owner-only changes, clearing and proposal decisions interact with control?

## Open question OQ-205 — Proposal application and retention

May a proposal be applied partially or after values change? What happens to late writes as suggestions, proposal reasons and retained data after application or text clearing, and references to removed lines?

## Open question OQ-206 — Owner-borne differences

Which refused differences may be marked in part, how is a reason chosen or created, how is the amount computed across estimates, and how are mistakes reversed? What remains visible in comparisons after clearing?

## Open question OQ-207 — Reason categories

May category names coincide and may categories be removed or merged? What do existing explanations show after such changes?

## Open question OQ-208 — Version numbering and archives

Which numbering and reuse rules apply to comparison versions, including later owner publication? Who archives or restores individual versions, how many and with which permitted uses?

## Open question OQ-209 — Publication outcomes

What happens on fresh republication of a version, multiple confirmed publication documents, publication failure or refusal? Which action records remain and when exactly is local publication effective?

## Open question OQ-210 — Agreement precedence

Which concurrent or conflicting source answers and manual marks may coexist and prevail? How are early and late deliveries, marks on unpublished or replaced versions and withdrawal reflected in status, last agreement and Holded eligibility for earlier acceptances?

## Open question OQ-211 — Supplier editions

Who can disconnect and select the active supplier edition? How are out-of-order loads and conflicting content with the same designation handled?

## Open question OQ-212 — Owner codes and price dates

OR-45 requires an owner code but admits missing codes on import. When is a code assigned? What are its uniqueness scope, collision, archive, change, clearing, reuse and old-code rules? Which edits change the price date?

## Open question OQ-213 — Public price list

What defines the public price-list edition and which values are excluded?

## Open question OQ-214 — Legacy records

How are incomplete or inconsistent moved prices, source and edition references, missing publication moments, duplicate document actions and manual decisions identified and treated? Which decisions count as manual, who edits moved work first, and what if an earlier number contains personal data?

## Open question OQ-215 — Time authority and precision

Which authority supplies fixing, publication, withdrawal, item changes, waiting duration and backup time? How are instants represented, with what precision, zone and readings per operation? Distinguish owner-entered dates, original service answer times and migrated facts from fresh local time.

## Open question OQ-216 — Recovery obligations

Who fulfils the encrypted daily VPS copy without PresuPro internet access, and how is the one-hour disk-loss limit met if local copies fail with the disk? Who verifies restoration and prevents cleared text from returning?

## Open question OQ-217 — Personal data in text

How are personal details detected and handled in owner and agent text, other inputs and historical data before storage or disclosure? How are comments and reasons classified?

## Open question OQ-220 — Offline access and credential abuse

Given mandatory local token checks, what proof of owner identity remains valid offline? When does each caller’s access expire, how can access be recovered or revoked, and what protection against guessing, reused credentials and replay is required?

## Open question OQ-221 — Credential exposure

Beyond protected token storage, which guarantees prevent disclosure through source repositories, diagnostics, copies and exports? When must a suspected credential be disabled or replaced?

## Open question OQ-222 — Assignment and approval

What grants or ends the agent’s access to an estimate, including its comments and reasons? When does approval of exact inputs lapse, and what may a caller learn from a retry after access ends?

## Open question OQ-224 — External results

Beyond caller checks and the source and version bindings in A6, what evidence makes each service result trustworthy and current? Which outcomes may change on a replay, conflicting reply or checksum mismatch?

## Open question OQ-225 — File acceptance and access

Which contents, types and size limits apply to each import, move, backup, restore and public edition? Who may select a destination or retrieve each artifact, and what isolation and non-execution guarantees are required?

## Open question OQ-226 — Competing actions and retries

A8 requires one result per command. Should the brief’s R2 example apply to every command, returning the previous result for matching identity and content and reporting conflict for changed content? Which actions must be refused when access changes, publication, marking, clearing, imports, migration or restoration compete?

## Open question OQ-227 — Dependency exposure

What vulnerability severity or exposure requires an update or suspension of the local runtime or SQLite, and who accepts continued use pending a fix?
