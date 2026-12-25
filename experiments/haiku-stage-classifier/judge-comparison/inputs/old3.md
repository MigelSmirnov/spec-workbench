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
an ordinary record of its model and is identified as its model says. Where
PresuPro mints the identifier of a model, it mints one at the move as it
would for a new record; an identifier another service gave, as for a copied
client decision (M06), is kept; a moved version keeps the number it had
within its estimate.

An estimate moves with its lines, versions, client decisions and document
links (OR-40) and with whatever else the running service holds about it that
is a record of a model here: an offer, a proposal that awaits the owner's
decision (owner, 2026-12-24: the move is a migration written for the data as
it stands at that moment). Its comments do not move, and a moved version
carries no comment text: old comments may hold names and addresses (OR-40).
Which record of the running service becomes which record here is a rule of
the move, State 2.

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
estimate. A removed line is deleted and no longer exists as a line; the
versions fixed while it was there keep their copies of it, each still naming
the identifier the line had (M04).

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
with, so that it is reproducible later (R0-17). A copy of a line is a value
of its version: it has no identifier of its own and is told from the other
copies of that version by the line it names, whether or not that line still
exists. The client's consent belongs to one version (R0-10).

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
from (R0-20). For a price of a shop or of a reference book the edition is the
catalogue edition (M11); for a price of the owner's price list it is the
revision of the item (M12). With them the estimate opens and recalculates
after the catalogue is disconnected.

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
its name and whether it is connected. A catalogue of a shop or a reference
book is loaded whole, edition by edition (M11): its items belong to its
editions, and the catalogue offers for pricing the items of the edition
loaded last. The owner's price list has no editions of the whole list: its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared; either way each changed item gets its
own new revision, and a file that repeats the list as it stands changes
nothing.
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
deleted (OR-36). It carries a revision that grows with every change of it; an
applied price names that revision as its edition (M08), and a newer revision
allows proposing a replacement as a new catalogue edition does (R0-20). An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded.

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
only the owner writes. A reason is free text, as a comment is: when the owner clears
the free text of the estimate the reasons of its proposals are removed, and
the proposals otherwise stay as they were (OR-31).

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
text of an estimate, its comments are deleted, their text is removed from
its versions, and the reasons of its proposals are removed (M13, OR-31).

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

T1: Exact catalogue-item provenance retained by an applied price
  - The values an estimate keeps when a price is chosen for a line: the price,
the unit, whether the price includes tax, the source and the edition it came
from (R0-20). -> Does an applied price identify the particular M12 price item it came from, or only its M10 catalogue? If only the catalogue is named, how is an item-local revision in the owner's price list unambiguously interpreted and checked for a newer replacement? | reviewer's witness: {"initial": "Two owner-list items both have revision 3, and one of them supplies the price applied to a line.", "events": ["The other item is revised.", "PresuPro looks for a newer revision of the applied price's source."], "outcomes": ["The applied price identifies its item, so only that item's revision is considered.", "The applied price names only the catalogue and revision 3, so the originating item is ambiguous."], "observer": "The owner reviewing a proposed price replacement."}
  - The values an estimate keeps when a price is chosen for a line: the price,
the unit, whether the price includes tax, the source and the edition it came
from (R0-20). For a price of a shop or of a reference book the edition is the
catalogue edition (M11); for a price of the owner's price list it is the
revision of the item (M12). -> Does an applied price name the particular M12 price item, in addition to its M10 catalogue and edition or revision, and what exactly does “source” identify? | reviewer's witness: {"initial": "Two items in the owner's price list both have revision 4 and the same price and unit.", "events": ["The current editor applies the price of the first item to a line.", "Both items later receive different revision 5 changes.", "PresuPro looks for a newer revision to propose."], "outcomes": ["The applied price identifies the first M12 item, so only its revision is considered.", "It identifies only the catalogue and revision number, so the originating item is ambiguous."], "observer": "The owner reviewing a proposed price replacement"}
  - The values an estimate keeps when a price is chosen for a line: the price,
the unit, whether the price includes tax, the source and the edition it came
from (R0-20). -> What exactly is the source identity retained by an applied price: only the catalogue, the catalogue item, or both, and for an owner's item is its revision meaningful only together with that item identity? | reviewer's witness: {"initial": "Two items in the owner's price list are both at revision 4 and have the same price and unit.", "events": ["The editor applies one of the two prices to a line.", "Later the owner asks which catalogue item supplied it."], "outcomes": ["The applied price identifies the exact item as well as revision 4.", "It records only the price-list source and revision 4, which fits both items."], "observer": "The owner reviewing provenance or a replacement proposal"}

