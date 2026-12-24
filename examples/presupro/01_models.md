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
within its estimate. A moved record that names another moved record names it
by the identifier that record has here.

An estimate moves with its lines, versions, client decisions and document
links (OR-40) and with whatever else the running service holds about it that
is a record of a model here, in whatever state that record is; offers and
proposals, decided or not, are among them (owner, 2026-12-24: the move is a
migration written for the data as it stands at that moment). Its comments do not move, and a moved version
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
from, with its applied price; the organisation fee; the tax mode; the calculated breakdown (M09); and the
version of the algorithm and the edition of the calculation rules it was made
with, so that it is reproducible later (R0-17). A copy of a line is a value
of its version: it has no identifier of its own and is told from the other
copies of that version by the line it names, whether or not that line still
exists. Beside the snapshot the version keeps the text of the comments that
explained its lines when it was fixed. That text is not part of the snapshot:
the snapshot never changes, and the text can be removed (OR-31). The client's
consent belongs to one version (R0-10).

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

None: a version is fixed and stays. The text of comments kept beside its
snapshot is removed when the owner clears the free text of the estimate
(OR-31).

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
from (R0-20). The source is the catalogue and the item in it the price was
taken from. For a price of a shop or of a reference book that is a catalogue
item (M15), and the edition is its catalogue edition (M11); for a price of
the owner's price list it is an own price item (M12), and the edition is the
revision of that item. With them the estimate opens and recalculates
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
book is loaded whole, edition by edition (M11): its items (M15) belong to its
editions, and the catalogue offers for pricing the items of the edition
loaded last. The owner's price list has no editions of the whole list: its
items (M12) belong to the list itself and are changed one by one, or many
at once from a file the owner prepared; either way each changed item gets its
own new revision, a file that repeats the list as it stands changes
nothing, and an item the file does not mention stays as it was: only the
owner archives an item (OR-36).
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
its catalogue, when it was loaded and its items (M15). An applied price names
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

## Model M12 — Own price item

### Meaning

One priced thing of the owner's price list: a material or a work with its
unit, its price and whether the price includes tax (R0-20). The owner and
the agent add and change it, and it is archived rather than deleted (OR-36).
It carries the code the owner gave it, by which a row of a loaded file finds
it, and a revision that grows with every change of its unit, its price or
its tax inclusion; archiving it and bringing it back do not change the
revision. An applied price names the item and that revision as its edition
(M08), and a newer revision allows proposing a replacement as a new
catalogue edition does (R0-20).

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

active ⇄ archived.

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
only the owner writes. A proposal made before a line was removed stands on an
earlier revision of the estimate; what becomes of it is the rule for a stale
proposal, State 2 (R0-22). A reason is free text, as a comment is: when the owner clears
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
text, the lines it explains, who wrote it and when. It names a line by its
identifier and stays when that line is removed: the reason of a removal
outlives the line. A version keeps beside
its snapshot the text of the comments that explained its lines when it was
fixed (M04). It is written without names and addresses (R0-02); the owner and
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

## Model M15 — Catalogue item

### Meaning

One priced thing as one edition of a shop's or a reference book's catalogue
holds it (R0-20): a material or a work with the supplier's code, its unit,
its price and whether the price includes tax, all as they were loaded with
that edition. The same supplier's code in a later edition of the catalogue
is the same thing to buy at its later price; that is how a new edition
allows proposing a replacement.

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
