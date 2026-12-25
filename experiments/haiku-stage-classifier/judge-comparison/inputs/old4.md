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

A working estimate covers one part of the work on an object and is edited
freely; an object may have several (OR-41). A version is an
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
(`sources/owner_rules_20261223.md`, cited as OR-nn). A model names what a
concept means, the facts it carries, its identity and its statuses. Rules,
limits and refusals are State 2; field types and the complete field list are
State 6.

A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model and is identified as its model says. Where
PresuPro mints the identifier of a model, it mints one at the move as it
would for a new record; an identifier another service gave, as for a client
answer (M06), is kept; a moved version keeps the number it had within its
estimate. A moved record that names another moved record names it by the
identifier that record has here. Which record of the running service becomes
which record here is a rule of the move, State 2 (OR-35, OR-40).

## Model M01 — Estimate

### Meaning

The working estimate of one part of the work on an object: the plan the owner
and the agent edit (R0-08). An object done in parts has one estimate for each
part (OR-41). It carries:

- its label, which tells it from the other estimates of the same object and
  holds no name, address or fiscal data of a client (R0-02);
- who created it and when;
- the project number, once the owner links it to a Registry project;
- its zones (M16) and its lines (M02);
- its organisation fee (M03), when it has one;
- its tax mode, one of: 21 %, 10 %, no IVA (OR-18);
- its current editor, the owner or the agent, and the number of that
  editor's assignment, which changes at every handover (R0-22);
- its revision, which grows with every saved change of its zones, lines,
  organisation fee or tax mode; a proposal and a reconciliation name the
  revision they were made on;
- its status (see the lifecycle), and for an archived one who archived it
  and when;
- for an estimate moved from the running service, the number it had there,
  as a reference to find it by (R0-25).

The owner and the agent read it. The current editor changes its zones, lines
and organisation fee; only the owner links it to a project, sets its tax
mode, hands it over, archives it and restores it (R0-23).

### Identity

entity

### Identity evidence

- Substitution: two estimates with equal lines are still two estimates, of
  different objects or of two parts of one object.
- Continuity: the estimate stays the same one while its lines change, when it
  is linked to a project, when its label changes and when it is archived
  (R0-07).
- Identified by: an identifier PresuPro mints when the draft is created;
  neither the client's name nor the address takes part in it (R0-07).

### Source of truth

PresuPro's own record.

### Lifecycle candidate

Statuses: draft, linked, archived. draft → linked when the owner links it to
a project; draft or linked → archived, and back from the archive to the
status it had (OR-13).

### Persistence candidate

Durable.

### Open questions

None.

## Model M02 — Estimate line

### Meaning

One position of an estimate: a material or a work the client pays for. Its
client side is what the client sees; its internal side is what its price is
made of (OR-09). It carries:

- its zone (M16);
- its kind, one of: material, work;
- its name and, for a material, the material it uses;
- its quantity and unit;
- its applied price (M08);
- its waste percentage, its markup percentage and its discount percentage
  (R0-15);
- when its material was replaced, the material and the applied price it had
  before: the line stays the same line (OR-42);
- when the client refused a difference of this line, the mark "borne by the
  owner": the client's earlier price, who set the mark, when, and its reason
  as text (OR-12).

The client side is the name, the material, the quantity, the unit, the
discount and the price and total calculated for the client. The internal
side is the applied price, the waste percentage and the markup percentage.

The current editor of the estimate adds, changes and removes it; only the
owner sets the mark "borne by the owner". A proposal (M13), a comment (M14)
and a reconciliation of purchases name it (R0-26).

### Identity

entity

### Identity evidence

- Substitution: two lines with the same material and quantity are two
  positions of the work; a reconciliation of purchases and a proposal name
  one of them, not either (R0-26).
- Continuity: the line stays the same position while its quantity, material
  and price change (OR-42); the difference between two versions is told line
  by line.
- Identified by: an identifier PresuPro mints when the line is added to the
  estimate.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

None of its own: a line is added, changed and removed with the working
estimate. A removed line no longer exists; versions fixed while it was there
keep their version lines (M18), which still name its identifier.

### Persistence candidate

Durable, as part of its estimate.

### Open questions

None.

## Model M03 — Organisation fee

### Meaning

The calculated line "organisation, a percentage of the base" that the client
sees (OR-16). It carries the percentage and the lines (M02) it is taken from.
It is a condition agreed with the client, distinct from the markup inside a
line. The current editor of the estimate sets and changes it.

### Identity

value

### Identity evidence

- Substitution: a fee with the same percentage over the same lines is the
  same condition; nothing distinguishes two equal ones.
- Continuity: it has no life apart from its estimate; a changed percentage is
  another condition of the same estimate.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its estimate and of every version fixed from it.

### Open questions

None.

## Model M04 — Version

### Meaning

An immutable numbered snapshot of an estimate, made by an explicit action
(R0-08). The client's consent belongs to one version (R0-10). It carries:

- its estimate and its number within it;
- who fixed it, the owner or the agent, and when;
- the zones of the estimate as they stood, each with its name and areas;
- a version line (M18) for every line as it stood;
- the organisation fee (M03) and the tax mode as they stood;
- the calculation breakdown (M09) calculated at the fixing;
- the version of the algorithm and the edition of the calculation rules it
  was calculated with (R0-17). Both are numbers the program's release
  carries; PresuPro keeps no separate record of a set of rules (OR-44).

