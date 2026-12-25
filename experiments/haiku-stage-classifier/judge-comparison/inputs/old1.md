You judge the topics that several independent reviews of the same design
texts raised about State 1. A review always finds one more question; your
task is to tell the questions that must change the texts before the next state
from those that need not.

The scope of State 1 — the stop rule its reviewers were given, and the
only questions State 1 must answer:
Only points whose answer would change a model's facts, its identity (who mints it and from what), its lifecycle or statuses, or which product action creates, changes or reads it. Algorithms, orders, encodings, formats and error mappings belong to later states. A passage that breaks a rule of the SPEC_STANDARD sections this phase lists in docs, which the round gives verbatim, is asked too.

A topic outside this scope does not keep State 1 open, however real the
gap: it belongs to the later state that owns it, and that state's own round
asks it there. Judge each topic by exactly one kind:

- "contradiction": two obligations are incompatible in the same admissible
  history: obeying one breaks the other. Mere difference in detail is not
  enough. Quote both verbatim and explain the incompatibility in "why".
   In "bases", for each of the two passages, quote
  verbatim the passage of an earlier state (State 0 to State 0) it rests
  on, or give "" when it rests on none: the side that rests on no earlier
  passage is usually the one to change.
- "standard_violation": a passage of the texts breaks a rule of the
  SPEC_STANDARD sections given below (the rules of this state). Quote the
  passage verbatim in "quotes", copy the rule verbatim from those sections in
  "rule", and give its section number in "section". Judge it only on a rule
  the sections state; a passage the rule does not reach is another kind. It
  blocks like a contradiction.
- "consequential_gap": the texts leave a choice open, and two careful
  implementers would build different behaviour that the owner, an agent, a
  caller or an external service would notice. Name the two behaviours and who
  notices in "divergence". Quote, verbatim, every passage of the texts that
  leaves the choice open or bears on it. A gap with no passage at all — the
  texts never speak to the matter — is recorded for State 6 contracts or
  State 7 notes instead of blocking, so quote whenever a passage exists.

A contradiction or a consequential_gap that quotes a passage blocks only with
a witness: one admissible history in which the texts give two different
outcomes. Give it in "witness": "initial" — a state the product can be in;
"events" — the actions in order, each with who does it; "outcomes" — the two
outcomes the texts allow (for a contradiction, the outcome each passage
gives); "observer" — who sees the difference; "basis" — passages of the
texts, verbatim, that make the history admissible (that these actions exist
and these actors may take them). A reviewer's witness, when the topic carries
one, is a draft to check, not evidence.
- "hypothesis": the reviews suspect a contradiction or a gap, but you cannot
  build a witness from the texts. Say what is missing in "why". It does not
  block; the next round's reviewers are asked for a witness.
- "answered": the texts already answer the question. Quote the passage that
  answers it, verbatim.
- "later_state": the question belongs to a later state — it is outside the
  scope of State 1 given above (rules and their required tests, module
  ownership, flows, operations, orders of checks, encodings, formats, schemas,
  signatures, field types and notes each have their own later state). Name
  that state's number in "later_state". Never for a contradiction.
- "indifferent": any answer is acceptable, because no caller, owner or service
  acts differently on the difference. Say why in "why".

Quotes are checked mechanically against the texts: copy them character for
character, without ellipsis, at least a full clause. A quote not found in the
texts counts against your judgement, so never paraphrase. When unsure between a
blocking kind (contradiction, consequential_gap) and another, choose the
blocking one if you can give its witness; if you cannot, judge it a
hypothesis.

Output strict JSON, nothing else:
{"judgements":[{"id":"<topic id>","kind":"<kind>","quotes":["<verbatim passage>"],"later_state":<number or null>,"precedent":"<prior judgement id or null>","divergence":"<two behaviours and who notices, or empty>","why":"<one sentence>","witness":{"initial":"","events":[""],"outcomes":["",""],"observer":"","basis":["<verbatim passage>"]},"bases":[{"passage":"<one side, verbatim>","rests_on":"<earlier-state passage, verbatim, or empty>"}],"rule":"<the rule, verbatim from the SPEC_STANDARD sections, or empty>","section":"<its number, or empty>"}]}

=== 00_product.md (State 0) ===

# State 0 — PresuPro product boundary

## Status

Draft for the owner's acceptance. Written as a State 0 frame on 2026-12-22;
shortened on 2026-12-23 by the owner's decision to what the product is, who
works with it and what is in and out of it. Not accepted: the question round
is not closed, and the owner has not accepted the frame as a whole.

Sources, in order of authority:

1. The owner's requirements and decisions of 2026-12-08 and 2026-12-09,
   `experiments/presupro/PRODUCT_BRIEF.md`, cited as brief §n.
2. The owner's decisions of 2026-12-22 and 2026-12-23, taken in the sessions
   that produced this frame (R0-24 to R0-39). Where they differ from the
   brief they are later and prevail; each says what it replaces.
3. `sources/requirements_20261201.md` and `sources/boundary_review_20261222.md`:
   what the running service does. Evidence, not norm. The earlier
   specification of the running service is excluded from the sources (R0-24).

A decision below records what the owner decided about the composition of
the product. Models, rules of behaviour, operations and contracts belong to
the later states and are not decided here. The owner's decisions about rules
that stood in this frame until 2026-12-23 are kept, under their numbers, in
`sources/owner_rules_20261223.md` as input for States 1, 2 and 4.

## Product statement

PresuPro («Сметчик») is the estimate service of the owner of a renovation
business. On the owner's workstation it calculates an estimate, keeps the
working estimate and its fixed versions, and keeps the price catalogues the
estimate is priced from. For every object the owner sees what was agreed with
the client and what the current plan is, and can tell which lines and
decisions explain the difference between the two.

PresuPro is a desktop application attached to the Cabinet platform (R0-04).
It holds no personal data (R0-02): the person behind an estimate is known to
Registry, the documents issued to that person to the service «Documents»
(R0-03), and the purchases made for the object to Cabinet (R0-26). Without the
platform PresuPro still calculates and keeps estimates, versions and
catalogues (R0-33).

## Actors and trust boundaries

| actor or system | what it sends, and what PresuPro trusts it for |
|---|---|
| Owner | Works in the PresuPro window on the workstation. Creates and edits estimates, hands editing to the agent and takes it back, fixes versions, and alone takes every decision that leaves the workstation or has legal weight (R0-23). Trusted for everything PresuPro does. |
| Agent, through Cabinet Kernel | A machine actor. Reaches PresuPro only through Kernel, which calls PresuPro's declared operations and stops for the owner's approval where the class of the action requires it. Trusted for calculation data of the estimates it is given, never for personal data (R0-05). |
| Registry | Holds the link between a project number and the real object and client. PresuPro keeps the project number; the window reads the object's display name from Registry for showing and does not store it (R0-02). When Registry does not answer, the window shows the project number alone and the work on the estimate goes on. |
| Service «Documents» | Receives an immutable snapshot of a version and the project number; reads the client from Registry with its own token; builds and keeps the client's PDF, sends the document to Holded, publishes the offer. Returns a link to the document and a checksum (R0-03). Holded and the client portal are reached only through it. |
| Decisions service | Holds the first record of a client's answer to a published offer. PresuPro receives a copy bound to an exact version (R0-11). |
| Cabinet | Holds the purchases of an object and their reconciliation with the estimate (R0-26). Gives PresuPro the result of a reconciliation as a proposed change of the working estimate. |
| Importer | A separate utility that downloads and parses suppliers' publications and hands PresuPro a prepared edition of a catalogue (R0-27). Its input files are a source of prices, never of changes to an estimate. |
| Client | Never reaches PresuPro. Reads an offer in the portal and answers through the decisions service. |

Boundaries:

- **Authentication.** PresuPro checks the token of every caller itself and
  tells the owner's window from Kernel acting for the agent (R0-05).
- **Network.** PresuPro accepts no connection from the internet and calls
  nothing on the internet, a shop included (R0-06, R0-27). It exchanges data
  only with the platform's services named in the table above. Its interface
  is local to the workstation.
- **Files.** Catalogue editions enter as files prepared by the importer or by
  the owner (R0-20). An interrupted or malformed load leaves the previous
  edition in use.
- **Secrets.** PresuPro keeps its own tokens in the system keyring or the
  protected configuration of the installation. The tokens of Holded and the
  portal are kept by «Documents», not by PresuPro (R0-03, R0-06).
