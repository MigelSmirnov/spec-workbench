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
decisions explain the difference between the two. For an accepted version the
owner also sees which lines are invoiced and by which invoice, which are not
yet, and where an invoiced line differs from a version accepted later (OR-102,
OR-105).

PresuPro is a desktop application attached to the Cabinet platform (R0-04).
It has no field for personal data and asks for none (R0-02): the person behind
an estimate is known to Registry, the documents PresuPro orders for that person
to the service «Documents» (R0-03), and the purchases made for the object and
the client's payments to Cabinet (R0-26, OR-103). Without the platform PresuPro still calculates and keeps estimates,
versions and catalogues (R0-33).

## Actors and trust boundaries

| actor or system | what it sends, and what PresuPro trusts it for |
|---|---|
| Owner | Works in the PresuPro window on the workstation. Creates and edits estimates, hands editing to the agent and takes it back, fixes versions, and alone takes every decision that leaves the workstation or has legal weight (R0-23). Trusted for everything PresuPro does. |
| Agent, through Cabinet Kernel | A machine actor. Reaches PresuPro only through Kernel, which calls PresuPro's declared operations and stops for the owner's approval where the class of the action requires it. Trusted for calculation data of any estimate, which it edits only as the current editor (OR-65). PresuPro gives it no field of personal data and adds none to the free text it reads (R0-05, OR-96). |
| Registry | Holds the link between a project number and the real object and client. PresuPro keeps the project number; the window reads the object's display name from Registry for showing and does not store it (R0-02). When Registry does not answer, the window shows the project number alone and the work on the estimate goes on. |
| Service «Documents» | Receives an immutable snapshot of a version, as data and without the internal side of its lines (OD-36), and the project number, and for a factura the lines the owner chose (OR-102); reads the client from Registry with its own token; makes the estimate document, in a file format that is its own matter, and keeps it (OR-115), sends a document to Holded as a presupuesto or a factura (OR-107), publishes the offer. Returns a link to the document and a checksum (R0-03). PresuPro reaches Holded and the client portal only through it, and does not learn by itself of an invoice made elsewhere (OD-26) or of a rectificativa, the corrective invoice by which a factura is corrected in Holded (OR-116). |
| Decisions service | Holds the first record of a client's answer to a published offer. PresuPro receives a copy bound to an exact version (R0-11). |
| Cabinet | Holds the purchases of an object and their reconciliation with the estimate (R0-26), and the client's payments (OR-103). Gives PresuPro the result of a reconciliation as a proposed change of the working estimate. |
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
| link a draft to a Registry project | owner | the same estimate, now tied to the project number | an unknown project is refused; a project may hold several estimates (R0-08) |
| edit the working estimate | the current editor (R0-22) | the changed lines and the recalculated total (R0-15) | a change from one who is not the current editor is refused |
| hand editing to the agent or take it back | owner | one editor per estimate, shown to both (R0-22) | a command of the previous editor that arrives after the handover is refused |
| propose a change without editing | owner; agent | the proposal beside the current value | it changes nothing until the owner decides |
| connect or update a price catalogue; keep the owner's price list | owner; agent | prices available for pricing, with their source (R0-20) | a failed load leaves the previous edition in use |
| apply a price to a line | the current editor (R0-22) | the line keeps the applied price and its source (R0-20) | a change from one who is not the current editor is refused |
| give the plan to a reconciliation of purchases and take its result | agent; owner | the plan as read; the result as a proposed change of the working estimate (R0-26) | a result made on a plan that has since changed is refused |
| fix a version | owner; agent, for comparison; only the owner publishes it (OR-60) | a numbered snapshot whose lines, prices and sums never change, reproducible later (R0-08, R0-17) | a repeated command returns the one version (R0-21) |
| compare two versions; see what was agreed and what the plan is | owner; agent | the difference by line and in the total | while no version is accepted, "agreed" is shown as absent |
| hand a version snapshot to «Documents» for the estimate document (OR-115), an offer or a Holded presupuesto of the whole version; a presupuesto can be made for any fixed version, accepted or not (OR-107, OR-114) | owner only (R0-23) | the link to the document, kept at the version (R0-03) | a lost answer never leads to a second document (R0-21); a presupuesto is refused while, after a restore, the estimate has several confirmed presupuestos and the owner has not chosen the one in force (OD-44) |
| invoice chosen lines of the latest accepted version: hand them to «Documents» for a Holded factura (OR-102, OD-23) | owner only (R0-23) | the link to the factura, kept at the version with the lines it covers | an order with a line already taken by another invoice, or held by a factura whose outcome is not yet known, is refused whole, with the line and its invoice named (OD-22, OD-40); a lost answer never leads to a second document (R0-21, OD-27) |
| mark free lines of an accepted version as invoiced outside PresuPro, or remove that mark (OD-26) | owner only | the lines shown as invoiced, with the link or number of the outside invoice; one outside invoice may have several marks, each on other free lines, also of different accepted versions, and each is removed only whole (OD-38); a removed mark stays in the history | a line already taken by an invoice, or held by a factura whose outcome is not yet known, is not free and cannot be marked (OD-22, OD-40) |
| record the client's decision on a version, published or not (OR-62) | agent, by carrying it from the decisions service; owner, by hand | the decision of the whole version, kept with its source (R0-11) | a repeated delivery creates no second decision |
| move the existing estimates into the new PresuPro | owner only, once (R0-25) | the moved estimates with their earlier sums, the list of those whose invoiced lines the owner has to mark (OD-26), and a report that names each document whose link or number was replaced by an anonymised reference, without repeating the earlier number or the client's data (OD-43) | an estimate that cannot be moved is reported and stays where it was |