T2: Legacy-record mapping and identifier preservation during migration
  - Which record of the running service becomes which record here is a rule of
the move, State 2. -> For every migrated entity, which existing record becomes which State 1 entity, and is its identifier preserved, translated, or newly minted? This identity decision belongs to State 1 and cannot be deferred to State 2.
  - Which record of the running service becomes which record here is a rule of
the move, State 2. -> For every legacy record moved, which State 1 model does it become, and is it preserved as one entity, split, merged, reconstructed or omitted? This affects model identity and cannot be deferred to State 2.
  - Which record of the running service becomes which record here is a rule of
the move, State 2. -> For every migrated model, by what old identity or facts is an existing record recognized, and when is its identifier preserved rather than a new PresuPro identifier minted? | reviewer's witness: {"initial": "The running service contains an estimate line and a copied client decision, each with an old identifier.", "events": ["The owner starts the one-time move.", "The mover must create the corresponding M02 line and M06 decision records."], "outcomes": ["The old identifiers determine which target records these are and the decision identifier is preserved while PresuPro mints the line identifier.", "The mover treats the records as new or matches them by different facts, producing different identities or duplicate records."], "observer": "The owner, later deliveries of the same decision, and versions or proposals that refer to the line"}

T3: Model boundary between revisioned owner items and edition-valued supplier items
  - One priced thing in a catalogue: a material or a work with its unit, its
price and whether the price includes tax. An item of the owner's price list
is added and changed by the owner and the agent, and is archived rather than
deleted (OR-36). It carries a revision that grows with every change of it; an
applied price names that revision as its edition (M08), and a newer revision
allows proposing a replacement as a new catalogue edition does (R0-20). An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> The passage must separate owner-list items, which change and are archived independently, from supplier items whose values change only through whole catalogue editions, or express them as properly named variants whose model boundaries follow those distinct change axes. | breaks SPEC_STANDARD §5: Не смешивай таблицы только потому, что у них похожая форма. Решение о merge/split принимается по change-axis: что меняется вместе и по одной причине.
  - One priced thing in a catalogue: a material or a work with its unit, its
price and whether the price includes tax. An item of the owner's price list
is added and changed by the owner and the agent, and is archived rather than
deleted (OR-36). It carries a revision that grows with every change of it; an
applied price names that revision as its edition (M08), and a newer revision
allows proposing a replacement as a new catalogue edition does (R0-20). An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> The passage must split owner-managed revisioned items from supplier-code items whose values belong to catalogue editions, so each model follows one change axis. | breaks SPEC_STANDARD §5: Не смешивай таблицы только потому, что у них похожая форма. Решение о merge/split принимается по change-axis: что меняется вместе и по одной причине.
  - An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> Is the occurrence of an item in an edition a separate value record carrying edition-specific facts, or does loading an edition mutate the single M12 entity; and what identity does that occurrence have? | reviewer's witness: {"initial": "Supplier code X has unit kg and price 10 in edition 1.", "events": ["Edition 2 is loaded with code X at unit package and price 12.", "A version or audit later refers to edition 1."], "outcomes": ["Edition 1 still has its own kg/10 occurrence and edition 2 has package/12.", "The single item was overwritten and edition 1 no longer has independently represented facts."], "observer": "The owner reviewing old provenance or comparing catalogue editions"}

T4: Treatment of existing owner-list items omitted from a bulk import
  - its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared; either way each changed item gets its
own new revision, and a file that repeats the list as it stands changes
nothing. -> When the file omits an existing owner-list item, is the file a patch that leaves it unchanged or a complete snapshot that archives it? | reviewer's witness: {"initial": "The owner's list contains active items A and B; a prepared file contains only A.", "events": ["The owner or agent loads the file."], "outcomes": ["B remains active because omission means no change.", "B is archived because the file represents the whole list."], "observer": "The current editor searching the catalogue for item B."}
  - its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared; either way each changed item gets its