Nothing in a version changes after it is fixed. The comments that explained
its lines are kept as fixed comments (M19), which are records of their own
and not part of the version.

### Identity

entity

### Identity evidence

- Substitution: two versions with equal content are two fixings; the client
  answered one of them, and a document was made for one of them.
- Continuity: a version never changes; later facts — an offer, a client
  answer, a manual mark, a document link, a fixed comment — name this one
  version.
- Identified by: its estimate and its number, which PresuPro gives in order
  when the version is fixed.

### Source of truth

PresuPro's own record, issued once from the working estimate.

### Lifecycle candidate

None: a version is fixed and stays.

### Persistence candidate

Durable.

### Open questions

None.

## Model M05 — Offer

### Meaning

The fact that a version was published to the client (R0-08). It is recorded
when the service «Documents» confirms the publication the owner ordered;
until then only the document link of that request exists (M07). Not every
version becomes an offer. It carries:

- the version it presents;
- the document link (M07) of its publication;
- when it was published;
- its status, one of: waiting, accepted, refused, replaced (R0-08);
- when it left the status waiting.

The owner orders the publication; the owner and the agent read the offer. Its
status changes by a client answer (M06), by a manual mark (M17) or by the
publication of a newer offer of the same estimate.

### Identity

entity

### Identity evidence

- Substitution: two offers are two publications; a client's answer names
  one.
- Continuity: the offer stays the same one while its status changes.
- Identified by: an identifier PresuPro mints when the publication is
  confirmed.

### Source of truth

PresuPro's own record of a publication the owner ordered; the service
«Documents» carries the publication out (R0-03).

### Lifecycle candidate

waiting → accepted or refused; waiting, accepted or refused → replaced
(R0-08).

### Persistence candidate

Durable.

### Open questions

None.

## Model M06 — Client answer

### Meaning

PresuPro's copy of the client's answer to one whole version, as the
decisions service recorded it (R0-10, R0-11). It carries:

- the identifier of the record in the decisions service;
- the version it answers;
- the outcome, one of: accepted, refused;
- when the client answered, as the decisions service says;
- when PresuPro copied it, and who carried it over, the owner or the agent.

Nobody in PresuPro writes or changes its content: the agent or the owner only
carries it over (R0-11).

### Identity

entity

### Identity evidence

- Substitution: two answers with the same outcome are two records of the
  decisions service; each copy names one.
- Continuity: an answer is copied once and does not change.
- Identified by: the identifier the decisions service gave to its record.

### Source of truth

The decisions service, which keeps the first record; PresuPro mirrors it.

### Lifecycle candidate

None: copied once.

### Persistence candidate

Durable.

### Open questions

None.

## Model M07 — Document link

### Meaning

The trace of a document the owner asked the service «Documents» to make from
a version (R0-03). PresuPro keeps no document itself (R0-39). It carries:

- the version;
- the kind of document, one of: PDF, offer, Holded document;
- when the owner requested it;
- its status, one of: requested, confirmed, needs reconciliation, refused;
- once confirmed, the link to the document, its amount and its checksum, and
  when «Documents» answered (R0-21).

Only the owner requests a document (R0-23); the owner and the agent read the
link.

### Identity

entity

### Identity evidence

- Substitution: two documents made from one version are two documents; each
  link names one.
- Continuity: the link stays the same one while the outcome of the request
  goes from unknown to known.
- Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document.

### Source of truth

The service «Documents» for the document; PresuPro for the fact that it was
requested and what was answered.

### Lifecycle candidate

requested → confirmed or refused; requested → needs reconciliation, when the
answer is lost; needs reconciliation → confirmed or refused (R0-21).

### Persistence candidate

Durable.

### Open questions

None.

## Model M08 — Applied price

### Meaning

The values a line keeps when a price is chosen for it (R0-20). With them the
estimate opens and recalculates after a catalogue is disconnected. It
carries:

- the price and the unit;
- whether the price includes tax;
- its source, one of three:
  - a catalogue item (M15): the applied price names the item and its
    catalogue edition (M11);
  - an own price item (M12): the applied price names the item and the
    revision of it that was applied;
  - entered by hand: the applied price names no source and no edition.

The current editor of the estimate applies it. A price of a line of the
running service that names no catalogue here arrives as entered by hand
(R0-25).

### Identity

value

### Identity evidence

- Substitution: two applied prices with equal values mean the same; nothing
  distinguishes them.
- Continuity: applying another price replaces the value; it has no history of
  its own.

### Source of truth

A copy taken at the moment of applying; later changes of the source do not
reach it.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its line and of a version line.

### Open questions

None.

## Model M09 — Calculation breakdown

### Meaning

What the calculation core gives for an estimate, so that the owner sees which
line changed the total (R0-15). With the same inputs, the same version of the
algorithm and the same edition of the rules it is the same (R0-17). It
carries:

- for every line, its internal cost, its price for the client and its total
  for the client;
- the subtotal of every zone;
- the amount of the organisation fee;
- the base;
- the tax, at the rate of the tax mode;
- the total;
- the sum borne by the owner (OR-12).

The breakdown of the working estimate is the sum the frame calls "plan"; the
breakdown kept in the last accepted version is the sum it calls "agreed"
(R0-26). The owner and the agent read it; nobody writes it.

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

## Model M10 — Supplier catalogue

### Meaning