## Decisions

### R0-01 — PresuPro calculates and keeps estimates, and nothing else (owner, brief §1)

PresuPro is a microservice of the Cabinet platform. Its subject is the
calculation and keeping of estimates. Registry holds the link to the real
object; Cabinet runs graphs over the operations PresuPro publishes. Screens
and integrations described earlier for photos, the portal and installation
are material for discussion, not scope.

### R0-02 — PresuPro has no field for personal data and asks for none (owner, 2026-12-09; brief §1; read as OR-96 says)

Its store holds lines, prices, versions, the records of a version's documents,
catalogues and the project number Registry gives. A moved estimate has an
anonymised reference in place of its earlier number (OR-101), and a moved
document has one in place of a link or number that holds the earlier number or
the client's data (OD-43). The store has no field for a name, address, fiscal data or any other
personal data of a client; PresuPro asks for none and adds none itself. The
window reads the object's display name from Registry for showing and does not
store it. Free text, that is comments, reasons and the note of a version
(OR-70), is written without names and addresses, and the window says so at
input. What a person types there against this notice, a name or any other
personal data, is kept as typed until it is removed (OR-96). While Registry
holds the project, the project number is not anonymous.

### R0-03 — The service «Documents» joins a calculation to a person (owner, 2026-12-09; brief §1, §7; narrowed by OR-96; extended by OR-102, OR-107, OR-113 and OR-114; clarified by OR-115 and OD-36)

«Documents» receives an immutable snapshot of a version, as data and without
the internal side of its lines whatever it is handed over for (OD-36), and the
project number, reads the client from Registry with its own token, makes the
estimate document in a file format that is its own matter (OR-115),
keeps the issued files, sends the document to Holded and publishes the offer.
Each of these is a separate action; there is no fixed chain. A document for
Holded is of the kind the owner chooses: a presupuesto of any fixed version as
a whole, accepted or not (OR-107, OR-114), or a factura for the lines the owner
chose of the latest accepted version (OR-102, OD-23). An estimate has at most
one presupuesto in force: a new one, once confirmed, replaces the earlier one,
which stays in the history (OR-113, OD-33, OD-34). When a restore leaves an
estimate with several confirmed presupuestos, none of them is in force until the
owner chooses one, or until the lost marks "withdrawn", put again, leave only one
(OD-44). A factura for part of the lines makes neither a new version nor a
second estimate. PresuPro keeps the link to the document, its amount and its
checksum at the version, with the lines a factura covers, and keeps no file of it;
for a moved document whose link or number holds the earlier number of the estimate
or the client's data, it keeps an anonymised reference in place of the link (OD-43). For
lines invoiced outside PresuPro it keeps the owner's mark with the link or
number of that invoice, without the client's data (OD-26). The client's data that «Documents» reads from Registry does not
pass through Kernel, and PresuPro gives Kernel no field of personal data
(R0-05, OR-96).

### R0-04 — A desktop application attached to the platform (owner, 2026-12-09; brief §1)

PresuPro publishes a local interface of declared operations and a record in
the platform's manifest. Every operation declares the class of its action
and the data class of each output. The calculating part runs as a background
service independent of the window. Without the platform PresuPro calculates
and keeps estimates, versions and catalogues (narrowed by R0-26: purchases
are not among them).

### R0-05 — PresuPro checks its caller itself (brief §1; narrowed by R0-37 and OR-96)

