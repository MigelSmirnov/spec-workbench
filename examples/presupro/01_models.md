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
which record here is a rule of the move, State 2 (OR-35).

An estimate moves with its zones, lines, versions, client answers, manual
marks, offers, proposals and document links; its comments do not move, and a
moved version has no fixed comments (OR-40).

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
status it had (OR-13). The owner deletes a draft, and a deleted draft no
longer exists; a linked or archived estimate is never deleted (OR-13).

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
  owner": the version whose difference the client refused, the client's
  earlier price, who set the mark, when, and its reason as text (OR-12).

The client side is the name, the material, the quantity, the unit, the
discount and the price and total calculated for the client. The internal
side is the applied price, the waste percentage and the markup percentage.

The current editor of the estimate adds, changes and removes it; only the
owner sets, corrects and removes the mark "borne by the owner". A proposal (M13), a comment (M14)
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
line. The current editor of the estimate sets, changes and removes it.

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
- the zones of the estimate as they stood, each with the identifier of the
  zone (M16), its name and its areas;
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
status changes by a client answer (M06) or a manual mark (M17) for the
version it presents, or by the publication of a newer offer of the same estimate.

### Identity

entity

### Identity evidence

- Substitution: two offers are two publications, each with its own document
  link and time of publication.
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

The owner and the agent connect it, disconnect it and load its editions; both
read it. The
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
  (M08). Its code and its name are corrected without a new revision; its
  kind never changes;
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
- its status, one of: waiting, accepted, rejected. Accepted means the owner
  accepted it and its changes were made in the working estimate; rejected
  means the estimate was left as it was;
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
taken from, the identifier of its zone (M16), and the facts of that line as they stood:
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
- Continuity: it has no life apart from its proposal; an edited reason
  (R0-37) gives another value in the same proposal.

### Source of truth

What the author of the proposal sent.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its proposal.

### Open questions

None.
