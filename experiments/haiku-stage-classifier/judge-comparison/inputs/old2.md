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

Written as a State 0 frame on 2026-12-22;
shortened on 2026-12-23 by the owner's decision to what the product is, who
works with it and what is in and out of it. Accepted by the owner on
2026-12-23, after four question rounds.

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

A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model. PresuPro mints its identifier at the move as
it would for a new one; a moved version keeps the number it had within its
estimate. Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24).

## Model M01 — Estimate

### Meaning

The working estimate of one object: the plan the owner and the agent edit
(R0-08). It carries its lines, its conditions of calculation, the tax mode
the owner chose, the project number once it is linked to a Registry project,
which of the owner and the agent is its current editor (R0-22), and its
revision, which grows with every saved change of its lines or of its
conditions of calculation and names the plan a proposal or a reconciliation
was made on. An estimate moved from the running service also carries the
number it had there, as a reference to find it by (R0-25). It holds no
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

PresuPro's own record. The current editor writes its lines and conditions of
calculation; the owner writes its link to a project, its tax mode, its editor
and its archiving (R0-23).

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
estimate. A removed line is no longer part of the working estimate; the
versions fixed while it was there keep their copies of it (M04).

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
a copy of every line as it stood, each naming the line (M02) it was taken
from, with its applied price and the text of the comments that explained it;
the organisation fee; the tax mode; the calculated breakdown (M09); and the
version of the algorithm and the edition of the calculation rules it was made
with, so that it is reproducible later (R0-17). The client's consent belongs to one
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

None: a version is fixed and stays. The text of comments it copied is the
one part that can be removed from it later, when the owner clears the free
text of the estimate (OR-31).

### Persistence candidate

Durable.

### Open questions

None.

## Model M05 — Offer

### Meaning

The fact that a version was published to the client (R0-08). It is recorded
when the service «Documents» confirms the publication the owner ordered;
until then only the document link of that request exists (M07). It carries
the version it presents, the document link of its publication, when it was
published and its state: waiting for the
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
- Identified by: its channel together with, for a copied answer, the
  identifier the decisions service gave to its record, and for a manual mark,
  an identifier PresuPro mints.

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
document and the state of the request. Once «Documents» has answered it
also carries the link to the document, its amount and its checksum. While
the answer is lost it carries the state "needs reconciliation" and none of
those three (R0-21). PresuPro keeps no document itself (R0-39).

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
from, where its catalogue has editions (R0-20). With them the estimate opens and recalculates after the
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
its name, whether it is connected, and its items (M12). A catalogue of a
shop or a reference book is loaded whole, edition by edition (M11); the
owner's price list has no editions, its items are changed one by one.
Catalogues are connected independently and used together.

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

The prices of a catalogue of a shop or of a reference book as they were
loaded at one time (R0-20). It carries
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
the revision it was made on, who made it and when, and its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. It proposes nothing about the facts of the estimate
only the owner writes.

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

A reason and a comment explaining a change (OR-12). It belongs to one
estimate and explains one or several lines of that estimate. It carries its
text, the lines it explains, who wrote it and when. A version copies the text
of the comments that explained its lines when it is fixed (M04). It is written without names and addresses (R0-02); the owner and
the agent both read and edit it (R0-37). When the owner clears the free
text of an estimate, its comments are deleted, and their text is removed from
its versions (OR-31).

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

None: written, edited, and deleted when the owner clears the free text.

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

