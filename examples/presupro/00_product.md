# State 0 — PresuPro product boundary

## Status

Draft for the owner's acceptance, rewritten on 2026-12-22 in the form of a
State 0 frame and repaired on 2026-12-23 after question round round-01. Not
accepted: the round is not closed, and the owner has not accepted the frame
as a whole.

Sources, in order of authority:

1. The owner's requirements and decisions of 2026-12-08 and 2026-12-09,
   `experiments/presupro/PRODUCT_BRIEF.md`, cited as brief §n.
2. The owner's decisions of 2026-12-22, taken in the session that produced
   this frame (R0-24 to R0-29), and of 2026-12-23 on round-01 (R0-30 to
   R0-36). Where they differ from the brief they are later and prevail; each
   says what it replaces.
3. `sources/requirements_20261201.md` and `sources/boundary_review_20261222.md`:
   what the running service does. Evidence, not norm. The earlier
   specification of the running service is excluded from the sources (R0-24).

A decision below records what the owner decided about the product. Models,
rules of calculation, operations and contracts belong to the later states and
are not decided here.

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
| Agent, through Cabinet Kernel | A machine actor. Reaches PresuPro only through Kernel, which calls PresuPro's declared operations and stops for the owner's approval where the class of the action requires it. Trusted for calculation data of the estimates it is given, never for personal data or free text (R0-05, R0-32). |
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
| create a draft estimate without an object | owner; agent | the draft with its permanent identity (R0-07); its creator is its editor | a failed save is shown, and the entered change is kept for a retry in the session (R0-21) |
| link a draft to a Registry project | owner | the same estimate, now tied to the project number; versioning starts | a repeated link of the same draft leaves one estimate; an unknown or archived project is refused; a project that already has an estimate is refused, and both estimates stay as they were (R0-08) |
| edit the working estimate: quantity, material, price, conditions of calculation | the current editor (R0-22) | the changed lines, the plan, the base, the tax and the total; the effect of a tax mode is shown before a version is fixed | a change from one who is not the current editor, or made on a stale revision, is refused and may be returned as a proposal (R0-22) |
| hand editing to the agent or take it back | owner | one editor per estimate, shown to both | the owner's unsaved input in the window stops the handover until the owner saves it or stays in editing; a command of the previous editor that arrives after the handover is refused and does not alter the estimate |
| propose a change without editing | owner; agent | the proposal with the original, the current and the proposed value | applying it to the current estimate needs the owner's decision |
| connect, disconnect or update a price catalogue | owner; agent | the catalogue's edition is available for pricing, beside the owner's own price list | an interrupted or malformed load leaves the previous edition in use; a disconnected catalogue leaves applied prices as they are (R0-20) |
| add or change an item of the owner's price list | owner; agent (R0-36) | the item with its price, unit and tax basis, available for pricing | a failed save is shown and the previous item stays (R0-21) |
| archive an item of the owner's price list, or bring it back | owner only (R0-36) | an archived item is no longer offered for new lines and stays in the history; estimates that applied it are unchanged (R0-20) | — refused for anyone but the owner |
| compare prices and apply one to a line | comparing: owner and agent; applying: the current editor (R0-22) | the source, the unit, whether the price includes tax, and the difference from the applied price | a price whose tax basis is unknown is marked for clarification and is not compared by base |
| read the plan of an object for a reconciliation of purchases | agent; owner | the lines of the working estimate and the revision they were read at (R0-26) | — a read; an unknown project is refused |
| take the result of a reconciliation of purchases | agent; owner | a proposed change of the working estimate: replacements, changed prices and quantities, each with its reason | a result made on a stale revision is refused and must be made again (R0-26) |
| fix a version | owner; agent, for comparison only | an immutable numbered snapshot with its lines, applied prices and totals, reproducible later (R0-17) | a repeated command returns the one version; a fixed version is never corrected, a new one replaces it (R0-08) |
| compare two versions | owner; agent | the difference by line and in the total, with the reasons recorded | — a read; an unknown version is refused |
| see what was agreed and what the plan is for an object | owner; agent | "agreed" is the last version the client accepted, by an answer or by the owner's manual mark; "plan" is the working estimate; the difference is shown by line with its reasons (R0-10) | while no version is accepted, "agreed" is shown as absent and nothing stands in for it |
| hand a version snapshot to «Documents» for a PDF, an offer or a Holded document | owner only (R0-23) | the link to the document, its amount and checksum, kept at the version | a lost answer leaves the state "needs reconciliation"; a repeat starts the reconciliation, never a second document (R0-21). A snapshot for Holded is refused for a version that is not accepted, whether by the client's answer or by the owner's manual mark (R0-10) |
| record the client's decision on an offer | agent, by carrying it from the decisions service; owner, by a manual mark with its channel and date | acceptance or refusal of the whole version, kept with its source (R0-30) | a repeated delivery creates no second decision; an answer to a replaced offer is refused (R0-11) |
| mark a refused difference as borne by the owner | owner only | the line keeps the client's earlier price and the internal actual one; the object shows the sum borne by the owner (R0-12) | — refused for anyone but the owner |
| choose the tax mode of an estimate | owner only | the mode and its effect on the total; a fixed version keeps the mode it was fixed with (R0-18) | a command of the agent to change the mode is refused |
| hand the public edition of the price list to the public estimator | owner only (R0-28) | a file with the public edition, written where the owner chooses | a failed write is shown and leaves no partial file |
| move the estimates of the running service into the new PresuPro | owner only, once (R0-35) | the moved estimates with their earlier sums, and a report of which estimates moved and which did not, each with its reason | an estimate that cannot be moved is named in the report and stays in the running service untouched; a repeated run moves nothing twice |
| archive and restore an estimate; delete an unlinked draft | owner | an archived estimate keeps its history and can be restored; only a draft without an object is deleted | deleting a linked estimate is refused (R0-13) |
| clear the free text of an estimate | owner | comments and reasons are removed from the working estimate and from its fixed versions; lines, prices, versions and sums stay (R0-31) | — refused for anyone but the owner |
| restore from a backup copy | owner | the whole store as of the copy's date (R0-19) | a copy that cannot be read is refused and the current store stays; the outcome of an outside action newer than the copy is reconciled with its receiver before anything is sent again (R0-19) |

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