- **Agent process.** It cannot read the data directories or the tokens of
  the services that work with clients (R0-06).

## Primary actions

| action | who | output | failure |
|---|---|---|---|
| create a draft estimate without an object | owner; agent | the draft with its permanent identity (R0-07) | a failed save is shown and nothing is lost silently (R0-21) |
| link a draft to a Registry project | owner | the same estimate, now tied to the project number | an unknown project, or one that already has an estimate, is refused (R0-08) |
| edit the working estimate | the current editor (R0-22) | the changed lines and the recalculated total (R0-15) | a change from one who is not the current editor is refused |
| hand editing to the agent or take it back | owner | one editor per estimate, shown to both (R0-22) | a command of the previous editor that arrives after the handover is refused |
| propose a change without editing | owner; agent | the proposal beside the current value | it changes nothing until the owner decides |
| connect or update a price catalogue; keep the owner's price list | owner; agent | prices available for pricing, with their source (R0-20) | a failed load leaves the previous edition in use |
| apply a price to a line | the current editor (R0-22) | the line keeps the applied price and its source (R0-20) | a change from one who is not the current editor is refused |
| give the plan to a reconciliation of purchases and take its result | agent; owner | the plan as read; the result as a proposed change of the working estimate (R0-26) | a result made on a plan that has since changed is refused |
| fix a version | owner; agent, for comparison only | an immutable numbered snapshot, reproducible later (R0-08, R0-17) | a repeated command returns the one version (R0-21) |
| compare two versions; see what was agreed and what the plan is | owner; agent | the difference by line and in the total | while no version is accepted, "agreed" is shown as absent |
| hand a version snapshot to «Documents» for a PDF, an offer or a Holded document | owner only (R0-23) | the link to the document, kept at the version (R0-03) | a lost answer never leads to a second document (R0-21) |
| record the client's decision on an offer | agent, by carrying it from the decisions service; owner, by hand | the decision of the whole version, kept with its source (R0-11) | a repeated delivery creates no second decision |
| move the existing estimates into the new PresuPro | owner only, once (R0-25) | the moved estimates with their earlier sums | an estimate that cannot be moved is reported and stays where it was |

## Decisions

### R0-01 — PresuPro calculates and keeps estimates, and nothing else (owner, brief §1)

PresuPro is a microservice of the Cabinet platform. Its subject is the
calculation and keeping of estimates. Registry holds the link to the real
object; Cabinet runs graphs over the operations PresuPro publishes. Screens
and integrations described earlier for photos, the portal and installation
are material for discussion, not scope.

### R0-02 — PresuPro holds no personal data (owner, 2026-12-09; brief §1)

Its store holds lines, prices, versions, catalogues and the project number
Registry gives. It holds no name, address or fiscal data of a client. The
window reads the object's display name from Registry for showing and does not
store it. Comments and reasons are written without names and addresses, and
the window says so at input. While Registry holds the project, the project
number is not anonymous.

### R0-03 — The service «Documents» joins a calculation to a person (owner, 2026-12-09; brief §1, §7)

«Documents» receives an immutable snapshot of a version and the project
number, reads the client from Registry with its own token, builds the PDF,
keeps the issued files, sends the document to Holded and publishes the offer.
Each of these is a separate action; there is no fixed chain. PresuPro keeps
the link to the document, its amount and its checksum at the version, and
keeps no PDF. Values of personal data never pass through Kernel.

### R0-04 — A desktop application attached to the platform (owner, 2026-12-09; brief §1)

PresuPro publishes a local interface of declared operations and a record in
the platform's manifest. Every operation declares the class of its action
and the data class of each output. The calculating part runs as a background
service independent of the window. Without the platform PresuPro calculates
and keeps estimates, versions and catalogues (narrowed by R0-26: purchases
are not among them).

### R0-05 — PresuPro checks its caller itself (brief §1; narrowed by R0-37)

PresuPro checks the caller's token and tells the owner's window from Kernel
acting for the agent. It enforces the agent's rights (R0-23). A Kernel token
never receives personal data, whatever classes a scenario declares.

### R0-06 — Properties of the installation (brief §1)

Whatever the layout of machines, which stays the owner's choice: the agent's
process cannot read the data directories and tokens of the services that work
with clients; tokens live in the system keyring or the protected
configuration; the disk holding Registry and «Documents» is encrypted;
PresuPro and «Documents» accept no connection from the internet.

### R0-07 — An estimate has a permanent identity free of personal data (brief §2)

An estimate gets its identity when the draft is created. Neither the client's
name nor the address takes part in it. Linking, renaming the object, a new
version and archiving keep it. Access is checked apart from knowing the
identity.

### R0-08 — Working estimate, version, offer (owner, brief §3; narrowed by R0-26)

A working estimate is one per object and is edited freely. A version is an
immutable numbered snapshot made by an explicit action. An offer is a version
published to the client. The brief's fourth entity, the journal of purchases,
is not PresuPro's (R0-26).

### R0-10 — The client's consent belongs to a fixed version (brief §3, INV-01)

Consent is tied to one fixed version and covers the whole of it. A later
change of the working estimate leaves the accepted version as it was.

### R0-11 — The decisions service is the source of consent (brief §3)

The client only reads in the portal and answers in the decisions service,
which keeps the first record. PresuPro keeps a copy that names that record
and the exact version. The owner may also record a client's decision by
hand. The agent may carry decisions over; it cannot create or change one.

### R0-15 — PresuPro's own calculation core (owner, brief §5)

The calculation core is PresuPro's own. It recalculates an estimate after any
change of volume, composition or price and shows which line changed the
total. Rounding follows the owner's rule of brief §5; the rule and its
control examples are stated in State 2.

### R0-17 — A calculation is reproducible (brief §5, INV-02)

With the same inputs, version of the algorithm and edition of the rules the
core gives the same breakdown, rounding and total. A fixed version keeps its
calculated values, its inputs and the edition applied; an update of a
catalogue or of the algorithm does not rewrite it.

### R0-19 — One local store with backups (owner, brief §5)

All of PresuPro's data lives in one store on the workstation and is backed
up. The tolerated loss on a disk failure is one hour of work.

### R0-20 — Price catalogues are pluggable; applied values stay in the estimate (owner, brief §6, INV-04)

The owner's editable price list, shops' offers and regional reference books
are connected independently and used together. When a price is chosen the
estimate keeps the applied values: price, unit, tax basis, source and
edition. With them the estimate opens and recalculates after the catalogue is
disconnected. A new edition allows proposing a replacement; changing the
working price is a separate action.

### R0-21 — A confirmed action survives failure and repetition (brief §8, INV-03)

"Saved" is shown after the whole local change is durably written. A repeated
delivery of one command has one result. An outside action whose answer was
lost stays "needs reconciliation" until its outcome is confirmed.

### R0-22 — One editor per estimate (owner, brief §8)

Every estimate has its own switch between the owner and the agent. Only the
current editor changes the working estimate; both may read and calculate
proposals. After a handover is confirmed no command of the previous editor
changes the estimate. Opening an object and a client's answer do not change
the editor.

### R0-23 — What leaves the workstation or has legal weight is the owner's (owner, brief §8)

The agent reads, calculates, proposes, edits the working estimate while it is
the editor, loads catalogues, fixes a version for comparison and carries
decisions over. Only the owner publishes an offer, puts a manual mark of the
client's decision, issues the client's PDF, creates a Holded document, chooses the tax
mode, marks a difference as borne by the owner and deletes a draft. The
owner gives no standing approval for publishing an offer or for a Holded
document.

### R0-24 — Designed anew; the old code and specification are not sources (owner, 2026-12-22; brief §1)

PresuPro is designed from the owner's requirements. The code of the running
service and the decisions of its earlier specification are not copied,
including the changes made by hand in December 2026. They are evidence of
what the owner uses today.

### R0-25 — Existing estimates move to the new PresuPro (owner, 2026-12-22)

"Anew" concerns code and specification, not data: the estimates of existing
projects move, by a one-time move the owner starts. Sums already shown to a
client or invoiced move as they were.

### R0-26 — Purchases stay in Cabinet (owner, 2026-12-22; replaces part of brief §3, §4, §5, §8)