own new revision, and a file that repeats the list as it stands changes
nothing. -> When the prepared file omits an existing owner-price-list item, does that item remain active, become archived, or otherwise cease to be offered for pricing? | reviewer's witness: {"initial": "The owner's active price list contains items A and B.", "events": ["The owner prepares and loads a file containing only an updated A."], "outcomes": ["A gets a new revision and B remains active.", "A gets a new revision and B is archived because the file represents the whole list."], "observer": "The owner searching the catalogue for item B"}
  - The owner's price list has no editions of the whole list: its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared; either way each changed item gets its
own new revision, and a file that repeats the list as it stands changes
nothing. -> When a bulk file omits an existing item, does that item remain unchanged, become archived, or otherwise change? | reviewer's witness: {"initial": "The owner's list has active items A and B; a prepared file contains only A.", "events": ["The owner or agent loads the file."], "outcomes": ["B remains active because omission is not a change.", "B becomes archived because the file represents the whole current list."], "observer": "The current editor searching for and applying item B"}

T5: Which historical records, including decided proposals, are included in migration
  - An estimate moves with its lines, versions, client decisions and document
links (OR-40) and with whatever else the running service holds about it that
is a record of a model here: an offer, a proposal that awaits the owner's
decision -> Is the text after the colon an exhaustive restriction to offers and pending proposals, or merely examples of the model records that move? In particular, do decided proposals and other historical per-estimate model records move? | reviewer's witness: {"initial": "An existing estimate has one pending proposal and one proposal already decided by the owner.", "events": ["The owner starts the one-time move."], "outcomes": ["Only the pending proposal is moved.", "Both proposals are moved because both are records of model M13."], "observer": "The owner reviewing the estimate's proposal history after migration."}
  - An estimate moves with its lines, versions, client decisions and document
links (OR-40) and with whatever else the running service holds about it that
is a record of a model here: an offer, a proposal that awaits the owner's
decision -> Do decided proposals move too, since they remain durable M13 records, or does only a proposal still awaiting the owner's decision move? | reviewer's witness: {"initial": "The running service holds one pending proposal and one already-decided proposal for an estimate being moved.", "events": ["The owner starts the one-time move."], "outcomes": ["Both proposals move because both are records of model M13 held about the estimate.", "Only the pending proposal moves because the passage specifically names a proposal awaiting the owner's decision."], "observer": "The owner reviewing the moved estimate's proposal history"}
  - An estimate moves with its lines, versions, client decisions and document
links (OR-40) and with whatever else the running service holds about it that
is a record of a model here: an offer, a proposal that awaits the owner's
decision (owner, 2026-12-24: the move is a migration written for the data as
it stands at that moment). -> Is the colon followed by an exhaustive list, or must every estimate-owned State 1 model record move; in particular, do decided proposals and any other unlisted records move? | reviewer's witness: {"initial": "An existing estimate has one pending proposal, one decided proposal, and an offer.", "events": ["The owner starts the move."], "outcomes": ["All three records move because they are records of models here.", "Only the offer and pending proposal move because those are the examples named."], "observer": "The owner reviewing the estimate's proposal and publication history"}

T6: How imported rows are matched to existing owner price items
  - or many
at once from a file the owner prepared; either way each changed item gets its
own new revision -> What fact in an owner-prepared file identifies an existing M12 item so that the action revises it instead of creating a new item? | reviewer's witness: {"initial": "The owner's list has an item whose name and price have both changed in a prepared file.", "events": ["The file is loaded."], "outcomes": ["The row identifies the existing item and creates its next revision.", "The row cannot be matched after the name change and creates a second item."], "observer": "The owner viewing the price list and lines linked to the original item."}
  - its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared -> What fact in a bulk file establishes that a row changes an existing owner's M12 item rather than adding a new item with a newly minted identity? | reviewer's witness: {"initial": "The owner's list has an item named “Primer”, and a file contains a “Primer” row with a new price.", "events": ["The file is loaded."], "outcomes": ["The row changes the existing entity and increments its revision.", "The row creates a second M12 entity with a new PresuPro identifier."], "observer": "The owner viewing the price list and its revision history"}