### R0-05 — PresuPro checks its caller itself (brief §1)

PresuPro checks the caller's token and tells the owner's window from Kernel
acting for the agent. It enforces the agent's rights (R0-23). A Kernel token
never receives personal data or free text (R0-32), whatever classes a scenario
declares.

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
published to the client, with its own status. Not every version becomes an
offer. An offer waits for the client's decision and ends accepted, refused or
replaced; it is replaced when a newer offer of the same estimate is
published, whatever its state then. The lines, prices and sums of a fixed
version are never corrected: an error is repaired by a new version. Edits
between two fixings spend no version numbers. The brief's fourth entity, the journal of
purchases, is not PresuPro's (R0-26).

### R0-09 — A line has a client side and an internal side (brief §3)

The client side is the name, material, quantity, price and total the client
sees. The internal side is the composition of cost. A change of the client
side is a departure from the accepted offer; a change of the internal side
alone is not presented to the client. A replaced material is recorded as
"was, became".

### R0-10 — The client's consent belongs to a fixed version (brief §3, INV-01)

Consent is tied to one fixed version. Recalculation and any change of the
working estimate leave the accepted version as it was. A change of the client
side (R0-09) reaches the client only as a new offer, which gets its own
decision. An answer covers the whole version. Until a new consent the last
accepted version stands. A snapshot for a Holded document is given only for
an accepted version, whether accepted by the client's answer or by the
owner's manual mark.

### R0-11 — The decisions service is the source of consent (brief §3)