T1: Identity rules for records moved into PresuPro
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model. PresuPro mints its identifier at the move as
it would for a new one; a moved version keeps the number it had within its
estimate. -> Does PresuPro mint a new identifier for every moved record, or must each moved model retain its model-specific identity rule, including an offer identified by its version and a copied client decision identified by its channel and the decisions-service identifier? | reviewer's witness: {"initial": "The running service contains an estimate with an offer for version 3 and a copied client decision whose decisions-service identifier is D-17.", "events": ["The owner starts the one-time move.", "PresuPro imports the estimate, version, offer and copied decision."], "outcomes": ["The imported decision is identified by its channel and D-17, and the offer is identified by the imported version.", "PresuPro assigns each imported record a new PresuPro-minted identifier, so the decision and offer no longer use the identities specified by M06 and M05."], "observer": "The owner or agent delivering D-17 again and any operation that reads or deduplicates the imported offer or decision."}
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model. PresuPro mints its identifier at the move as
it would for a new one; -> Does PresuPro mint a new identity only for models whose normal identity is PresuPro-minted, or also replace the model-defined identity of copied client decisions, offers and other records whose identity is derived or externally issued? | reviewer's witness: {"initial": "The old service contains a copied client decision identified by its channel and the decisions service identifier D.", "events": ["The owner starts the one-time move.", "PresuPro imports the copied decision."], "outcomes": ["The imported decision is identified by its channel and D, as M06 requires.", "PresuPro mints a new identifier for the imported decision, as the preamble requires for every moved record."], "observer": "A caller delivering or looking up decision D sees whether it resolves to the moved record."}
  - PresuPro mints its identifier at the move as it would for a new one -> For a moved copied client decision, is its identity newly minted by PresuPro, or is it its channel together with the identifier minted by the decisions service? | reviewer's witness: {"initial": "The running service contains a copied client decision whose decisions-service identifier is D.", "events": ["The owner starts the one-time move.", "PresuPro imports the copied decision."], "outcomes": ["The preamble gives the imported decision a newly minted PresuPro identity.", "M06 gives the imported decision the identity formed from its channel and D."], "observer": "The owner or an integration deduplicating the copied decision or tracing it back to the decisions service."}
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model. PresuPro mints its identifier at the move as
it would for a new one -> Does this identifier rule apply to moved value models such as M08 Applied price, which declares that equal values are indistinguishable and has no identity of its own? | reviewer's witness: {"initial": "Two lines in existing estimates contain applied prices with exactly equal values.", "events": ["The owner starts the one-time move.", "Both lines and their applied prices are imported."], "outcomes": ["The migration rule gives the two applied-price records distinct minted identifiers.", "M08 treats the two equal applied prices as the same value with nothing distinguishing them."], "observer": "Code comparing, deduplicating, or referring to applied prices."}

T2: Relationship between catalogue-level items and edition-level items
  - It carries its kind,
its name, whether it is connected, and its items (M12). A catalogue of a
shop or a reference book is loaded whole, edition by edition (M11); the
owner's price list has no editions, its items are changed one by one. -> For a shop or reference-book catalogue, what are the catalogue's own M12 items relative to the M12 items carried by its M11 editions? | reviewer's witness: {"initial": "A shop catalogue has edition 1 containing A at 10 and B at 20.", "events": ["Edition 2 is loaded containing A at 12 and omitting B.", "The owner searches the connected catalogue for A and B."], "outcomes": ["M10 items mean the current edition, so A is 12 and B is absent.", "M10 items aggregate or independently retain catalogue items, so B may remain and A may coexist at both prices."], "observer": "The owner pricing a line from the catalogue."}
  - It carries its kind,
its name, whether it is connected, and its items (M12). A catalogue of a
shop or a reference book is loaded whole, edition by edition (M11); the
owner's price list has no editions, its items are changed one by one. -> For shop and reference-book catalogues, does M10 directly carry an item collection in addition to the item collections carried by M11 editions, and if so which edition or aggregate those direct items represent? | reviewer's witness: {"initial": "Shop catalogue C has edition 1 containing item A.", "events": ["The importer loads edition 2 in which A has a new price and item B is added.", "The current editor searches C for prices."], "outcomes": ["The search reads edition 2's M11 items; M10 has no separate imported item collection.", "The search reads M10.items, whose relation to editions 1 and 2 must be guessed."], "observer": "The current editor sees which items and prices the catalogue exposes."}
  - It carries its kind,