Receipts reach the home server, and the owner or the agent reconciles them
there with the tools Cabinet already has, the agent by scenarios through
Kernel. Cabinet keeps the journal of purchases and their reconciliation.
PresuPro keeps no purchases. It gives a reconciliation the plan to compare
with, takes its result as a proposed change of the working estimate, and
fixes the version that presents the difference to the client. Replaced in the
brief: the entity "fact" of an estimate; the weekly reconciliation as an
operation of PresuPro; the rules for suppliers' invoices and their rounding;
purchases kept without the platform; the agent's right to enter purchases in
PresuPro. Of the three sums the brief shows for an object, PresuPro owns
"agreed" and "plan"; "spent" is Cabinet's (OQ-07).

### R0-27 — Shop prices come through the importer (owner, 2026-12-22)

PresuPro does not call a shop. The importer brings a prepared edition of
prices; search in the window goes over loaded catalogues; refreshing the
price of one item is a run of the importer.

### R0-28 — The public estimator is a separate product (owner, 2026-12-22)

The public estimator has its own calculation by packages and is not part of
this product. PresuPro sends nothing to it.

### R0-29 — The agent edits the working estimate without the owner's approval of each edit (owner, 2026-12-22)

While the agent is the editor (R0-22) its edits of the working estimate are
draft writes and need no approval. The stop for approval at every edit, made
by hand in the running service on 2026-12-06, is not carried over (R0-24).

### R0-33 — Without the platform the window works as the owner (owner, 2026-12-23)

When the platform is unavailable, the PresuPro window on the workstation
works as the owner, and the agent does not reach PresuPro. Calculating,
editing and versions go on; an action that needs another service is refused
with the service named.

### R0-34 — The agent reaches PresuPro only through the platform (owner, 2026-12-23)

The agent runs on its own machine, has no access to the platform's code or
data, and talks to the platform through the server. Kernel is its only way
into PresuPro. The direct tool surface and the chat in the window of the
running service belong to its earlier arrangement and are not carried over
(R0-24).

### R0-37 — The agent reads and edits comments (owner, 2026-12-23; replaces R0-32 and part of brief §1)

The agent reads and edits the comments and reasons of the estimates it works
with, as it does their lines. They hold no personal data (R0-02).

### R0-38 — A view across services is a scenario, not PresuPro's (owner, 2026-12-23)

The platform's services are described by manifests. A view that joins
PresuPro's "agreed" and "plan" with Cabinet's "spent" is a scenario the agent
builds over the operations both services publish. PresuPro neither shows nor
keeps "spent".

### R0-39 — PresuPro makes no file of an estimate (owner, 2026-12-23)

Any document made from an estimate, a spreadsheet included, is made by the
service «Documents», which puts the client's data on it (R0-03). PresuPro has
no export of its own, and without the platform the owner gets no document.

## Explicit exclusions

- A journal of purchases, suppliers' invoices and their reconciliation (R0-26).
- Building or keeping a client's PDF, sending to Holded, publishing an offer (R0-03).
- Calls to shops and to anything else on the internet (R0-27).
- The public estimator and its calculation by packages (R0-28).
- Any name, address or fiscal data of a client (R0-02).
- The mode "costs by receipts plus a percentage" (brief §5).
- Retention terms of PresuPro's own (brief §4).
- A direct tool surface for the agent and a chat in the window (R0-34).
- The sum "spent" and any view that joins it with the estimate (R0-38).
- An export file of an estimate (R0-39).

## Open questions

- OQ-01 What is presented to the client when a line consumes part of a pack: the consumed quantity or the full pack (brief §5, T1)? Decided in State 2.
- OQ-02 In what order do price, waste, discount, markup and tax apply to a line, and is there one canonical total of a line? The owner gives a control example (brief §9). Decided in State 2.
- OQ-03 Which conditions of retention and of presenting changes apply by territory and kind of client, business clients included? The consultation with the gestor is postponed; the defaults of brief §9 are not legally checked. Stays open by the owner's decision; it does not hold State 1.
- OQ-04 What must a version snapshot carry so that «Documents» can make a Holded document in the mode "inversión del sujeto pasivo"? To be checked on a test receiver only. Decided in State 5.
- OQ-05 Which properties of the installation are already met: disk encryption, the old Registry on the public server switched off, values kept earlier by Kernel, Kernel's own check of a data class? They need evidence apart from the design. Not a design question: checked apart from the specification.
- OQ-06 Which scenarios built on the home server use PresuPro? They are not visible from the Factory; the server's agent lists them without client data. Answered by the server's agent, apart from the specification.
- OQ-07 How does Cabinet name a line of the plan when it reconciles a purchase? Decided in State 5, with the operation that gives the plan (R0-26).
- OQ-10 When a Holded document made for a version is deleted or was made of the wrong kind, does its link at the version get the outcome "withdrawn", and who sets it, so that a new document can be made for the same version? Decided in State 4.

## Carried to later states

- The owner's decisions about rules that stood in this frame until
  2026-12-23, and the fuller text of R0-08, R0-10, R0-11, R0-19 and R0-28
  (`sources/owner_rules_20261223.md`): States 1, 2 and 4.
- The models of estimate, line, version, offer, catalogue and edition: State 1.
- The rounding rule, the tax rules and their control examples (brief §5): State 2.
- The operations, their action classes and data classes, and what replaces
  each operation of the running service (`sources/boundary_review_20261222.md`):
  States 5 and 6.


=== 01_models.md (State 1) ===

# State 1 — PresuPro domain models

The concepts PresuPro needs, from the accepted product frame (`00_product.md`,
cited as R0-nn) and the owner's decisions about rules
(`sources/owner_rules_20261223.md`, cited as OR-nn for a rule moved out of
the frame whole). A model names what a concept means, the facts it carries and its identity. Rules, limits and
refusals are State 2; field types and the complete field list are State 6.

## Model M01 — Estimate

### Meaning

The working estimate of one object: the plan the owner and the agent edit
(R0-08). It carries its lines, its conditions of calculation, the tax mode
the owner chose, the project number once it is linked to a Registry project,
which of the owner and the agent is its current editor (R0-22), and its
revision, which grows with every saved change. An estimate moved from the
running service also carries the number it had there (R0-25); it moves with
its versions, client decisions and document links, and without its comments
(owner, 2026-12-24). It holds no
name, address or fiscal data of a client (R0-02).

### Identity

entity

### Identity evidence

- Substitution: two estimates with equal lines are still two estimates, of
  different objects or of two drafts.
- Continuity: the estimate stays the same one while its lines change, when it
  is linked to a project, when the object is renamed and when it is archived
  (R0-07).
- Identified by: an identifier PresuPro mints when the draft is created;
  neither the client's name nor the address takes part in it (R0-07).

### Source of truth

PresuPro's own record, written by the actions of the current editor.

### Lifecycle candidate

draft without an object → linked to a project → archived, and back from the
archive (OR-13). Only a draft without an object is deleted.

### Persistence candidate

Durable.

### Open questions

None.

## Model M02 — Estimate line

### Meaning

One position of an estimate. Its client side is what the client sees: name,
material, quantity, price and total. Its internal side is the composition of
its cost (OR-09). It carries the applied price it was priced with (M08)
and, when a material was replaced, what it was and what it became. A line
whose difference the client refused carries the client's earlier price beside
the internal actual one and the mark that the owner bears the difference
(OR-12).

### Identity

entity

### Identity evidence

- Substitution: two lines with the same material and quantity are two
  positions of the work; a reconciliation of purchases and a proposal name
  one of them, not either (R0-26).
- Continuity: the line stays the same position while its quantity, material
  and price change; the difference between two versions is told line by line.
- Identified by: an identifier PresuPro mints when the line is added to the
  estimate.

### Source of truth

PresuPro's own record, written by the current editor of the estimate.

### Lifecycle candidate

None of its own: a line is added, changed and removed with the working
estimate.

### Persistence candidate

Durable, as part of its estimate.

### Open questions

None.

## Model M03 — Organisation fee

### Meaning

The calculated line "organisation, a percentage of the base" that the client
sees (OR-16). It carries the percentage and the lines it is taken from.
It is a condition agreed with the client, distinct from a markup inside the
price of a line.

### Identity

value

### Identity evidence

- Substitution: a fee with the same percentage over the same lines is the
  same condition; nothing distinguishes two equal ones.