The client only reads in the portal and answers in the decisions service,
which keeps the first record. PresuPro keeps a copy that names that record
and the exact version. The client's decision has two channels: the client's
answer, and the owner's manual mark with its channel and date, kept as a
separate kind of record (R0-30). Silence is not consent: "waiting" has no
time limit and is closed by an answer, a manual mark or a replacing offer. The agent may carry
decisions over; it cannot create or change one.

### R0-12 — Reasons, and a refusal as an ordinary outcome (brief §4)

A change may carry a reason and a comment; one comment may explain several
lines. When the client refuses a difference, the last accepted version stays
agreed, the line keeps the client's earlier price and the internal actual
one, and is marked as borne by the owner with its reason. The object shows
the sum borne by the owner.

### R0-13 — A linked estimate is archived, never deleted (brief §4)

A linked estimate is archived and can be restored; the archive also serves
the analysis of estimates that did not go through. Only a draft without an
object is deleted directly, and only by the owner.

### R0-14 — Erasing a project is the owner's review (brief §4)

PresuPro keeps no retention terms of its own. The owner erases a project in
Registry and in «Documents»; the estimate, free of personal data, stays for
analysis. At the owner's wish the free text of an estimate is cleared
(R0-31).

### R0-15 — PresuPro's own calculation core (owner, brief §5)

The calculation core is PresuPro's own. It recalculates an estimate after any
change of volume, composition or price and shows which line changed the
total. Rounding follows the owner's rule of brief §5; the rule and its
control examples are stated in State 2.

### R0-16 — The organisation fee is a line the client sees (brief §5)

The core has a calculated line "organisation, a percentage of the base" that
keeps the percentage and the lines it is taken from. It is distinct from a
markup included in a line's price. The percentage and its base are client
conditions.

### R0-17 — A calculation is reproducible (brief §5, INV-02)

With the same inputs, version of the algorithm and edition of the rules the
core gives the same breakdown, rounding and total. A fixed version keeps its
calculated values, its inputs and the edition applied; an update of a
catalogue or of the algorithm does not rewrite it.

### R0-18 — The tax mode is a property of the estimate, set by the owner (brief §5)

The mode is 21 %, 10 % or "no IVA, inversión del sujeto pasivo"; the default
is 21 %. The owner sets the mode; the core does not verify the facts that
allow it. When a version would carry the share of materials
over the threshold, the core shows the new rate and the difference before the
version is fixed. A fixed version keeps its mode.

### R0-19 — One local store, saved whole, with backups (owner, brief §5)

All of PresuPro's data lives in one directory on the workstation, in a
SQLite store the owner chose. Related changes are saved together: after an
interruption either the earlier or the complete new revision opens. Backup
copies are taken hourly when there are changes and at closing; the tolerated
loss on a disk failure is one hour of work. A copy that could not be taken is
shown to the owner.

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
client's decision, clears free text, hands out the public edition of the
price list, issues the client's PDF, creates a Holded document, chooses the tax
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
projects move, as R0-35 says.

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

The public estimator has its own calculation by packages. The owner hands it
the public edition of the price list as a file; PresuPro sends nothing to it.
A copy of the working PresuPro on a public server is not part of this
product.

### R0-29 — The agent edits the working estimate without the owner's approval of each edit (owner, 2026-12-22)

While the agent is the editor (R0-22) its edits of the working estimate are
draft writes and need no approval. The stop for approval at every edit, made
by hand in the running service on 2026-12-06, is not carried over (R0-24).

### R0-30 — The owner's manual mark records acceptance or refusal (owner, 2026-12-23)

A client may accept or refuse outside the portal, by telephone for one. The
owner's manual mark records either, with its channel and date. This repairs
R0-11 and R0-23 as first written, which named consent only.

### R0-31 — Clearing free text reaches fixed versions (owner, 2026-12-23)

Clearing removes comments and reasons from the working estimate and from its
fixed versions: protection of data comes before the keeping of text. It is the
one change a fixed version admits; its lines, prices and sums stay (R0-08).

### R0-32 — Free text is comments and reasons, nothing else (owner, 2026-12-23)