its name, whether it is connected, and its items (M12). A catalogue of a
shop or a reference book is loaded whole, edition by edition (M11); the
owner's price list has no editions, its items are changed one by one. -> For a shop or reference-book catalogue, are M12 items carried directly by M10 as well as by each M11 edition, or does M10 expose items only through one of its editions? | reviewer's witness: {"initial": "A shop catalogue has edition 1 with one price for item X and edition 2 with a different price for X.", "events": ["Edition 2 is loaded.", "The catalogue's items are read for price search."], "outcomes": ["M10 has its own current items and returns edition 2's value for X.", "M10 has no direct items; the reader must select an M11 edition before reading X."], "observer": "The owner or agent searching the loaded catalogue."}

T3: Scope and historical semantics of clearing estimate free text
  - None: a version is fixed and stays. The text of comments it copied is the
one part that can be removed from it later, when the owner clears the free
text of the estimate (OR-31). -> Is a version truly immutable and left as it was after acceptance, or is copied comment text a mutable/redactable part of the version; if it is redacted, what fact remains to record that the fixed version originally contained it? | reviewer's witness: {"initial": "Version 4 contains copied comment text and is accepted by the client.", "events": ["The owner clears the estimate's free text.", "The owner later opens accepted version 4."], "outcomes": ["Version 4 remains the immutable snapshot that was accepted and still contains the copied text.", "The copied text has been removed from version 4, so the accepted version no longer remains as it was."], "observer": "The owner viewing the accepted version or comparing it with the current plan."}
  - When the owner clears the free
text of an estimate, its comments are deleted, and their text is removed from
its versions (OR-31). -> Does clearing an estimate's free text delete only M14 comments and their version copies, or also other free text belonging to the estimate, especially the reasons stored in M13 proposal changes? | reviewer's witness: {"initial": "Estimate E has comment C, version 2 containing C's copied text, and proposal P containing a free-text reason.", "events": ["The owner clears the free text of E.", "The owner later reads version 2 and proposal P."], "outcomes": ["C and its copied version text are gone, but P's reason remains.", "C, its copied version text and P's reason are all gone as free text of E."], "observer": "The owner or agent reading proposal P sees whether its reason remains."}
  - It carries the estimate and
the revision it was made on, who made it and when, and its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. -> Is each proposal reason an M14 Comment, copied from or linked to one, or a separate fact owned by M13; and is it removed when the owner clears the estimate's free text? | reviewer's witness: {"initial": "An estimate has a durable proposal whose line change includes a textual reason.", "events": ["The owner clears the free text of the estimate.", "The owner later reads the proposal."], "outcomes": ["The proposal's reason is gone because it is a comment or covered by the clearing action.", "The proposal's reason remains because M13 owns it separately and only M14 comments and version copies are removed."], "observer": "The owner reading the proposal after clearing free text."}

T4: Whether copied comment text inside moved versions is retained
  - Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24). -> Does “without their comments” omit only M14 Comment records, or also remove the comment text already copied into moved M04 Versions? | reviewer's witness: {"initial": "An existing estimate has a comment reading “client requested oak” and version 2 copied that text when it was fixed.", "events": ["The owner starts the one-time move.", "The estimate and version 2 are imported without their comments.", "The owner opens version 2."], "outcomes": ["Version 2 still contains “client requested oak” because only M14 records were excluded.", "Version 2 contains no copied comment text because all comment content was excluded."], "observer": "The owner viewing the moved version."}
  - Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24). -> When a moved version contains copied comment text, is that text retained as part of the moved version or removed because the estimate moves without its comments? | reviewer's witness: {"initial": "An existing estimate has a comment C, and fixed version 3 contains the text copied from C.", "events": ["The owner starts the one-time move.", "The estimate, version 3 and their historical data are imported without comments."], "outcomes": ["Version 3 retains C's copied text because versions move as ordinary M04 records.", "Version 3 loses C's copied text because the estimate moves without its comments."], "observer": "The owner reading version 3 after the move sees whether its historical explanation remains."}
  - Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24). -> When comments do not move, does the text already copied into a fixed version move as part of that version, or is that copied text removed during the move too? | reviewer's witness: {"initial": "An existing estimate has a fixed version containing text copied from a comment, and the M14 comment still exists.", "events": ["The owner starts the one-time move.", "The estimate and its version are imported without its comments.", "The owner opens the moved version."], "outcomes": ["The version still shows its historical copied text because the version moved.", "The version no longer shows the text because the estimate moved without comments."], "observer": "The owner reading the historical version."}