One outside source of prices connected to PresuPro: the offers of a shop or
a regional reference book (R0-20). It is loaded whole, edition by edition
(M11). It carries:

- its kind, one of: shop, reference book;
- its name;
- who connected it and when;
- its status, one of: connected, disconnected.

The owner and the agent connect it and load its editions; both read it. The
owner's own price list is not a catalogue of this model: it is the own price
items (M12) themselves.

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

The supplier's publication, brought by the importer or by the owner (R0-27).

### Lifecycle candidate

connected ⇄ disconnected.

### Persistence candidate

Durable.

### Open questions

None.

## Model M11 — Catalogue edition

### Meaning

The prices of a supplier catalogue as one loaded file gave them (R0-20). An
applied price names the edition it came from. It carries:

- its catalogue (M10);
- the designation the supplier or the importer gave to the edition;
- who loaded it, the owner or the agent, and when;
- its items (M15).

### Identity

entity

### Identity evidence

- Substitution: two editions with equal prices are two publications; an
  applied price names one.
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

## Model M12 — Own price item

### Meaning

One priced thing of the owner's price list: a material or a work at the
owner's price (R0-20). It carries:

- the code the owner gave it, by which a row of a loaded file names it
  (OR-43);
- its kind, one of: material, work;
- its name;
- its unit, its price and whether the price includes tax;
- its revision, which grows with every change of its unit, its price or its
  tax inclusion; an applied price names the item and the revision applied
  (M08);
- who added it and when;
- its status, one of: active, archived, and for an archived one who archived
  it and when.

The owner and the agent add and change it, one by one or by a loaded file
(OR-43); only the owner archives it and brings it back (OR-36).

### Identity

entity

### Identity evidence

- Substitution: two items with the same price are different things to buy.
- Continuity: an item stays the same thing while its price changes and after
  it is archived.
- Identified by: an identifier PresuPro mints when the item is added.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

active ⇄ archived (OR-36).

### Persistence candidate

Durable.

### Open questions

None.

## Model M13 — Proposal

### Meaning

A proposed change of the working estimate that changes nothing until the
owner decides (R0-22). It carries:

- its estimate and the revision of it the proposal was made on;
- its author, one of: the owner, the agent, a reconciliation of purchases
  (R0-26);
- when it was made;
- its proposed changes (M20);
- its status, one of: waiting, accepted, rejected;
- when the owner decided.

The owner, the agent and Cabinet's reconciliation make one; the owner and the
agent read it; only the owner decides it. It proposes nothing about the facts
of the estimate that only the owner writes.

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

waiting → accepted or rejected.

### Persistence candidate

Durable.

### Open questions

None.

## Model M14 — Comment

### Meaning

A free text that explains a change of one or several lines of one estimate
(OR-12). It is written without names and addresses (R0-02). It carries:

- its estimate;
- its text;
- the lines (M02) it explains, named by their identifiers;
- who wrote it and when.

The owner and the agent write, read and edit it (R0-37); the owner deletes
the comments of an estimate by clearing its free text (OR-31).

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

None: written, edited and deleted.

### Persistence candidate

Durable.

### Open questions

None.

## Model M15 — Catalogue item

### Meaning

One priced thing as one edition of a supplier catalogue holds it (R0-20). The
same supplier's code in a later edition of the catalogue is the same thing to
buy at its later price. It carries:

- its edition (M11);
- the supplier's code;
- its kind, one of: material, work;
- its name;
- its unit, its price and whether the price includes tax.

Nobody changes it: it arrives with its edition. The owner and the agent read
it when they choose a price.

### Identity

entity

### Identity evidence

- Substitution: two items with the same price are different things to buy;
  the same thing in two editions is two records, each with its own price.
- Continuity: an item does not change after its edition is loaded.
- Identified by: its edition and the supplier's own code.

### Source of truth

The supplier's publication, brought as the file of its edition (M11).

### Lifecycle candidate

None: loaded with its edition.

### Persistence candidate

Durable, as part of its edition.

### Open questions

None.

## Model M16 — Zone

### Meaning

A named group of the lines of one estimate, such as a room (OR-41). Every
line belongs to one zone. It carries:

- its estimate;
- its name, which holds no name or address of a client (R0-02);
- its floor area and its wall area, when they were measured, as the running
  service keeps them (R0-25).

The current editor of the estimate adds, renames and removes it. A client
does not accept or refuse a zone: consent covers the whole version (R0-10).

### Identity

entity

### Identity evidence

- Substitution: two zones with the same name in one estimate are two groups;
  a line belongs to one of them.
- Continuity: the zone stays the same group while it is renamed and while
  lines are added to it and removed from it.
- Identified by: an identifier PresuPro mints when the zone is added.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

None: added, changed and removed with the working estimate.

### Persistence candidate

Durable, as part of its estimate.

### Open questions

None.

## Model M17 — Manual mark

### Meaning

The owner's own record that the client accepted or refused one whole version
outside the portal (OR-30). It is a separate kind of record from a client
answer (M06) (R0-11). It carries:

- the version;
- the outcome, one of: accepted, refused;
- the channel by which the client told the owner, one of: telephone,
  WhatsApp, in person;
- the date of the client's decision, as the owner states it;
- when the owner recorded the mark.

Only the owner makes it (R0-23); the owner and the agent read it.

### Identity

entity

### Identity evidence

- Substitution: two marks with the same outcome are two acts of the owner; a
  mark and a client answer of the same outcome are two records, and both are
  kept.