T7: Lifecycle and identity of supplier items omitted from later catalogue editions
  - An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> What is the lifecycle of a supplier item when the latest catalogue edition omits its code, and is a later reappearance of that code the same M12 entity or a new one? | reviewer's witness: {"initial": "Shop catalogue edition E1 contains supplier code X.", "events": ["Edition E2 is loaded without X.", "Edition E3 is loaded with X again."], "outcomes": ["X is one M12 entity across E1 and E3, temporarily unavailable in E2.", "The E1 item ended when omitted and the E3 row creates a new entity."], "observer": "The owner reviewing applied-price provenance and replacement proposals for X"}
  - An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> What is the lifecycle of that durable external item when a later edition does not contain its supplier code: does it remain available, become inactive while retaining history, or cease to exist? | reviewer's witness: {"initial": "The latest loaded edition contains supplier code X.", "events": ["A newer edition without X is loaded.", "The editor searches the catalogue for a price."], "outcomes": ["X is absent from prices offered by the new edition but remains in historical editions.", "X remains available from its previous occurrence or is deleted entirely."], "observer": "The current editor and anyone examining old applied-price provenance"}

T8: Rewriting migrated references when line identifiers are newly minted
  - a moved version keeps the number it had
within its estimate. -> When a migrated M02 line receives a newly minted identifier, does each M04 line copy get rewritten to name that new identifier, or does it retain the identifier recorded by the old service? What happens for a copy whose original line had already been deleted before migration? | reviewer's witness: {"initial": "The running service has line L-old and a fixed version whose line copy names L-old.", "events": ["The owner starts the one-time move.", "PresuPro mints L-new for the migrated M02 line."], "outcomes": ["The migrated version copy names L-new and comparison joins it to the live line.", "The migrated version copy continues to name L-old and no longer joins it to the live line."], "observer": "The owner comparing the migrated version with the working estimate."}
  - Where
PresuPro mints the identifier of a model, it mints one at the move as it
would for a new record; an identifier another service gave, as for a copied
client decision (M06), is kept; a moved version keeps the number it had
within its estimate. -> When a moved line receives a newly minted identifier, do moved version copies and pending proposals get rewritten to name that new identifier, or do they retain the legacy line identifier they previously named? | reviewer's witness: {"initial": "A legacy estimate has line L-old, a fixed version whose copy names L-old, and a pending proposal that changes L-old.", "events": ["The owner moves the estimate.", "PresuPro mints L-new for the moved M02 line."], "outcomes": ["The version copy and proposal name L-new and resolve to the moved line.", "They retain L-old, leaving either a historical identifier distinct from the M02 identity or an unresolved reference."], "observer": "The owner comparing the moved version or deciding the moved proposal"}

T9: Treatment of comments and proposals when an estimate line is deleted
  - A removed line is deleted and no longer exists as a line; the
versions fixed while it was there keep their copies of it, each still naming
the identifier the line had (M04). -> What does removing a line do to live comments and proposals that name that line: retain them with a dangling identifier, delete or rewrite them, or refuse removal until they are resolved? | reviewer's witness: {"initial": "A working line is named by a comment and by a pending proposal.", "events": ["The current editor removes the line."], "outcomes": ["The comment and proposal remain and name a line that no longer exists.", "The comment reference and pending proposal are removed or changed with the line."], "observer": "The owner opening comments and pending proposals after the removal."}
  - A removed line is deleted and no longer exists as a line; the
versions fixed while it was there keep their copies of it, each still naming
the identifier the line had (M04). -> What happens on deletion to comments and undecided proposals that name the deleted line? | reviewer's witness: {"initial": "A working line is named by a comment and by an undecided proposal to change it.", "events": ["The current editor removes the line."], "outcomes": ["The comment and proposal remain and name an identifier for which no M02 entity exists.", "The deletion also changes or deletes the dependent comment and proposal."], "observer": "The owner or agent reading comments and deciding the proposal"}

T10: Whether archiving or restoring owner items creates revisions and replacement proposals
  - It carries a revision that grows with every change of it; an
applied price names that revision as its edition (M08), and a newer revision
allows proposing a replacement as a new catalogue edition does (R0-20). -> Does archiving an owner's price item create a newer revision that may be proposed or selected as a replacement, or are archived revisions excluded from pricing and replacement proposals? | reviewer's witness: {"initial": "A line uses revision 3 of an active owner's price item.", "events": ["The owner archives that item, creating a change after revision 3.", "PresuPro checks for newer prices."], "outcomes": ["The archived change is excluded and no replacement price from that item is proposed.", "The archive revision is treated as a newer revision and offered as a replacement."], "observer": "The owner reviewing available prices or replacement proposals"}
  - It carries a revision that grows with every change of it; an