The free text the agent never receives is the comments and the reasons. The
names of lines and materials are calculation data, and the agent reads them:
without them it cannot calculate.

### R0-33 — Without the platform the window works as the owner (owner, 2026-12-23)

When the platform is unavailable, the PresuPro window on the workstation
works as the owner, on the strength of the login to the workstation. The
agent does not reach PresuPro then, since it comes only through Kernel.
Calculating, editing, fixing and comparing versions and working with loaded
catalogues go on. An action that needs another service — linking to a
project, a snapshot to «Documents», carrying a client's decision over — is
refused with the service named.

### R0-34 — The agent reaches PresuPro only through the platform (owner, 2026-12-23)

The agent runs on its own machine, has no access to the platform's code or
data, and talks to the platform through the server. Kernel is its only way
into PresuPro. The direct tool surface and the chat in the window of the
running service belong to its earlier arrangement and are not carried over
(R0-24).

### R0-35 — How existing estimates move (owner, 2026-12-23)

The owner starts the move, once. Sums already shown to a client or invoiced
move as they were and are not recalculated, even where the new calculation
would give another figure. A moved estimate gets a new identity (R0-07) and
keeps its earlier number as a reference to be found by. The short names the
agent gave to estimates are not moved (R0-34). The move ends with a report of
what moved and what did not, each with its reason.

### R0-36 — The owner's price list: items are archived, never deleted (owner, 2026-12-23)

The owner and the agent add and change items of the owner's price list: it is
working data that does not leave the workstation. An item that is no longer
needed is archived, not deleted: it is no longer offered for new lines and
stays in the history. Estimates that applied it keep their applied values
(R0-20). Only the owner archives an item and brings it back.

## Explicit exclusions

- A journal of purchases, suppliers' invoices and their reconciliation (R0-26).
- Building or keeping a client's PDF, sending to Holded, publishing an offer (R0-03).
- Calls to shops and to anything else on the internet (R0-27).
- The public estimator and its calculation by packages (R0-28).
- Any name, address or fiscal data of a client (R0-02).
- The mode "costs by receipts plus a percentage" (brief §5).
- Retention terms of PresuPro's own (R0-14).
- A direct tool surface for the agent and a chat in the window (R0-34).

## Open questions

- OQ-01 What is presented to the client when a line consumes part of a pack: the consumed quantity or the full pack (brief §5, T1)?
- OQ-02 In what order do price, waste, discount, markup and tax apply to a line, and is there one canonical total of a line? The owner gives a control example (brief §9).
- OQ-03 Which conditions of retention and of presenting changes apply by territory and kind of client, business clients included? The consultation with the gestor is postponed; the defaults of brief §9 are not legally checked.
- OQ-04 What must a version snapshot carry so that «Documents» can make a Holded document in the mode "inversión del sujeto pasivo"? To be checked on a test receiver only.
- OQ-05 Which properties of the installation are already met: disk encryption, the old Registry on the public server switched off, values kept earlier by Kernel, Kernel's own check of a data class? They need evidence apart from the design.
- OQ-06 Which scenarios built on the home server use PresuPro? They are not visible from the Factory; the server's agent lists them without client data.
- OQ-07 How does Cabinet name a line of the plan when it reconciles a purchase, and where does the owner see "spent" beside "agreed" and "plan": in the PresuPro window, read from Cabinet for showing, or only in the reconciliation?
- OQ-09 Does an internal spreadsheet export of an estimate stay in PresuPro, without the client, move to «Documents», or go? And is it confirmed that without the platform the owner gets no PDF?
- OQ-10 When a Holded document made for a version is deleted or was made of the wrong kind, does its link at the version get the outcome "withdrawn", and who sets it, so that a new document can be made for the same version?

## Carried to later states

- The models of estimate, line, version, offer, catalogue and edition: State 1.
- The rounding rule, the tax rules and their control examples (brief §5): State 2.
- The operations, their action classes and data classes, and what replaces
  each operation of the running service (`sources/boundary_review_20261222.md`):
  States 5 and 6.