- Continuity: a mark is recorded once and does not change.
- Identified by: an identifier PresuPro mints when the mark is recorded.

### Source of truth

The owner's action in the window.

### Lifecycle candidate

None: recorded once.

### Persistence candidate

Durable.

### Open questions

None.

## Model M18 — Version line

### Meaning

The copy of one estimate line inside a version, as the line stood when the
version was fixed (R0-08). It carries the identifier of the line (M02) it was
taken from, the name of its zone, and the facts of that line as they stood:
kind, name, material, quantity, unit, applied price (M08), the waste, markup
and discount percentages, the earlier material and applied price of a
replaced material, and the mark "borne by the owner" without its reason. The
reason is free text and is kept as a fixed comment (M19). The line it names
may no longer exist.

### Identity

value

### Identity evidence

- Substitution: within one version a copy is told from the others by the
  line it names; two copies with all facts equal mean the same.
- Continuity: it never changes and has no life apart from its version.

### Source of truth

A copy taken when the version is fixed.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its version.

### Open questions

None.

## Model M19 — Fixed comment

### Meaning

The free text that explained lines of a version when it was fixed, kept so
that the version can be read with its explanations and so that the text can
be removed without touching the version (OR-31). It carries:

- its version (M04);
- the text as it stood;
- the lines it explained, named by their identifiers;
- what it copies: a comment (M14), or the reason of a mark "borne by the
  owner" of a line (M02).

Nobody edits it. The owner deletes the fixed comments of an estimate by
clearing its free text (OR-31).

### Identity

entity

### Identity evidence

- Substitution: two fixed comments with the same text in two versions are two
  records; clearing removes each.
- Continuity: it does not change from the fixing to its deletion.
- Identified by: an identifier PresuPro mints when the version is fixed.

### Source of truth

A copy taken when the version is fixed.

### Lifecycle candidate

None: copied once, and deleted.

### Persistence candidate

Durable.

### Open questions

None.

## Model M20 — Proposed change

### Meaning

One change a proposal (M13) proposes for the working estimate. It carries
its reason as text and one of three contents:

- add a line: the zone and the facts of the line to add, as a line (M02)
  carries them;
- remove a line: the line (M02) to remove;
- change a line: the line (M02) and the new values of its facts that change.

### Identity

value

### Identity evidence

- Substitution: two equal changes in one proposal mean the same.
- Continuity: it does not change and has no life apart from its proposal.

### Source of truth

What the author of the proposal sent.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its proposal.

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

T1: Draft deletion eligibility and semantics
  - Statuses: draft, linked, archived. draft → linked when the owner links it to
a project; draft or linked → archived, and back from the archive to the
status it had (OR-13). -> Does the owner still delete a draft as required by R0-23, and if so is deletion terminal, a retained status, or physical removal? | reviewer's witness: {"initial": "An unwanted unlinked draft exists.", "events": ["The owner invokes the State 0 action to delete the draft."], "outcomes": ["The draft is deleted as R0-23 permits.", "No deletion transition exists, so the implementation can only archive it or reject the action."], "observer": "The owner"}
  - Statuses: draft, linked, archived. draft → linked when the owner links it to
a project; draft or linked → archived, and back from the archive to the
status it had (OR-13). -> Does the owner still delete an unlinked draft, and if so is deletion a terminal lifecycle transition or physical removal? | reviewer's witness: {"initial": "An unlinked draft estimate exists.", "events": ["The owner chooses to delete the draft."], "outcomes": ["The draft is removed, as State 0 says the owner may delete a draft.", "No defined transition or action can delete it; it can only be archived."], "observer": "the owner"}
  - Statuses: draft, linked, archived. draft → linked when the owner links it to
a project; draft or linked → archived, and back from the archive to the
status it had (OR-13). -> Where does the owner-only deletion of a draft required by R0-23 enter the estimate lifecycle, and is deletion allowed for every draft or only an unlinked draft? | reviewer's witness: {"initial": "An unlinked draft estimate exists and is no longer needed.", "events": ["The owner requests deletion of the draft."], "outcomes": ["The estimate is deleted as R0-23 permits.", "No deletion transition exists, so the estimate must remain or be archived."], "observer": "The owner"}

T2: Effect of clearing estimate free text on proposed-change reasons and retained proposal data
  - One change a proposal (M13) proposes for the working estimate. It carries
its reason as text and one of three contents: -> When the owner clears an estimate's free text, is this reason removed while the proposed change and proposal remain, or does it remain durable with M20? | reviewer's witness: {"initial": "A durable rejected proposal contains a free-text reason.", "events": ["The owner clears the estimate's free text.", "The agent later reads the rejected proposal."], "outcomes": ["The proposal remains but its reason is absent.", "The proposal and its reason both remain because M20 is durable."], "observer": "The agent"}
  - The owner deletes
the comments of an estimate by clearing its free text (OR-31). -> When the owner clears an estimate's free text, are the reasons carried by its Proposed changes also removed, and if so do the Proposed change values remain otherwise intact? | reviewer's witness: {"initial": "An estimate has a Comment, a Fixed comment and a Proposal whose Proposed change has a reason.", "events": ["The owner clears the estimate's free text."], "outcomes": ["All three free-text values are removed.", "The proposal reason remains while comments and fixed comments are removed."], "observer": "the owner and the agent"}
  - The owner deletes