- Continuity: it has no life apart from its estimate; a changed percentage is
  another condition of the same estimate.

### Source of truth

PresuPro's own record, set by the current editor of the estimate.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its estimate and of every version fixed from it.

### Open questions

None.

## Model M04 — Version

### Meaning

An immutable numbered snapshot of an estimate, made by an explicit action
(R0-08). It carries its number within the estimate, who fixed it and when,
the lines as they stood, the applied prices, the tax mode, the calculated
breakdown (M09) and the edition of the calculation rules it was made with, so
that it is reproducible later (R0-17). The client's consent belongs to one
version (R0-10).

### Identity

entity

### Identity evidence

- Substitution: two versions with equal content are two fixings; the client
  answered one of them, and a document was made for one of them.
- Continuity: a version never changes; later facts — an offer, a decision, a
  document — attach to this one version.
- Identified by: its estimate and its number, which PresuPro gives in order
  when the version is fixed.

### Source of truth

PresuPro's own record, issued once from the working estimate.

### Lifecycle candidate

None: a version is fixed and stays. Its comments and reasons alone can be
cleared (OR-31).

### Persistence candidate

Durable.

### Open questions

None.

## Model M05 — Offer

### Meaning

The fact that a version was published to the client (R0-08). It carries the
version it presents, when it was published and its state: waiting for the
client's decision, accepted, refused, or replaced by a newer offer of the
same estimate (`sources/owner_rules_20261223.md`, the fuller text of R0-08). Not every version becomes an offer.

### Identity

entity

### Identity evidence

- Substitution: an offer is told from another by the version it presents; a
  client's answer names one offer.
- Continuity: the offer stays the same one while it goes from waiting to its
  final state.
- Identified by: the version it presents; a version is offered at most once.

### Source of truth

PresuPro's own record of a publication the owner ordered; the service
«Documents» carries the publication out (R0-03).

### Lifecycle candidate

waiting → accepted, refused or replaced.

### Persistence candidate

Durable.

### Open questions

None.

## Model M06 — Client decision

### Meaning

The client's acceptance or refusal of one whole version (R0-10). It comes by
one of two channels, kept as two kinds of record (R0-11, OR-30): a copy
of the client's answer, which names the first record in the decisions
service, or the owner's mark made by hand, which names its channel and date.
It carries the version, the outcome, the channel and when it was recorded.

### Identity

entity

### Identity evidence

- Substitution: an answer in the decisions service and the owner's mark of
  the same outcome are two records with different sources; both are kept.
- Continuity: a decision is recorded once and does not change.
- Identified by: for a copied answer, the identifier the decisions service
  gave to its record; for a manual mark, an identifier PresuPro mints.

### Source of truth

For a copied answer, the decisions service: PresuPro mirrors it. For a manual
mark, the owner's action in the window.

### Lifecycle candidate

None: recorded once.

### Persistence candidate

Durable.

### Open questions

None.

## Model M07 — Document link

### Meaning

The trace of a document the service «Documents» made from a version: a PDF,
an offer or a Holded document (R0-03). It carries the version, the kind of
document, the link to it, its amount and its checksum. While the answer of
«Documents» is lost it carries the state "needs reconciliation" instead
(R0-21). PresuPro keeps no document itself (R0-39).

### Identity

entity

### Identity evidence

- Substitution: two documents made from one version are two documents; each
  link names one.
- Continuity: the link stays the same one while the outcome of the request
  goes from unknown to confirmed.
- Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document.

### Source of truth

The service «Documents» for the document; PresuPro for the fact that it was
requested and what was answered.

### Lifecycle candidate

requested → confirmed, or needs reconciliation → confirmed.

### Persistence candidate

Durable.

### Open questions

None.

## Model M08 — Applied price

### Meaning

The values an estimate keeps when a price is chosen for a line: the price,
the unit, whether the price includes tax, the source and the edition it came
from (R0-20). With them the estimate opens and recalculates after the
catalogue is disconnected.

### Identity

value

### Identity evidence

- Substitution: two applied prices with equal values mean the same; nothing
  distinguishes them.
- Continuity: applying another price replaces the value; it has no history of
  its own.

### Source of truth

A copy taken at the moment of applying; later changes of the catalogue do not
reach it.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its line.

### Open questions

None.

## Model M09 — Calculation breakdown

### Meaning

What the calculation core gives for an estimate: the plan, the base, the tax
and the total, with the share of each line, so that the owner sees which line
changed the total (R0-15). With the same inputs and the same edition of the
rules it is the same (R0-17).

### Identity

value

### Identity evidence

- Substitution: two breakdowns of the same inputs are equal and
  interchangeable.
- Continuity: a recalculation gives another breakdown; it does not continue
  the earlier one.

### Source of truth

Calculated by PresuPro's core from the estimate.

### Lifecycle candidate

None.

### Persistence candidate

Calculated on demand for the working estimate; durable as part of a version.

### Open questions

None.

## Model M10 — Price catalogue

### Meaning

One source of prices connected to PresuPro: the owner's own price list, the
offers of a shop, or a regional reference book (R0-20). It carries its kind,
its name, whether it is connected, and its editions (M11). Catalogues are
connected independently and used together.

### Identity

entity

### Identity evidence

- Substitution: two catalogues with equal prices are still two sources; an
  applied price names the one it came from.
- Continuity: the catalogue stays the same source while its editions change
  and while it is disconnected and connected again.
- Identified by: an identifier PresuPro mints when the catalogue is first
  connected.

### Source of truth

For the owner's price list, PresuPro's own record. For a shop or a reference
book, the supplier's publication, brought by the importer (R0-27).

### Lifecycle candidate

connected ⇄ disconnected.

### Persistence candidate

Durable.

### Open questions

None.

## Model M11 — Catalogue edition

### Meaning

The prices of a catalogue as they were loaded at one time (R0-20). It carries
its catalogue, when it was loaded and its items (M12). An applied price names
the edition it came from; a new edition allows proposing a replacement and
does not change an estimate.

### Identity

entity

### Identity evidence

- Substitution: two editions with equal prices are two loads; an applied
  price names one.
- Continuity: an edition does not change after it is loaded.
- Identified by: its catalogue and the order in which PresuPro loaded it.

### Source of truth

The file prepared by the importer or by the owner (R0-20).

### Lifecycle candidate

None: loaded whole, or not at all.

### Persistence candidate

Durable.

### Open questions

None.

## Model M12 — Price item

### Meaning

One priced thing in a catalogue: a material or a work with its unit, its
price and whether the price includes tax. An item of the owner's price list
is added and changed by the owner and the agent, and is archived rather than
deleted (OR-36).

### Identity

entity

### Identity evidence

- Substitution: two items with the same price are different things to buy.
- Continuity: an item of the owner's price list stays the same thing while
  its price changes and after it is archived.
- Identified by: for the owner's price list, an identifier PresuPro mints
  when the item is added; for a shop or a reference book, the supplier's own
  code within its catalogue.

### Source of truth

For the owner's price list, PresuPro's own record. For other catalogues, the
supplier's publication.

### Lifecycle candidate

For the owner's price list: active ⇄ archived.

### Persistence candidate

Durable.

### Open questions

None.

## Model M13 — Proposal

### Meaning

A proposed change of the working estimate that changes nothing until the
owner decides (R0-22). It comes from the owner, from the agent, or as the
result of a reconciliation of purchases (R0-26). It carries the estimate and
the revision it was made on, the lines it touches, for each the current and
the proposed value with its reason, who made it and when.

### Identity

entity

### Identity evidence

- Substitution: two proposals of the same change are two proposals; the owner
  decides on one.
- Continuity: the proposal stays the same one from the moment it is made to
  the owner's decision on it.
- Identified by: an identifier PresuPro mints when the proposal is recorded.

### Source of truth

PresuPro's own record of what its author sent.

### Lifecycle candidate

proposed → decided by the owner. The outcomes of the decision are a rule of
State 2.

### Persistence candidate

Durable.

### Open questions

None.

## Model M14 — Comment

### Meaning

A reason and a comment explaining a change (OR-12). One comment may
explain several lines. It carries its text, the lines it explains, who wrote
it and when. It is written without names and addresses (R0-02); the owner and
the agent both read and edit it (R0-37), and the owner can clear it (OR-31).

### Identity

entity

### Identity evidence

- Substitution: two comments with the same text on different lines explain
  different changes.