applied price names that revision as its edition (M08), and a newer revision
allows proposing a replacement as a new catalogue edition does (R0-20). -> Do archiving and restoring an owner's price-list item count as changes that create new revisions and replacement proposals, or do only changes to pricing facts advance the revision? | reviewer's witness: {"initial": "An active owner item at revision 3 has already been applied to a line.", "events": ["The owner archives the item without changing its price.", "The system checks for a newer revision and possible replacement."], "outcomes": ["Archiving creates revision 4 and may be seen as a newer revision.", "The item remains at revision 3 because no pricing fact changed."], "observer": "The owner reviewing the item and replacement proposals"}

T11: Whether retained proposal changes require a reason after free text is cleared
  - It carries the estimate and
the revision it was made on, who made it and when, and its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. It proposes nothing about the facts of the estimate
only the owner writes. A reason is free text, as a comment is: when the owner clears
the free text of the estimate the reasons of its proposals are removed, and
the proposals otherwise stay as they were (OR-31). -> After free text is cleared, must every retained proposal change still have a reason, or may its reason be absent or represented by an explicit cleared marker? | reviewer's witness: {"initial": "A proposal contains one line change with the reason \"supplier substitution\".", "events": ["The owner clears the estimate's free text."], "outcomes": ["The proposal remains with a change that has no reason, as the clearing passage requires.", "The proposal cannot remain in its specified form because every change must carry its reason."], "observer": "The owner reading the retained proposal."}
  - It carries the estimate and
the revision it was made on, who made it and when, and its changes: a line
to add, a line to remove, or new values for a line beside its current ones,
each with its reason. It proposes nothing about the facts of the estimate
only the owner writes. A reason is free text, as a comment is: when the owner clears
the free text of the estimate the reasons of its proposals are removed, and
the proposals otherwise stay as they were (OR-31). -> After free text is cleared, must every retained proposal change still have a reason, or may its required reason be absent? | reviewer's witness: {"initial": "A durable proposal contains one line change with the reason “supplier correction”.", "events": ["The owner clears the estimate's free text."], "outcomes": ["The proposal stays but its change has no reason, as the clearing rule requires.", "The retained change still carries its reason, as the model's unconditional fact requires."], "observer": "The owner or agent reading the retained proposal"}

T12: Storage and edition-specificity of tax-inclusion facts for supplier items
  - An
item of a shop or of a reference book is the same thing in every edition
that holds the supplier's code; each edition holds its unit and price as
they were loaded. -> Where is whether the price includes tax stored for shop and reference-book items, and may it differ between editions as unit and price may? | reviewer's witness: {"initial": "A supplier changes code X from tax-exclusive pricing in edition 1 to tax-inclusive pricing in edition 2.", "events": ["Both editions are loaded.", "Prices from each edition are applied or inspected."], "outcomes": ["Each edition retains its own tax basis.", "Both editions share one tax basis from the durable item, so one is represented incorrectly."], "observer": "The owner viewing totals or the calculation core"}

T13: Whether migrated proposal reasons are removed as free text
  - Its comments do not move, and a moved version
carries no comment text: old comments may hold names and addresses (OR-40). -> Must the free-text reasons of migrated proposals also be removed, given that M13 says they are free text like comments, or are they retained? | reviewer's witness: {"initial": "An estimate has a pending proposal whose reason contains a client's address.", "events": ["The owner starts the one-time move.", "The proposal is migrated."], "outcomes": ["The proposal moves without its reason.", "The proposal and its reason move unchanged because only comments were expressly excluded."], "observer": "The owner or agent reading the migrated proposal, and anyone auditing the no-personal-data guarantee"}

T14: Whether versions remain immutable when copied comment text is removed
  - None: a version is fixed and stays. The text of comments it copied is the
one part that can be removed from it later, when the owner clears the free
text of the estimate (OR-31). -> Must a version remain immutable as required by its meaning and R0-08, or is removal of copied comment text an allowed mutation; if allowed, what part of the version is the immutable snapshot? | reviewer's witness: {"initial": "A fixed version contains copied comment text.", "events": ["The version is fixed and observed.", "The owner clears the estimate's free text."], "outcomes": ["The immutable version retains its original copied text, possibly hidden by a separate redaction record.", "The stored version is changed and its copied text is removed."], "observer": "The owner, agent, or an audit comparing the version before and after clearing"}