the comments of an estimate by clearing its free text (OR-31).

The owner deletes the fixed comments of an estimate by
clearing its free text (OR-31).

It carries
its reason as text -> When the owner clears an estimate's free text, are the reasons inside proposed changes also removed, and if so do the proposal and proposed change remain after their reason is cleared? | reviewer's witness: {"initial": "An estimate has comments, fixed comments and a durable proposal whose proposed change contains a reason.", "events": ["The owner clears the estimate's free text.", "The agent later reads the retained proposal."], "outcomes": ["The proposal remains but its reason is absent.", "The proposal still exposes its reason because only M14 and M19 records were deleted."], "observer": "The owner and agent"}

T3: How client answers and manual marks target an offer when a version has multiple offers
  - Its
status changes by a client answer (M06), by a manual mark (M17) or by the
publication of a newer offer of the same estimate. -> Because offers now have publication identities while M06 and M17 name only a version, which offer does a decision change if the same version was published more than once? | reviewer's witness: {"initial": "Version V has been published twice, creating offers O1 and O2, both waiting.", "events": ["The decisions service supplies an accepted answer naming V."], "outcomes": ["Only O2 becomes accepted because it is treated as the current offer.", "Both O1 and O2 become accepted because the answer names their shared version."], "observer": "The owner and the agent"}
  - Substitution: two offers are two publications; a client's answer names
  one. -> How does a client answer or manual mark select one Offer when M06 and M17 carry only a Version reference and more than one publication of the same version is allowed by M05's identity? | reviewer's witness: {"initial": "The same version has been published twice, producing offers O1 and O2.", "events": ["The decisions service supplies an accepted Client answer naming only the version."], "outcomes": ["O1 becomes accepted and O2 remains waiting.", "O2 becomes accepted and O1 remains waiting."], "observer": "the owner and the agent"}
  - a client's answer names
  one.

It carries:

- the identifier of the record in the decisions service;
- the version it answers;

It carries:

- the version; -> Do a client answer and a manual mark name an offer or only a version, and how is the offer whose status must change selected if that version has multiple offers? | reviewer's witness: {"initial": "Version V has two publication records O1 and O2, both permitted by the offer's publication identity.", "events": ["The decisions service supplies an accepted answer that names V.", "PresuPro applies the answer to offer status."], "outcomes": ["O1 becomes accepted because the answer is understood to name O1.", "O2 becomes accepted, or both offers become accepted, because the answer stores only V."], "observer": "The owner reading offer statuses"}

T4: Scope of records moved with each existing estimate
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model and is identified as its model says. -> Which records and facts actually arrive with each estimate: only the working estimate, or also its versions, client answers, manual marks, offers, document links, proposals, comments and fixed comments? | reviewer's witness: {"initial": "The running service has an estimate with a fixed accepted version and an issued-document link.", "events": ["The owner starts the one-time move.", "PresuPro opens the moved estimate and asks for its agreed sum and issued document."], "outcomes": ["The version, decision and document link moved, so the agreed sum and document remain traceable.", "Only the working estimate moved, so no accepted version or document link exists in PresuPro."], "observer": "The owner"}
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model and is identified as its model says. -> Which records move with an estimate: only the working estimate, or also its lines, zones, versions, offers, client answers, manual marks, document links, comments, fixed comments and proposals? | reviewer's witness: {"initial": "The running service holds an estimate with two versions, a client answer and a link to an issued document.", "events": ["The owner starts the one-time move.", "The owner opens the moved estimate and asks what was agreed and which document was issued."], "outcomes": ["Only the working estimate exists; agreed history and the document link are absent.", "The versions, client answer and document link exist and the accepted version is shown as agreed."], "observer": "the owner"}
  - A record that arrives by the one-time move of existing estimates (R0-25) is
an ordinary record of its model and is identified as its model says. Which record of the running service becomes
which record here is a rule of the move, State 2 (OR-35, OR-40). -> Which related records move with an existing estimate: only the working estimate, or also its versions, client answers, manual marks, offers, document links, proposals, comments and fixed comments? | reviewer's witness: {"initial": "The running service has an estimate with two versions, an accepted client decision and a link to an issued document.", "events": ["The owner starts the one-time move.", "The owner opens the moved estimate and asks what was agreed and where the issued document is."], "outcomes": ["Only the working estimate exists; agreed is absent and the document cannot be found.", "The versions, decision and document link exist; agreed and the issued document remain visible."], "observer": "The owner after the move"}

T5: Stable identity distinguishing document-request retries from new requests
  - Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document. -> From what stable fact does PresuPro determine that a delivery is a repetition rather than a new document request for the same version and kind? | reviewer's witness: {"initial": "A PDF request for version V was confirmed.", "events": ["The owner deliberately requests another PDF for V.", "Separately, the original command is delivered again after a timeout."], "outcomes": ["A command identity distinguishes the new request from the retry, producing one existing and one new link.", "Version and kind alone identify the link, so both actions return the first document."], "observer": "The owner"}
  - Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document. -> What distinguishes a retry of the same document request from a deliberate new request for another document of the same kind and version, and from what stable fact is the Document link identifier minted? | reviewer's witness: {"initial": "A PDF for version V has already been confirmed.", "events": ["The owner intentionally requests another PDF for V."], "outcomes": ["The existing Document link is returned because version and kind identify one request.", "A new Document link and a second document request are created because this is a new intentional action."], "observer": "the owner"}
  - Substitution: two documents made from one version are two documents; each
  link names one.