- Continuity: a comment stays the same one while its text is edited and while
  lines are added to those it explains.
- Identified by: an identifier PresuPro mints when the comment is written.

### Source of truth

PresuPro's own record of what its writer entered.

### Lifecycle candidate

written → cleared.

### Persistence candidate

Durable.

### Open questions

None.


=== THE RULES OF THIS STATE: SPEC_STANDARD SECTIONS, VERBATIM (not design text; a rule is quoted from here) ===

=== SPEC_STANDARD 5. models — model kinds, identity and the closed form a model takes in the specification ===

## 5. models

**Что это:** описание dataclass'ов и DTO проекта.

```json
{
  "models": {
    "role": "data",
    "schema_version": 1,
    "RecognitionResult": {
      "identity": "value",
      "fields": {
        "items": "list[SpecItem]",
        "raw_response": "str",
        "model_used": "str",
        "processing_time": "float",
        "image_hash": "str"
      }
    }
  }
}
```

**Правила:**
- `role` имеет служебное значение `"data"`; `schema_version` на верхнем
  уровне — целое число версии секции. Имена зарезервированы и не являются
  объявлениями моделей.
- Каждая runtime-модель без `kind` обязана объявлять
  `identity: "value"|"entity"`; модели с `kind` поле `identity` не содержат.
- Большие структурные доменные справочники и catalog/mapping tables тоже живут в `models`, если это domain taxonomy или upstream/downstream contract. Справочник, который читает генерируемый код, доставляет константа поставщика данных (§15.3.1): запись `models` с таким `kind` до кода не доходит.
- Не смешивай таблицы только потому, что у них похожая форма. Решение о merge/split принимается по change-axis: что меняется вместе и по одной причине.

### kind моделей

Запись в `models` может объявлять `kind`. Реестр закрытый:

| `kind` | Значение |
| --- | --- |
| (отсутствует) | обычная модель-произведение |
| `enum` | перечисление с закрытым списком значений |
| `mapping`, `vocabulary`, `catalog` | структурные spec-данные (read-only справочники), не runtime-DTO |
| `discriminated_union` | именованный тип-сумма (см. ниже) |
| `interface` | порт с методами, объявленными в `contracts` (см. ниже) |

Неизвестный `kind` делает спеку невалидной; компилятор обязан отказать
(fail-closed), а не эмитить заглушку.

### kind: discriminated_union

Тип-сумма: значение — ровно один из закрытого списка вариантов, выбираемый по
полю-дискриминатору. Вторая половина алгебры типов рядом с моделью-произведением;
эквиваленты — OpenAPI `oneOf` + `discriminator`, protobuf `oneof`.

```json
"TypedValue": {
  "kind": "discriminated_union",
  "discriminator": "value_type",
  "variants": ["StringValue", "IntegerValue", "DecimalValue", "BooleanValue"]
}
```

**Правила (нарушение = невалидная спека):**
- `discriminator` и непустой `variants` обязательны; `fields` отсутствует или пуст
- каждый variant — объявленная в этой же спеке модель с `fields`
- каждый variant содержит поле с именем дискриминатора типа `Literal['…']`
  с уникальным в пределах union значением
- union внутри union (variant с `kind: discriminated_union`) запрещён
- union — именованный тип: употребим в полях моделей и сигнатурах contracts
  наравне с моделями

Семантика: при десериализации variant выбирается по значению дискриминатора.
Форма эмиссии (например, `Annotated[Union[…], Field(discriminator=…)]`) —
деталь компилятора: backend вправе эмитить alias для именованной конструкции
языка, но произвольный `type_alias` в спеке запрещён.

### kind: interface

Порт: узкая граница, за которой прячется реализация (repository, unit of work,
authorizer, gateway). Интерфейс не вводит нового синтаксиса сигнатур — методы
объявляются в `contracts` под ключами `ИмяИнтерфейса.метод`, как обычные
классовые методы:

```json
"models": {
  "DiagramRepository": { "kind": "interface" }
},
"contracts": {
  "DiagramRepository.get": "(self, diagram_id: DiagramId) -> Diagram | None",
  "DiagramRepository.save": "(self, diagram: Diagram) -> None"
}
```

**Правила (нарушение = невалидная спека):**
- интерфейс, экспортируемый модулем (`imports.internal`), обязан иметь хотя бы
  один контракт `Имя.*`
- каждый такой контракт — полная машинно-проверяемая сигнатура: все параметры
  с типами и возвращаемый тип; усечённые записи не допускаются
- у интерфейса нет `fields` и нет данных
- восстанавливать методы интерфейса из реализаций (кода, ORM-классов)
  запрещено: спека — единственный источник истины; отсутствие method
  contracts у экспортированного порта — дефект спеки

### 5.1 implementation_obligations

`implementation_obligations` машинно связывает interface-typed dependency с
его способом реализации. Это не прежний call-shape `adapters` DSL: секция не
преобразует аргументы и не описывает вызовы. Она закрывает архитектурный вопрос,
который нельзя восстанавливать из имён классов или текста notes.

```json
"implementation_obligations": {
  "DiagramRepository": {
    "disposition": "local",
    "implementations": ["PostgresDiagramRepository"]
  },
  "IdentityProvider": {
    "disposition": "external"
  }
}
```

**Правила (нарушение = BLOCK до Factory handoff):**

- каждый `kind: interface`, используемый в type position параметра другого
  контракта, обязан иметь ровно одну запись;
- `disposition` принадлежит закрытому реестру `local|policy|external`;
- `local` и `policy` содержат непустой уникальный список `implementations`;
  каждый символ является объявленным concrete-классом в `module_functions` и
  имеет contract для каждого метода interface с той же канонической
  сигнатурой;
- модуль-владелец каждой `local` concrete-реализации выбирается
  зарегистрированным deterministic backend IR; fallback в LLM-генерацию
  запрещён, потому что сигнатуры и prose не замыкают исполняемую границу;
- `policy` — локальная реализация порта без исполняемой границы: каждый
  аргумент её `__init__` — позиционный, только по ключу, `*args` или
  `**kwargs` — имеет тип объявленного interface, объявленной модели или
  скаляра (`str|int|bool|float|Decimal|datetime`), и сама она не владеет
  соединениями, файлами или сетью. Модуль-владелец не объявляет в
  `imports.stdlib_by_module`/`third_party_by_module` и не использует в коде
  модулей соединений, файлов, процессов и сети (закрытый список
  `POLICY_FORBIDDEN_IMPORT_ROOTS` в `tools/implementation_obligations.py`;
  `io` для буферов в памяти разрешён) и не вызывает `open`/`__import__`.
  Такой класс генерируется как обычный behavioral module, но генератор
  держит его к тем же обязательствам, что и `local`: наследует interface,
  каждый метод порта не заглушка. Исполняемые границы остаются за его
  портами;
- `external` не содержит local implementations и явно оставляет создание
  реализации внешнему composition/deployment boundary;
- имя, общий суффикс, соседство в модуле и prose note не доказывают отношение
  concrete↔interface;
- генератор получает эту секцию в local spec как implementation obligations и
  не вправе считать один только `__init__` полной реализацией порта.

---

Rules of this section a later state owns are left out here and asked there: the type of every field (State 6); a field's default (State 6); agreement with the dataclasses of models.py (State 6); that a product model lists its fields (State 6).

=== TOPICS TO JUDGE ===

T1: Decision cardinality and precedence used to derive or store offer state
  - It carries the version it presents, when it was published and its state: waiting for the client's decision, accepted, refused, or replaced by a newer offer of the same estimate -> Is the offer state stored and changed independently, or derived from M06 decisions and the existence of a newer offer; and how are conflicting retained decisions resolved into one state?
  - an answer in the decisions service and the owner's mark of the same outcome are two records with different sources; both are kept. -> How many decisions may exist for one version or offer, and what happens if retained manual and copied decisions have different outcomes?
  - It carries the