T5: Which estimate changes advance its revision
  - its
revision, which grows with every saved change of its lines or of its
conditions of calculation and names the plan a proposal or a reconciliation
was made on. -> Which estimate changes advance the revision: only changes to lines and calculation conditions, or every change that alters the plan used by a proposal or reconciliation, including the tax mode and applied prices? | reviewer's witness: {"initial": "Estimate E is at revision 7 and Cabinet reads it for reconciliation.", "events": ["The owner changes E's tax mode without changing a line or an explicitly named condition of calculation.", "Cabinet returns a reconciliation result naming revision 7."], "outcomes": ["The tax-mode change leaves revision 7 unchanged, so the returned result still names the current revision.", "The tax-mode change advances the revision because it changed the plan, so the result names a stale revision and is refused as required by the State 0 action."], "observer": "The owner applying the reconciliation result."}
  - its
revision, which grows with every saved change of its lines or of its
conditions of calculation and names the plan a proposal or a reconciliation
was made on. -> Which changes advance the estimate revision: only line and calculation-condition changes, or every change that can make the referenced plan stale, including tax-mode changes and other owner-written facts? | reviewer's witness: {"initial": "Estimate E is at revision 7 and has tax mode T1; Cabinet reads revision 7 for reconciliation.", "events": ["The owner changes E's tax mode to T2 without changing a line or calculation condition.", "Cabinet returns a reconciliation result made from revision 7."], "outcomes": ["The revision remains 7, so the result still names the current revision and may be accepted.", "The tax-mode change advances the revision, so the stale reconciliation result is refused."], "observer": "The owner deciding whether to apply the reconciliation sees acceptance or refusal."}
  - its
revision, which grows with every saved change of its lines or of its
conditions of calculation and names the plan a proposal or a reconciliation
was made on -> Does changing the separately named tax mode also advance the revision used to identify the plan for proposals and reconciliations, and which other owner-written estimate facts advance it? | reviewer's witness: {"initial": "A reconciliation was made on revision 7 of an estimate.", "events": ["The owner changes the estimate's tax mode without changing a line or another calculation condition.", "The reconciliation result made on revision 7 is returned."], "outcomes": ["The revision remains 7, so the result still names the current revision.", "The tax-mode change advances the revision, so the result names an older plan."], "observer": "The owner receiving or reviewing the reconciliation proposal."}

T6: Lifecycle of an estimate-line entity after removal
  - A removed line is no longer part of the working estimate; the
versions fixed while it was there keep their copies of it (M04). -> When a line is removed from the working estimate, is the M02 entity deleted, retained as a detached historical entity, or retained with a removed status? | reviewer's witness: {"initial": "A durable proposal names line L, and a fixed version contains a copy naming L as its source line.", "events": ["The current editor removes L from the working estimate.", "Before deciding the proposal, the owner reads it and the fixed version."], "outcomes": ["L was deleted; the proposal and version retain only a dangling or historical identifier.", "L remains as a detached or removed entity that the proposal and version can resolve."], "observer": "The owner reading the proposal or tracing the version's copied line."}
  - A removed line is no longer part of the working estimate; the
versions fixed while it was there keep their copies of it (M04). -> After removal, does the M02 entity continue to exist as an inactive or historical record, or is it deleted so that only version-owned copies and its former identifier remain? | reviewer's witness: {"initial": "Line L belongs to estimate E and version 2 contains a copy naming L.", "events": ["The current editor removes L from E.", "A caller later reads version 2 and follows its source-line reference."], "outcomes": ["L still resolves as a retained historical M02 entity.", "L no longer exists; only the frozen copy and an unresolvable former identifier remain."], "observer": "A version reader or comparison operation sees whether the source line can still be resolved."}