Identified by: an identifier PresuPro mints when the owner hands the
  snapshot over, so that a repeated request leads to the same document. -> What fact distinguishes an intentional second document of the same kind and version from a repeated delivery of the first request? | reviewer's witness: {"initial": "A confirmed PDF link already exists for version V.", "events": ["The owner intentionally asks for another PDF from V.", "The request is delivered twice because the first response is lost."], "outcomes": ["The intentional request creates one new link and its retry returns that link.", "Every request for V is treated as repetition and returns the original PDF, or every delivery creates another PDF."], "observer": "The owner and service «Documents»"}

T6: Whether multiple estimates may link to one Registry project
  - An object done in parts has one estimate for each
part (OR-41). -> May the owner link a second estimate to a Registry project that already has an estimate, or must the earlier State 0 refusal still apply? | reviewer's witness: {"initial": "Project P already has one linked estimate for the first part of the work; a second draft exists for another part.", "events": ["The owner links the second draft to project P."], "outcomes": ["M01 and R0-08 allow the link because an object may have several estimates.", "The State 0 primary action refuses the link because the project already has an estimate."], "observer": "The owner"}
  - An object done in parts has one estimate for each
part (OR-41). -> May a second draft be linked to a Registry project that already has an estimate, and if so what fact identifies the distinct part? This conflicts with State 0's failure rule that a project which already has an estimate is refused. | reviewer's witness: {"initial": "Project P already has a linked estimate for the kitchen, and a second draft exists for the bathroom.", "events": ["The owner links the bathroom draft to project P."], "outcomes": ["The link succeeds because one object may have one estimate for each part.", "The link is refused because the project already has an estimate."], "observer": "the owner"}
  - An object done in parts has one estimate for each
part (OR-41).

an unknown project, or one that already has an estimate, is refused (R0-08) -> May a second estimate for another part be linked to a Registry project that already has an estimate? | reviewer's witness: {"initial": "Registry project P already has a linked estimate for part A, and a draft exists for part B of the same object.", "events": ["The owner links the part-B draft to project P."], "outcomes": ["The link succeeds because the object has one estimate for each part.", "The link is refused because project P already has an estimate."], "observer": "The owner"}

T7: Authority and editor requirements for disconnecting or reconnecting a supplier catalogue
  - The owner and the agent connect it and load its editions; both read it. -> Who may disconnect and reconnect a supplier catalogue, and do those actions require any estimate-editor assignment?
  - connected ⇄ disconnected. -> Who may disconnect and reconnect a Supplier catalogue, and which product action performs each transition?

T8: Authority and semantics for removing an organisation fee
  - The current editor of the estimate sets and changes it. -> Who may remove an organisation fee so that the estimate once again has none, and is removal a change by the current editor?
  - The current editor of the estimate sets and changes it. -> Because an estimate may have no organisation fee, can the current editor remove an existing fee, and what happens to the fee value when removed?

T9: Mutability of own-price item code, kind, and name and their effect on revision
  - The owner and the agent add and change it, one by one or by a loaded file
(OR-43); only the owner archives it and brings it back (OR-36). -> May the code, kind and name be changed, and if so do those changes advance the item's revision just as unit, price and tax inclusion do? | reviewer's witness: {"initial": "An own-price item exists with a misspelled name and revision 3.", "events": ["The agent corrects its name.", "A line later applies the item."], "outcomes": ["The correction creates revision 4 and the applied price names revision 4.", "The correction leaves revision 3, so two different item states have the same revision."], "observer": "The owner"}
  - The owner and the agent add and change it, one by one or by a loaded file
(OR-43); only the owner archives it and brings it back (OR-36). -> May its code, kind or name be changed, and if any of them changes does the item's revision grow?

T10: Precedence and resulting status when decisions conflict
  - Substitution: two marks with the same outcome are two acts of the owner; a
  mark and a client answer of the same outcome are two records, and both are
  kept. -> When multiple manual marks and/or a client answer name the same version with different outcomes, which fact determines the offer status and whether that version is the accepted version used as “agreed”? | reviewer's witness: {"initial": "A waiting offer presents version V.", "events": ["The owner records an accepted manual mark for V.", "A refused client answer for V is later copied from the decisions service."], "outcomes": ["V remains accepted and supplies the agreed breakdown.", "V becomes refused and no longer supplies the agreed breakdown."], "observer": "The owner and the agent"}
  - Its
status changes by a client answer (M06), by a manual mark (M17) or by the
publication of a newer offer of the same estimate. -> What status results when a Client answer and a Manual mark for the same version disagree, or when several immutable manual marks disagree? | reviewer's witness: {"initial": "An offer is waiting.", "events": ["The owner records an accepted Manual mark.", "A refused Client answer for the same version is then copied from the decisions service."], "outcomes": ["The offer is accepted because the manual mark wins.", "The offer is refused because the decisions-service answer wins."], "observer": "the owner and the agent"}

T11: Selection and representation of the current supplier-catalogue edition
  - It is loaded whole, edition by edition
(M11). -> Which fact says which successfully loaded edition of a Supplier catalogue is currently in use for browsing and pricing, especially after later loads or a failed load? | reviewer's witness: {"initial": "Catalogue C has edition E1 in use.", "events": ["Edition E2 is loaded successfully.", "The owner searches C for a price."], "outcomes": ["Search returns E2 items because E2 became current.", "Search returns E1 items, or items from both editions, because no current-edition fact changed."], "observer": "the owner and the agent"}
  - It is loaded whole, edition by edition