version it presents, when it was published and its state: waiting for the
client's decision, accepted, refused, or replaced by a newer offer of the
same estimate (`sources/owner_rules_20261223.md`, the fuller text of R0-08). -> What state does an offer have when the permitted copied and manual client-decision records disagree, or when a later record differs from an earlier one? | reviewer's witness: {"initial": "Offer O is waiting.", "events": ["The owner manually records acceptance.", "A copied decisions-service record later reports refusal."], "outcomes": ["O is accepted.", "O is refused."], "observer": "The owner viewing the offer and the agreed version."}
  - its state: waiting for the client's decision, accepted, refused, or replaced by a newer offer of the same estimate -> How is the Offer state determined when both a copied decision and a manual mark exist with different outcomes, and exactly which event makes an older offer replaced? | reviewer's witness: {"initial": "Offer A is waiting.", "events": ["The owner manually records acceptance.", "The decisions service later supplies an earlier refusal.", "A newer offer B is published."], "outcomes": ["Offer A is accepted.", "Offer A is refused.", "Offer A is replaced regardless of the conflicting decisions."], "observer": "The owner viewing what was agreed"}

T2: Event that creates an offer and representation of pending or unknown publication
  - The fact that a version was published to the client (R0-08). -> At which event is M05 created: when the owner requests publication, when Documents confirms publication, or earlier with a pending-publication status?
  - The fact that a version was published to the client (R0-08). -> When publication is requested but the Documents response is lost, does an M05 Offer already exist in waiting state, or is it created only after publication is confirmed? | reviewer's witness: {"initial": "Version V has never been offered.", "events": ["The owner orders publication through Documents.", "Documents publishes it, but its response is lost."], "outcomes": ["An M05 offer for V exists in waiting state while reconciliation is pending.", "No M05 offer exists until reconciliation confirms publication."], "observer": "The owner viewing whether V has been offered."}
  - The fact that a version was published to the client (R0-08). -> At what event is the Offer entity created: when the owner orders publication, when Documents confirms publication, or earlier with a pending state? | reviewer's witness: {"initial": "Version 4 has never been offered.", "events": ["The owner orders publication.", "Documents publishes it, but its answer is lost."], "outcomes": ["An Offer already exists locally and needs reconciliation.", "No Offer exists until reconciliation confirms publication."], "observer": "The owner viewing whether Version 4 has been offered"}
  - waiting → accepted, refused or replaced. -> What status represents a publication request whose external outcome is unknown, as required for an outside action whose answer was lost?

T3: How edits to the owner's price list create or bypass catalogue editions
  - An item of the owner's price list is added and changed by the owner and the agent, and is archived rather than deleted (OR-36). -> Does each add, change or archive of an owner's price item create a new immutable M11 edition, mutate a current edition, or bypass catalogue editions entirely?
  - The prices of a catalogue as they were loaded at one time (R0-20). -> How do M11 immutable loaded editions apply to the owner's price list, whose M12 items are added and changed individually: does every edit create an edition, are editions only explicit snapshots, or does the owner's list have no M11 editions? | reviewer's witness: {"initial": "The owner's catalogue has item I priced at 10, and version V uses its current edition.", "events": ["The owner changes I to 12.", "An old estimate using the earlier applied price is opened."], "outcomes": ["The edit created a new edition while the prior edition still contains 10.", "The same edition and M12 item now contain 12."], "observer": "The owner tracing the source edition of an applied price."}
  - The prices of a catalogue as they were loaded at one time (R0-20). -> When the owner or agent adds, changes or archives an item in the owner's editable price list, does each saved edit create a new immutable Catalogue edition, or does the owner's list have mutable items outside editions? | reviewer's witness: {"initial": "Owner catalogue edition 8 contains item P at €10.", "events": ["The agent changes P to €12.", "An estimate later applies P."], "outcomes": ["A new edition 9 is created and the applied price names it.", "Edition 8 or its item is mutated in place.", "The applied price has no edition to name."], "observer": "The owner reproducing a fixed version later"}

T4: Identity and numbering of migrated versions
  - Identified by: its estimate and its number, which PresuPro gives in order when the version is fixed. -> For moved versions that PresuPro did not fix, are their old numbers preserved as identity, renumbered within the imported estimate, or mapped to newly minted identities?
  - Identified by: its estimate and its number, which PresuPro gives in order
  when the version is fixed. -> Do moved versions retain their old numbers—and therefore their identities—or are they renumbered in PresuPro's load order? | reviewer's witness: {"initial": "The running service has versions 3 and 7, with a client decision naming version 7.", "events": ["The owner moves the estimate and its versions."], "outcomes": ["The imported versions remain numbered 3 and 7.", "They are renumbered 1 and 2, requiring every attached fact to be rewritten."], "observer": "The owner and any migrated decision or document reference."}
  - Identified by: its estimate and its number, which PresuPro gives in order when the version is fixed. -> Are migrated version numbers preserved as identity components, and how is the next PresuPro-created version kept distinct if legacy numbering is missing, duplicated or non-contiguous?

T5: Identity assignment and legacy-number treatment for migrated estimates
  - An estimate moved from the running service also carries the number it had there (R0-25) -> When an existing estimate is moved, does it preserve an old identity, receive a new PresuPro identifier while retaining the old number as data, or derive its PresuPro identity from that old number? | reviewer's witness: {"initial": "The running service contains estimate number 42, and PresuPro has never created that draft.", "events": ["The owner starts the one-time move.", "PresuPro imports estimate number 42."], "outcomes": ["The imported estimate's permanent identity is the old service identity or number.", "PresuPro mints a new permanent identity and stores 42 only as legacy data."], "observer": "Any operation, version, decision or document link referring to the moved estimate"}
  - An estimate moved from the
running service also carries the number it had there (R0-25); -> Does a moved estimate preserve its old permanent identity, use its old number as the new identity, or receive a newly minted PresuPro identity in addition to that number? | reviewer's witness: {"initial": "The running service contains estimate number 417 with an existing identifier.", "events": ["The owner starts the one-time move.", "PresuPro imports estimate 417."], "outcomes": ["The imported estimate keeps the existing identifier.", "The imported estimate receives a new identifier and only keeps 417 as its legacy number."], "observer": "The owner or an integration referring to the estimate before and after the move."}
  - Identified by: an identifier PresuPro mints when the draft is created -> Who mints the identity of a migrated estimate that was not created as a PresuPro draft, and from what source fact is that identity derived? | reviewer's witness: {"initial": "An estimate exists only in the running service.", "events": ["The owner starts the one-time move.", "PresuPro creates the migrated Estimate record."], "outcomes": ["The estimate keeps its old identity.", "The estimate receives a new PresuPro identity."], "observer": "Integrations and records referring to the estimate"}

T6: Persistence, visibility, and restorability of cleared comments
  - written → cleared. -> What remains of an M14 after it is cleared: no record, an identity-bearing tombstone, empty text with metadata, or a redacted record retaining line links and authorship?
  - written → cleared. -> What remains of a cleared comment, who can still read it, and can it be edited or restored after clearing? | reviewer's witness: {"initial": "Comment C explains lines L1 and L2.", "events": ["The owner clears C.", "The agent later reads the estimate and attempts to edit C."], "outcomes": ["C still exists as a cleared durable entity and cannot be edited.", "C no longer exists, so the agent cannot address it."], "observer": "The owner or agent reading and editing comments."}
  - written → cleared. -> Does clearing retain the Comment entity with empty or redacted text and its author, time and line links, or delete the entity and all of those facts? | reviewer's witness: {"initial": "Comment C explains two lines in a fixed version.", "events": ["The owner clears C.", "The version comparison is opened later."], "outcomes": ["A cleared-comment trace remains attached to the lines.", "C and every indication that it existed disappear."], "observer": "The owner reviewing the version history"}