PresuPro checks the caller's token and tells the owner's window from Kernel
acting for the agent. It enforces the agent's rights (R0-23). Whatever classes
a scenario declares, PresuPro gives a Kernel token no field of personal data
and adds none to free text, which the agent reads through Kernel as it was
typed (R0-37, OR-96). What a person typed there against the notice of R0-02, a
name or any other personal data, is not caught or redacted; it can be removed
from the estimate but may remain in Kernel.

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
freely; an object may have several (OR-41). A version is a
numbered snapshot made by an explicit action. Its lines, prices and sums never
change; only the clearing of its free text (OR-31, OR-70) and its archived mark
are admitted afterwards. An offer is a version published to the client. The
brief's fourth entity, the journal of purchases, is not PresuPro's (R0-26).

### R0-10 — The client's consent belongs to a fixed version (brief §3, INV-01; changed for a presupuesto by OR-114)

Consent is tied to one fixed version and covers the whole of it. A later
change of the working estimate leaves the accepted version as it was. A factura
is made only for an accepted version. A Holded presupuesto needs no consent, is
not itself the client's consent and does not take the place of publishing an
offer (OR-114).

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
client's decision, orders the estimate document from «Documents»
(OR-115), creates a Holded document and
chooses its kind and the lines of a factura (OR-102, OR-107), marks a Holded
document as withdrawn (OR-98, OD-35, OR-116, OD-41, OD-42), chooses the
presupuesto in force when a restore leaves an estimate with several confirmed
ones (OD-44), marks lines as invoiced outside PresuPro and
removes that mark (OD-26), chooses the tax mode, marks a difference as borne by
the owner and deletes a draft. The owner gives no standing approval for
publishing an offer or for a Holded document.

### R0-24 — Designed anew; the old code and specification are not sources (owner, 2026-12-22; brief §1)

PresuPro is designed from the owner's requirements. The code of the running
service and the decisions of its earlier specification are not copied,
including the changes made by hand in December 2026. They are evidence of
what the owner uses today.

### R0-25 — Existing estimates move to the new PresuPro (owner, 2026-12-22)

"Anew" concerns code and specification, not data: the estimates of existing
projects move, by a one-time move the owner starts. Sums already shown to a
client or invoiced move as they were. The earlier number of an estimate does
not move, because it may hold the client's name and address: PresuPro keeps an
anonymised reference, a separate one for each estimate, and the table that
joins the reference to the earlier number and the project number stays on the
home server, outside PresuPro. The owner searches there by the earlier number;
if estimates of two projects had the same one, the search shows both (OR-101,
OD-39). When the link or number of an issued document holds the earlier number
or the client's data, the estimate still moves: the full link or number is kept
in the same table on the home server, and PresuPro keeps an anonymised reference
of the document with its kind, amount and checksum (OD-43).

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
with, as it does their lines. They are written without names and addresses
(R0-02); the agent reads them through Kernel as they are, a name or any other
personal data typed in against the notice included (OR-96).

### R0-38 — A view across services is a scenario, not PresuPro's (owner, 2026-12-23)

The platform's services are described by manifests. A view that joins
PresuPro's "agreed" and "plan" with Cabinet's "spent" is a scenario the agent
builds over the operations both services publish. PresuPro neither shows nor
keeps "spent". Purchases and the client's invoices are joined in the same way,
through the line of the estimate: Cabinet knows which purchases are tied to a
line, PresuPro knows which invoice the line went into, and a scenario through
Kernel puts the two together (OR-112).

### R0-39 — PresuPro makes no file of an estimate (owner, 2026-12-23; clarified by OR-115 and OD-36)

PresuPro orders every document it needs from an estimate from the service
«Documents», which puts the client's data on it (R0-03). Every
snapshot PresuPro hands over is data, not a file (OD-36). For the estimate
document it is the snapshot of a fixed version as JSON;
what file it becomes is the matter of «Documents», and PresuPro lists no file
formats. This is one action, the owner's alone (R0-23), with no separate action
for a spreadsheet. The owner sees the margin in PresuPro itself, and there is no
internal file with it (OR-115). No snapshot
handed to «Documents», whether for the estimate document, the publication of an
offer, a presupuesto or a factura, carries the internal side of the lines: the
margin, the cost of a line with its composition, the applied price behind the
cost, and the internal actual price of a line borne by the owner (OD-36). The version kept in PresuPro
still holds the internal side. PresuPro has no export of its own, and without
the platform the owner gets no document through it.

### OR-103 — The client's payments are not PresuPro's (owner, 2027-01-01)

PresuPro neither keeps nor shows payments, partial ones included. It knows only
which lines went into which invoice. Cabinet keeps the client's payments. A
scenario through Kernel joins a payment, an invoice and the lines of an
estimate, as in R0-38, and the owner confirms which invoice a payment belongs
to. The requirements for the bank and for entering payments by hand belong to
Cabinet and that scenario and are not designed here.