(M11).

The prices of a supplier catalogue as one loaded file gave them (R0-20). An
applied price names the edition it came from. -> After several editions are loaded, which edition or editions are available as the catalogue's current prices, and where is that in-use state represented? | reviewer's witness: {"initial": "Catalogue C has loaded edition E1.", "events": ["Edition E2 is loaded successfully.", "The current editor searches C for a price."], "outcomes": ["Only E2 supplies current search results.", "Both E1 and E2 supply selectable prices, or E1 remains active until separately switched."], "observer": "The owner or agent applying a price"}

T12: Stable zone identity used by version lines when zone names duplicate
  - The copy of one estimate line inside a version, as the line stood when the
version was fixed (R0-08). It carries the identifier of the line (M02) it was
taken from, the name of its zone, and the facts of that line as they stood: -> How does a version line identify its snapshot zone when M16 explicitly permits two zones with the same name in one estimate? | reviewer's witness: {"initial": "One estimate has two distinct zones both named “Room”, with one line in each.", "events": ["The owner fixes a version.", "The owner opens the version's zone subtotals."], "outcomes": ["Each version line remains associated with its original zone through a zone identity.", "Both lines carry only “Room”, so an implementation may merge them or attach both to either snapshot zone."], "observer": "The owner"}
  - the zones of the estimate as they stood, each with its name and areas;

Two zones with the same name in one estimate are two groups;
  a line belongs to one of them.

It carries the identifier of the line (M02) it was
taken from, the name of its zone, and the facts of that line as they stood: -> How does a version line identify its zone when two distinct zones in the estimate may have the same name? | reviewer's witness: {"initial": "One estimate has two distinct zones both named “Room”, with different areas and different lines.", "events": ["A version is fixed.", "The owner opens its zone subtotals and line grouping after the working zones have changed."], "outcomes": ["Each version line remains assigned to the correct copied zone by identity.", "Each line carries only “Room”, so an implementation guesses which copied zone contains it."], "observer": "The owner comparing the version by zone"}

T13: Whether proposal acceptance also applies its proposed changes
  - A proposed change of the working estimate that changes nothing until the
owner decides (R0-22). -> Does accepting a proposal apply all of its proposed changes to the working estimate, or does it only record the proposal's accepted status and require a separate edit action? | reviewer's witness: {"initial": "A waiting proposal adds one line to revision 5 of an estimate.", "events": ["The owner accepts the proposal.", "The owner reads the working estimate."], "outcomes": ["The new line is present and the proposal is accepted.", "The proposal is accepted but the estimate is unchanged until another action applies it."], "observer": "The owner"}
  - waiting → accepted or rejected. -> When the owner accepts a Proposal, does that action also apply all its Proposed changes to the working estimate, or does it only record the decision? | reviewer's witness: {"initial": "A waiting Proposal would change a line quantity from 1 to 2.", "events": ["The owner accepts the Proposal.", "The owner reads the working estimate."], "outcomes": ["The quantity is 2 and the Proposal is accepted.", "The quantity remains 1 while the Proposal is merely marked accepted."], "observer": "the owner and the agent"}

T14: Whether proposed-change reasons are editable
  - Continuity: it does not change and has no life apart from its proposal. -> Can the owner or agent edit the reason of a Proposed change, as R0-37 says they edit the comments and reasons of estimates they work with, or is every Proposed change immutable? | reviewer's witness: {"initial": "A waiting Proposal contains a Proposed change with a mistaken reason.", "events": ["The agent edits the reason."], "outcomes": ["The edit succeeds under R0-37.", "The edit is impossible because M20 says the value does not change."], "observer": "the owner and the agent"}
  - It carries
its reason as text and one of three contents:

Continuity: it does not change and has no life apart from its proposal.

The agent reads and edits the comments and reasons of the estimates it works
with, as it does their lines. -> Is a proposed change's reason editable, as R0-37 requires for estimate reasons, or immutable with the M20 value? | reviewer's witness: {"initial": "An agent has created a waiting proposal containing an M20 change with a textual reason.", "events": ["The agent corrects the reason without changing the proposed line operation."], "outcomes": ["The reason changes because R0-37 grants the agent edit access to reasons.", "The edit is refused because M20 does not change."], "observer": "The agent and the owner reviewing the proposal"}

T15: Authority and editor rules for writing and editing comments
  - The owner and the agent write, read and edit it (R0-37); the owner deletes
the comments of an estimate by clearing its free text (OR-31). -> May both actors write and edit comments at any time, or may only the estimate's current editor change them? | reviewer's witness: {"initial": "The owner is the current editor of an estimate.", "events": ["The agent edits a comment on that estimate."], "outcomes": ["The edit succeeds because M14 grants both actors edit access.", "The edit is refused because R0-22 permits only the current editor to change the working estimate."], "observer": "The owner and the agent"}