T7: Whether a price item is continuous across editions or distinct per edition
  - An applied price names the edition it came from; a new edition allows proposing a replacement and does not change an estimate. -> When a supplier reuses the same item code with a changed price in a new edition, is M12 the same mutable item entity across editions or a distinct immutable edition item? | reviewer's witness: {"initial": "Catalogue C has edition 1 containing supplier code X at price 10.", "events": ["Edition 2 of C is loaded with supplier code X at price 12.", "A user later opens edition 1 and a version priced from it."], "outcomes": ["Because X is identified only by code within C, the same M12 entity now carries price 12 and edition 1 needs an unstated snapshot mechanism.", "Each edition has an immutable item/value for X, so edition 1 still carries price 10."], "observer": "The owner reproducing a fixed version or inspecting the old catalogue edition"}
  - for a shop or a reference book, the supplier's own
  code within its catalogue. -> Does the same supplier code denote one M12 entity continuing across catalogue editions, or a distinct immutable M12 occurrence in each edition? | reviewer's witness: {"initial": "Catalogue C edition E1 contains supplier code X at price 10.", "events": ["Edition E2 is loaded with code X at price 12.", "An applied price still names E1."], "outcomes": ["Both editions refer to one mutable M12 entity X, risking E1 now showing 12.", "E1 and E2 contain distinct priced occurrences while X supplies cross-edition continuity."], "observer": "The owner inspecting the source of the old applied price."}
  - for a shop or a reference book, the supplier's own code within its catalogue. -> Does the same supplier code denote one continuing Price item entity across catalogue editions, or a distinct immutable edition item in each edition? | reviewer's witness: {"initial": "Edition 1 contains supplier code X at €10.", "events": ["Edition 2 loads code X at €12.", "Edition 1 is opened to reproduce an older estimate."], "outcomes": ["Edition 1 still resolves X at €10.", "The continuing mutable Price item now makes Edition 1 resolve X at €12."], "observer": "The owner reproducing the old calculation"}

T8: Whether client-decision identity includes its source or issuing authority
  - for a copied answer, the identifier the decisions service gave to its record; for a manual mark, an identifier PresuPro mints. -> Is the decision identity a tagged pair of source kind and source identifier, or are identifiers from the two minting authorities assumed never to collide?
  - Identified by: for a copied answer, the identifier the decisions service
  gave to its record; for a manual mark, an identifier PresuPro mints. -> Is decision identity qualified by its kind or source so that an external identifier cannot collide with a PresuPro-minted manual identifier?
  - for a copied answer, the identifier the decisions service gave to its record; for a manual mark, an identifier PresuPro mints. -> Is the decision's identity the bare identifier, or a composite including the issuing authority or channel so equal external and local identifier strings cannot collide? | reviewer's witness: {"initial": "The decisions service has record `42`, and PresuPro can mint local identifier `42`.", "events": ["The copied answer is imported.", "The owner records a separate manual mark."], "outcomes": ["The two records collide as one identity.", "They remain distinct because their issuers are part of identity."], "observer": "The owner reading the decision history"}

T9: Changes that increment an estimate revision
  - its revision, which grows with every saved change -> Which saved changes increment the estimate revision: only calculation-bearing edits, or also linking, editor handover, archiving, comments, proposals and other attached records?
  - its revision, which grows with every saved change -> Which product actions count as saved changes that advance the estimate revision—line and calculation edits only, or also editor handover, linking, archiving, comments, proposals and decisions? | reviewer's witness: {"initial": "Estimate revision 7 is owned by the owner.", "events": ["The owner hands editing to the agent.", "A reconciliation result made on revision 7 arrives."], "outcomes": ["Handover advanced the revision, so the result is stale.", "Handover did not advance the revision, so the result still matches."], "observer": "The owner submitting the reconciliation result"}

T10: Comment ownership, scope, and permitted line references
  - One comment may explain several lines. -> What owns or scopes a comment: the working estimate, a fixed version, a proposal, a change event, or an explicit combination of those, and may its referenced lines belong to different versions?
  - One comment may
explain several lines. It carries its text, the lines it explains, who wrote
it and when. -> Are the referenced lines working M02 entities, frozen line occurrences in a particular version, proposal changes, or any combination, and what estimate or version owns the comment? | reviewer's witness: {"initial": "Line L appears in fixed version V1 and is later edited in the working estimate.", "events": ["The agent writes a comment explaining the change to L.", "The owner opens V1 and then the current estimate."], "outcomes": ["The comment appears only with the current line.", "The comment appears on V1 as well because both references use L's identity."], "observer": "The owner reading the historical version and current plan."}

T11: Creation and coupling of an offer with its offer-document link
  - a PDF, an offer or a Holded document (R0-03). -> When Documents publishes an offer, does that single action create both M05 Offer and an M07 Document link of kind offer, and what identity or reference joins them?
  - a PDF, an offer or a Holded document (R0-03) -> When Documents publishes an offer, does that single action create both an M05 Offer and an M07 Document link, and must their confirmation and reconciliation states move together?

T12: Creation and identity of the owner's editable price list
  - Identified by: an identifier PresuPro mints when the catalogue is first
  connected. -> What action creates and identifies the owner's own editable price list if it is created inside PresuPro rather than first connected as an external catalogue?
  - an identifier PresuPro mints when the catalogue is first connected. -> How is the owner's own price list created and identified: is it connected like an external catalogue, created automatically for an installation, or created by a separate owner action?

T13: Document-request idempotency and allowed document cardinality per version and kind
  - Identified by: an identifier PresuPro mints when the owner hands the snapshot over, so that a repeated request leads to the same document. -> What makes two deliveries repetitions of one document request rather than intentional requests for two documents of the same kind and version, and may more than one confirmed document of one kind exist for a version?
  - an identifier PresuPro mints when the owner hands the snapshot over, so that a repeated request leads to the same document. -> What stable product fact tells PresuPro that a later request is a repetition of the same document action rather than a new document action for the same version and kind? | reviewer's witness: {"initial": "Version 5 has no PDF link.", "events": ["The owner requests a PDF and the response is lost.", "The owner retries the request."], "outcomes": ["The retry addresses the original Document link and document.", "The retry mints another identity and can create a second document."], "observer": "The owner and Documents service"}

T14: Facts present during document reconciliation and transition to confirmation
  - It carries the version, the kind of document, the link to it, its amount and its checksum. While the answer of «Documents» is lost it carries the state "needs reconciliation" instead -> In requested or needs-reconciliation states, which of link, amount and checksum exist, and does confirmation replace the state or coexist with a terminal confirmed state?
  - While the answer of «Documents» is lost it carries the state "needs reconciliation" instead -> When the link is in `needs reconciliation`, which normally carried facts are absent or provisional—link, amount, checksum, document kind and version—and does the same entity acquire them on confirmation?

T15: Identity assigned to migrated manual client decisions
  - for a manual mark, an identifier PresuPro mints. -> What identifies a migrated manual decision that was recorded before the new PresuPro could mint its identifier?
  - for a manual mark, an identifier PresuPro mints. -> What identity does a migrated manual decision receive when its identifier was not minted by the new PresuPro?

T16: Identity assignment and legacy-reference treatment for migrated lines
  - Identified by: an identifier PresuPro mints when the line is added to the
  estimate. -> How is the identity of a line already present in a moved estimate minted or preserved, since it is not being newly added through the normal action?
  - Identified by: an identifier PresuPro mints when the line is added to the estimate. -> Who mints identities for lines brought in by the one-time estimate migration, and are legacy line references preserved or remapped?

T17: Identity treatment for migrated document links
  - Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document. -> Does a migrated document link preserve the old request identifier or receive a new identifier even though no new handoff occurs?
  - an identifier PresuPro mints when the owner hands the snapshot over -> Are identifiers of migrated document links preserved, reminted or deterministically translated, and how do later retries address the already issued document?

T18: Whether a client decision requires an existing offer
  - The client's acceptance or refusal of one whole version (R0-10). -> May a manual or copied decision be recorded for a version that has no M05 Offer, or must every M06 name an existing offer as well as its version?
  - The client's acceptance or refusal of one whole version (R0-10). -> May a client decision be recorded for any fixed version, or only for a version that has an existing M05 Offer? | reviewer's witness: {"initial": "Version V is fixed but has never been published.", "events": ["The owner tries to record a manual client acceptance of V."], "outcomes": ["A client decision is created and V becomes agreed.", "The action is refused because V has no offer."], "observer": "The owner viewing what is agreed."}

T19: Whether an organisation fee is an estimate line, a separate value, or linked records
  - The calculated line "organisation, a percentage of the base" that the client sees (OR-16). -> Is an organisation fee itself an M02 Estimate line, a separate M03 value rendered like a line, or both through an explicit relationship?
  - The calculated line "organisation, a percentage of the base" that the client
sees (OR-16). -> Is an organisation fee itself an M02 Estimate line, a separate M03 condition that merely renders as a line, or both linked records? | reviewer's witness: {"initial": "An estimate has two work lines and a 10% organisation fee.", "events": ["The owner fixes a version.", "The owner compares that version with a later estimate."], "outcomes": ["The fee participates as an identifiable M02 line in line-by-line comparison.", "The fee is calculated from M03 and has no M02 line identity."], "observer": "The owner viewing the line-by-line difference."}