T7: Model kind and identity of frozen version-line copies
  - a copy of every line as it stood, each naming the line (M02) it was taken
from, with its applied price and the text of the comments that explained it; -> What model kind and identity does each frozen line copy have: an embedded value carrying a source-line identifier, a distinct version-line entity, or a historical state of the M02 entity itself? | reviewer's witness: {"initial": "Working line L has quantity 2 and version 1 has been fixed from it.", "events": ["The current editor changes L's quantity to 3.", "A caller reads both version 1 and the working estimate."], "outcomes": ["Version 1 exposes an independent value snapshot naming L and still shows quantity 2.", "Version 1 exposes a historical representation of the M02 entity L, requiring later contracts to invent how that historical identity and state are represented."], "observer": "A contract author or caller reading version lines sees different model identities and references."}
  - Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24). -> Does “their lines” include removed M02 line entities still named by copies in moved versions, and if not, what model entity do those version copies name? | reviewer's witness: {"initial": "A line L was included in version 1 and was later removed from the working estimate.", "events": ["The owner starts the one-time move.", "The working estimate and version 1 are imported."], "outcomes": ["A moved M02 record for L exists, so the version copy still names its source line.", "Only current lines move, so the version copy names no existing M02 record or loses that relation."], "observer": "The owner or comparison code tracing a version line back to its estimate-line identity."}

T8: When a proposed line becomes an identified M02 estimate line
  - its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. -> Is a “line to add” already an M02 Estimate line with a PresuPro-minted identity when the proposal is recorded, or is it unidentified proposed data that becomes an M02 entity only if the owner accepts it? | reviewer's witness: {"initial": "The agent prepares a proposal to add a new line to estimate E.", "events": ["PresuPro records the proposal.", "The owner refuses it."], "outcomes": ["An M02 entity and identifier were created at proposal time and remain despite never having been part of E.", "No M02 entity was created because the proposed data never became a line of E."], "observer": "The owner or an operation reading the refused proposal and the estimate's line identities."}
  - its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. -> Is a proposed line-to-add already an M02 Estimate line with a PresuPro-minted identity, or does M02 come into existence and receive its identity only if the owner accepts the proposal? | reviewer's witness: {"initial": "Estimate E has no line for work W.", "events": ["The agent records proposal P containing a line to add for W.", "The owner refuses P."], "outcomes": ["An M02 entity was minted when P was recorded and now exists despite never joining the estimate.", "No M02 entity was created because identity is minted only when the owner accepts and adds the line."], "observer": "A caller listing or referencing line identities sees whether the refused proposal consumed a permanent M02 identity."}

T9: Whether an applied price from an editionless list must carry an edition
  - the source and the edition it came
from, where its catalogue has editions (R0-20). -> When a price is applied from the owner's editionless price list, must the applied price still carry an edition as R0-20 requires, or must the edition be absent as M08 and M10 imply? | reviewer's witness: {"initial": "The owner's price list contains item A and, according to M10, has no editions.", "events": ["The current editor applies A's price to an estimate line."], "outcomes": ["The applied price carries an edition, as R0-20 says every chosen price does.", "The applied price has no edition because its catalogue has none, as M08 and M10 say."], "observer": "A later recalculation or provenance view sees whether an edition is available."}

T10: Whether existing proposals move with an estimate
  - Estimates move with their lines, versions, offers, client decisions
and document links, and without their comments (owner, 2026-12-24). -> Do existing M13 Proposal records move with an estimate, or is the stated list exhaustive and proposals are discarded? | reviewer's witness: {"initial": "An existing estimate has a pending proposal made on its current revision.", "events": ["The owner starts the one-time move.", "The estimate is imported.", "The owner opens the moved estimate."], "outcomes": ["The pending proposal is present for the owner to decide.", "The proposal is absent because proposals were not listed among the moved records."], "observer": "The owner reviewing proposed changes."}