## Explicit exclusions

- A journal of purchases, suppliers' invoices and their reconciliation (R0-26).
- Making or keeping the file of a document, sending to Holded, publishing an offer (R0-03, OR-115).
- Calls to shops and to anything else on the internet (R0-27).
- The public estimator and its calculation by packages (R0-28).
- Any field or request for a name, address, fiscal data or other personal data of a client (R0-02).
- The mode "costs by receipts plus a percentage" (brief §5).
- Retention terms of PresuPro's own (brief §4).
- A direct tool surface for the agent and a chat in the window (R0-34).
- The sum "spent" and any view that joins it with the estimate (R0-38).
- An export file of an estimate (R0-39).
- The client's payments, partial ones included, and their matching with invoices (OR-103).
- Corrective invoices (rectificativas): making them, keeping the difference a partial one makes to a factura, which is seen in Holded (OR-116), and adding up their sums or checking that a factura is corrected for its whole sum (OD-42).

## Open questions

- OQ-01 What is presented to the client when a line consumes part of a pack: the consumed quantity or the full pack (brief §5, T1)? Answered by OR-56: the quantity written in the line.
- OQ-02 In what order do price, waste, discount, markup and tax apply to a line, and is there one canonical total of a line? The owner gives a control example (brief §9). Decided in State 2.
- OQ-03 Which conditions of retention and of presenting changes apply by territory and kind of client, business clients included? The consultation with the gestor is postponed; the defaults of brief §9 are not legally checked. Stays open by the owner's decision; it does not hold State 1.
- OQ-04 What must a version snapshot carry so that «Documents» can make a Holded document in the mode "inversión del sujeto pasivo"? To be checked on a test receiver only. Decided in State 5.
- OQ-05 Which properties of the installation are already met: disk encryption, the old Registry on the public server switched off, values kept earlier by Kernel, Kernel's own check of a data class? They need evidence apart from the design. Not a design question: checked apart from the specification.
- OQ-06 Which scenarios built on the home server use PresuPro? They are not visible from the Factory; the server's agent lists them without client data. Answered by the server's agent, apart from the specification.
- OQ-07 How does Cabinet name a line of the plan when it reconciles a purchase? Decided in State 5, with the operation that gives the plan (R0-26).
- OQ-10 When a Holded document made for a version is deleted or was made of the wrong kind, does its link at the version get the outcome "withdrawn", and who sets it, so that a new document can be made for the same version? Answered by OR-98, as changed by OR-104 and OR-108, made precise by OD-35, OD-41, OD-42 and OD-44 and extended by OR-116: yes, for a confirmed document in force and, after a restore, for any of several confirmed presupuestos of an estimate among which the owner has not yet chosen the one in force (OD-44): the owner marks it "withdrawn", and the old record stays in the history. A factura has a third ground for the mark: it was corrected in Holded for its whole sum, by one rectificativa or by several together; PresuPro does not add up their sums and takes the owner's mark (OR-116, OD-42). A partial correction is not by itself a ground for the mark and does not prevent the mark when the factura was deleted or made of the wrong kind; until the owner marks a partly corrected factura "withdrawn", it stays in force and its lines stay taken (OR-116, OD-41). A presupuesto already replaced is no longer in force and gets no such mark, even if the owner deleted it in Holded; its record stays in the history as replaced (OD-35). A new document can then be made, with no limit on the number of such replacements: a presupuesto for the same version (after a restore, once the owner no longer has to choose between several confirmed presupuestos of the estimate, OD-44), a factura for the freed lines that are in the latest accepted version (OD-23). A presupuesto for another version needs no withdrawal: once confirmed, it replaces the one in force, which stays in the history (OR-113, OD-33, OD-34).

## Carried to later states

- The owner's decisions about rules that stood in this frame until
  2026-12-23, and the fuller text of R0-08, R0-10, R0-11, R0-19 and R0-28
  (`sources/owner_rules_20261223.md`): States 1, 2 and 4.
- The models of estimate, line, version, offer, catalogue and edition: State 1.
- The rounding rule, the tax rules and their control examples (brief §5): State 2.
- The operations, their action classes and data classes, and what replaces
  each operation of the running service (`sources/boundary_review_20261222.md`):
  States 5 and 6.
- The exact composition of the JSON snapshot given to «Documents» for the
  estimate document, beside OQ-04, and where the owner chooses the kind of file
  (OR-115): State 5.
- Whether the comments, the reasons and the note of a version go to «Documents»
  in a snapshot. OD-36 leaves this open, and the sources hold no binding
  decision on whether the client sees them: State 5.