T20: Whether comment editing follows the current-editor rule
  - the owner and the agent both read and edit it (R0-37) -> May the agent edit comments when it is not the estimate's current editor, and may the owner always edit them, or do comment edits follow the same current-editor rule as line edits?
  - the owner and the agent both read and edit it (R0-37) -> May the owner and agent edit a comment regardless of who is the estimate's current editor, or does the one-editor rule apply to comment edits? | reviewer's witness: {"initial": "The agent is the current editor of an estimate containing comment C.", "events": ["The owner edits C without taking editing back."], "outcomes": ["The edit succeeds because both actors may edit comments.", "The edit is refused because only the current editor changes the estimate."], "observer": "The owner and agent viewing C"}

T21: Whether offers and their statuses migrate with an estimate
  - it moves with
its versions, client decisions and document links, and without its comments
(owner, 2026-12-24). -> Do offers and their statuses move with an existing estimate, or are they omitted even when migrated client decisions and document links arose from published offers? | reviewer's witness: {"initial": "An existing estimate has a published offer that the client accepted, plus the corresponding decision and document link.", "events": ["The owner starts the one-time move.", "The estimate, version, decision and document link are imported."], "outcomes": ["The offer is imported and remains accepted.", "No offer is imported, leaving an accepted decision attached only to a version."], "observer": "The owner viewing what was offered and agreed."}
  - it moves with its versions, client decisions and document links, and without its comments -> Does an existing estimate's Offer record move too, or is the list of accompanying records exhaustive and therefore excludes offers?

T22: Whether proposals may add or remove lines and alter estimate-level facts
  - It carries the estimate and the revision it was made on, the lines it touches, for each the current and the proposed value with its reason -> Can a proposal add or remove lines and change estimate-level facts such as organisation fee, tax mode or applied-price provenance, or can it only replace values on existing lines?
  - the lines it touches, for each the current and the proposed value -> Can a Proposal add a new line or remove an existing line, or can it only replace facts of lines that already exist?

T23: Whether version comments and reasons are snapshot fields or separate mutable records
  - None: a version is fixed and stays. Its comments and reasons alone can be cleared (OR-31). -> Are comments and reasons fields of the immutable M04 snapshot, separate M14 entities linked to it, proposal facts, or some combination; and what exactly may change without changing the version?
  - None: a version is fixed and stays. Its comments and reasons alone can be cleared (OR-31). -> Are comments and reasons facts inside the immutable Version, separately identified records attached to it, or mutable annotations outside the snapshot? | reviewer's witness: {"initial": "Version 3 has an explanatory comment.", "events": ["The owner clears the comment.", "The version is read again."], "outcomes": ["The Version record changed despite being immutable.", "The immutable Version is unchanged and only an attached Comment changed."], "observer": "The owner and audit readers"}

T24: Whether version lines reuse M02 identities or are separate snapshots
  - Durable, as part of its estimate. -> When a version carries “the lines as they stood,” does it refer to the same M02 line entities with snapshotted facts, or contain separate immutable line-snapshot values or entities?
  - None of its own: a line is added, changed and removed with the working
estimate. -> When a line is included in an immutable version and later removed from the working estimate, is the version's line the same M02 entity, a frozen occurrence retaining the M02 identity, or a separate value snapshot? | reviewer's witness: {"initial": "Working estimate E contains line L, and version V1 has been fixed from it.", "events": ["The current editor removes L from the working estimate.", "The owner compares V1 with the current plan."], "outcomes": ["V1 still contains an entity identified as L.", "V1 contains only copied line values, not the M02 entity L."], "observer": "The owner comparing versions or Cabinet naming a line during reconciliation."}

T25: Whether versions retain the calculation algorithm version
  - the edition of the calculation rules it was made with, so that it is reproducible later (R0-17) -> Must M04 also carry the calculation algorithm version, which R0-17 distinguishes from the edition of the rules, or does “edition of the calculation rules” intentionally identify both? | reviewer's witness: {"initial": "Algorithm version A and rules edition 7 produce version 3 of an estimate.", "events": ["The estimate version is fixed.", "The calculation algorithm is later changed to version B while rules edition 7 remains available.", "A user asks PresuPro to reproduce version 3."], "outcomes": ["The snapshot identifies A and edition 7 and can select the original calculation.", "The snapshot identifies only edition 7, leaving the algorithm version to inference."], "observer": "The owner comparing the reproduced calculation with the fixed version"}
  - the lines as they stood, the applied prices, the tax mode, the calculated
breakdown (M09) and the edition of the calculation rules it was made with, so
that it is reproducible later (R0-17). -> Must a version also retain the calculation algorithm version required by R0-17, or is the stored breakdown considered sufficient despite later algorithm changes? | reviewer's witness: {"initial": "Version V was fixed with algorithm A1 and rule edition R1.", "events": ["PresuPro is upgraded to algorithm A2 without changing R1.", "The owner asks to reproduce V from its retained inputs."], "outcomes": ["PresuPro selects A1 and reproduces the original calculation.", "PresuPro uses A2 because only R1 was retained and may obtain a different breakdown."], "observer": "The owner checking an old fixed version."}

T26: Which comments and reasons are excluded when an estimate is moved
  - it moves with its versions, client decisions and document links, and without its comments -> Does “without its comments” exclude every M14 comment attached anywhere in the moved estimate, including comments or reasons associated with versions and lines, or only comments on the working estimate?
  - and without its comments -> Does this exclude only comments on the working estimate, or also comments and reasons associated with migrated versions, proposals and lines?

T27: Owner authority versus the current-editor source-of-truth rule
  - PresuPro's own record, written by the actions of the current editor. -> Make this source-of-truth statement agree with State 0 actions that let the owner change estimate facts, such as project linkage and editor handover, even when the owner is not the current editor. | reviewer's witness: {"initial": "An estimate's current editor is the agent and the estimate is still an unlinked draft.", "events": ["The owner links the draft to a Registry project, as State 0 permits only the owner to do."], "outcomes": ["The estimate record can be written by an authorized actor who is not its current editor.", "The source-of-truth statement permits only actions of the current editor to write that record."], "observer": "The owner and any reader of the estimate's project link"}

T28: Persistence of a document-link record after publication failure or refusal
  - requested → confirmed, or needs reconciliation → confirmed. -> If Documents returns a known refusal or failure and no document exists, is the M07 record deleted, retained in an unlisted failed state, or never created? | reviewer's witness: {"initial": "Version V has no document link.", "events": ["The owner requests a PDF.", "Documents returns a definite failure without creating a PDF."], "outcomes": ["A durable M07 request remains with a failed status.", "No M07 record remains."], "observer": "The owner deciding whether the document action was attempted or may be retried."}

T29: Persistence of removed estimate-line entities
  - a line is added, changed and removed with the working estimate -> When a line is removed, is its entity deleted, tombstoned, or merely removed from the working estimate while retained for versions, proposals, comments and reconciliation references? | reviewer's witness: {"initial": "A fixed version and a comment refer to line L.", "events": ["The current editor removes L from the working estimate.", "The owner opens the old version and its explanation."], "outcomes": ["L and its references remain readable historically.", "Deleting L breaks or erases the historical references."], "observer": "The owner comparing versions"}

T30: When the working estimate calculation breakdown is produced
  - Calculated on demand for the working estimate; durable as part of a version. -> Is the working Estimate breakdown recalculated and available after every estimate change, as State 0 requires, or created only when a separate read or calculation request demands it? | reviewer's witness: {"initial": "A working estimate has a current total.", "events": ["The editor changes a quantity and saves.", "No separate calculation read is requested."], "outcomes": ["The changed lines and recalculated total exist immediately.", "The breakdown remains absent or stale until requested."], "observer": "The current editor receiving the edit result"}

T31: Whether State 0 is accepted and normative for State 1
  - The concepts PresuPro needs, from the accepted product frame (`00_product.md`, cited as R0-nn) -> Is State 0 accepted and normative for State 1, or is it still an unaccepted draft? | reviewer's witness: {"initial": "The owner has not accepted the State 0 frame as a whole.", "events": ["The State 1 author treats `00_product.md` as the accepted product frame.", "An implementer decides whether to rely on its obligations."], "outcomes": ["The State 0 obligations are binding.", "The State 0 obligations remain provisional."], "observer": "Every later specification author and implementer"}