T16: Decision provenance retained for a borne-by-owner mark
  - when the client refused a difference of this line, the mark "borne by the
  owner": the client's earlier price, who set the mark, when, and its reason
  as text (OR-12). -> Which exact version, offer, client answer or manual mark establishes the refusal represented by a line's borne-by-owner mark, and must the line retain that relation? | reviewer's witness: {"initial": "A line appears at different prices in two offered versions.", "events": ["The client refuses the difference in the first offer.", "The working line is edited and a second offer is published.", "The owner inspects why the line is marked borne by the owner."], "outcomes": ["The mark identifies the first refused version or decision.", "The mark contains only an earlier price, so either offer could be inferred as its source."], "observer": "The owner reviewing the agreed-versus-plan difference"}

T17: Handling a client answer received before its offer is recorded
  - It is recorded
when the service «Documents» confirms the publication the owner ordered;
until then only the document link of that request exists (M07). -> If publication succeeded but its confirmation was lost, and a Client answer is copied before reconciliation creates the Offer, is the answer accepted, deferred, or refused, and what initial status does the later Offer receive? | reviewer's witness: {"initial": "An offer publication actually succeeded, but its response was lost; M07 is needs reconciliation and no M05 exists.", "events": ["The client answers accepted in the portal.", "The owner or agent carries the Client answer into PresuPro.", "The publication is later reconciled as confirmed."], "outcomes": ["The newly recorded Offer is accepted immediately.", "The newly recorded Offer remains waiting because the earlier answer had no Offer to change."], "observer": "the owner and the agent"}

T18: Handling late decisions for an already replaced offer
  - waiting → accepted or refused; waiting, accepted or refused → replaced
(R0-08). -> What happens when an accepted or refused Client answer or Manual mark arrives after the relevant Offer has already become replaced, since no replaced-to-decision transition is defined? | reviewer's witness: {"initial": "Offer O1 is waiting.", "events": ["A newer offer O2 is published, so O1 becomes replaced.", "A delayed accepted Client answer for O1 is copied."], "outcomes": ["O1 remains replaced and the answer is retained separately.", "O1 becomes accepted because M05 says a Client answer changes its status."], "observer": "the owner and the agent"}

T19: Initial current-editor assignment for a new draft
  - its current editor, the owner or the agent, and the number of that
  editor's assignment, which changes at every handover (R0-22); -> Who is the initial current editor, and what creates the initial editor assignment, when either the owner or the agent creates a draft? | reviewer's witness: {"initial": "No estimate exists.", "events": ["The agent creates a draft estimate.", "The agent immediately tries to add its first line."], "outcomes": ["The agent is the initial editor, so the edit is accepted.", "The owner is the initial editor, so the agent's edit is refused."], "observer": "The agent"}

T20: Offer publication cardinality and retry identity for the same version
  - Substitution: two offers are two publications; a client's answer names
  one.

Identified by: an identifier PresuPro mints when the publication is
  confirmed. -> Can the same version be published as more than one offer, and what distinguishes a new publication from a retry that must return the existing offer? | reviewer's witness: {"initial": "Version V has already been published as offer O1.", "events": ["The owner requests publication of V again using a new document request."], "outcomes": ["A second offer O2 is created because offers are publication entities.", "The request resolves to O1 because a version may be offered only once or the action is treated as a retry."], "observer": "The owner and the decisions service"}

T21: Replacement-history retained by an estimate line
  - when its material was replaced, the material and the applied price it had
  before: the line stays the same line (OR-42); -> After a line is replaced more than once, does it carry only the immediately preceding material and applied price, the original pair, or the complete replacement history? | reviewer's witness: {"initial": "A line uses material A at price PA.", "events": ["The current editor replaces A with B at price PB.", "The current editor later replaces B with C at price PC.", "The owner reads the line's replacement facts."], "outcomes": ["The line reports B and PB as the values it had immediately before C.", "The line reports A and PA, or reports both replacement steps."], "observer": "The owner and any proposal or comparison consumer"}

T22: Representation of organisation-fee selections in a fixed version
  - It carries the percentage and the lines (M02) it is taken from.

Durable, as part of its estimate and of every version fixed from it. -> In a fixed version, does the copied organisation fee refer to the working M02 line identities, to that version's M18 version lines, or contain an independent copied selection? | reviewer's witness: {"initial": "An organisation fee applies to line L, and version V containing L is fixed.", "events": ["Line L is later removed from the working estimate.", "Version V is opened and recalculated or displayed."], "outcomes": ["The fee still resolves through V's version line copied from L.", "The fee points only to the deleted working line and cannot determine its base."], "observer": "The owner reading version V"}

T23: Whether the borne-by-owner mark can be changed or removed
  - only the
owner sets the mark "borne by the owner". -> After the mark is set, can the owner change or remove it, or is it immutable for the remaining life of the working line? | reviewer's witness: {"initial": "A line is marked borne by the owner with an incorrect earlier client price.", "events": ["The owner corrects the mistake before fixing a version."], "outcomes": ["The existing mark is edited or replaced.", "The mark is immutable, so the owner cannot correct it without replacing the line."], "observer": "The owner"}

T24: Which estimate-line facts proposals may add or change
  - change a line: the line (M02) and the new values of its facts that change. -> Which M02 facts may a proposed change add or change, given that M02 includes the owner-only “borne by the owner” mark and M13 says proposals cannot concern facts only the owner writes? | reviewer's witness: {"initial": "The agent is not the current editor and creates a proposal changing a line's borne-by-owner mark.", "events": ["The owner accepts the proposal."], "outcomes": ["The mark changes because M20 permits new values of line facts.", "The proposal is invalid because only the owner may set that fact and M13 excludes owner-only facts."], "observer": "The owner"}