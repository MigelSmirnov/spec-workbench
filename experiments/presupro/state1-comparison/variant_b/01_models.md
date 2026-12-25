# State 1 — Domain models

## Model M01 — Estimate

### Meaning

The working estimate of one part of the work on an object: the plan the owner and the agent edit freely (R0-08). An object done in parts has one estimate for each part (OR-41). The product needs it because every version, offer and client answer is taken from one working estimate.

The owner or the agent creates a draft; the one who created it is its first editor (brief §8). The current editor changes its zones, lines and organisation fee. Only the owner links it to a project, sets its tax mode and the marks of that mode, hands it over, archives it and restores it (R0-23). The owner and the agent read it.

It carries:

- its label, which tells it from the other estimates of the same object and holds no name, address or fiscal data of a client (R0-02);
- who created it and when;
- the project number, once the owner links it to a Registry project;
- its zones (M16) and its lines (M02);
- its organisation fee (M03), when it has one;
- its tax mode, one of: 21 %, 10 %, no IVA (inversión del sujeto pasivo); a new estimate has 21 % (OR-18);
- for the mode 10 %, the owner's two marks: "a private person, a dwelling for own use" and "the house is older than two years" (brief §5);
- for the mode no IVA, the owner's two marks: "the customer acts as an entrepreneur or professional" and "the works are urbanisation, construction or rehabilitation under a direct contract" (brief §5);
- its current editor, the owner or the agent, and the number of that editor's assignment, which changes at every handover (R0-22);
- its revision, which grows with every saved change of its zones, lines, organisation fee or tax mode; a proposal and a reconciliation name the revision they were made on;
- its status, and for an archived one who archived it and when;
- for an estimate moved from the running service, the number it had there, as a reference to find it by (OR-35).

Each fact answers a decision in force: the label OR-41, the project number R0-07, the tax mode and its marks OR-18 and brief §5, the editor R0-22, the revision R0-26, the archive OR-13, the earlier number OR-35. None is kept for a later need.

Written once: who created it and when; the number it had in the running service. Who archived it and when is written at each archiving.

It holds its zones (M16), lines (M02) and organisation fee (M03). Versions (M04), proposals (M13) and comments (M14) name it. It names a Registry project by the project number.

It belongs to the one owner of the workstation; there is no tenant. Knowing its identifier gives no access: access is checked apart from it (R0-07). The project number is not anonymous while the project's record exists in Registry (R0-02). The identifier reaches the agent through the kernel.

### Identity

entity

### Identity evidence

- Substitution: No. Two estimates with equal lines are still two estimates, of different objects or of two parts of one object.
- Continuity: Yes. The estimate stays the same one while its lines change, when it is linked to a project, when its label changes and when it is archived (R0-07).
- Identified by: An identifier PresuPro mints when the draft is created; neither the client's name nor the address takes part in it, and linking, a new version and archiving keep it (R0-07). An estimate moved from the running service gets a new identifier in the same way (OR-35).

### Source of truth

PresuPro's own record.

### Lifecycle candidate

Statuses: draft, linked, archived. draft → linked when the owner links it to a project; linked → archived, and back from the archive to linked (OR-13). The owner deletes a draft, and a deleted draft no longer exists; a linked or archived estimate is never deleted (OR-13).

### Persistence candidate

Durable.

### Open questions

No question changes its identity. One question of the owner remains about a fact: whether the label is a number PresuPro gives, a name the owner writes, or both. The short names the agent gave to estimates in the running service are not moved (OR-35). The report of the one-time move is a result of that run, not a fact of an estimate; it gets no model here and its form is decided with the rule of the move in State 2 (OR-35).

## Model M02 — Estimate line

### Meaning

One position of an estimate: a material or a work the client pays for. Its client side is what the client sees; its internal side is the composition of its cost (OR-09). The product needs it because the total is calculated, explained and compared line by line (R0-15).

The current editor of the estimate adds, changes and removes it; only the owner sets and removes the mark "borne by the owner". A proposal (M13), a comment (M14) and a reconciliation of purchases name it (R0-26). The owner and the agent read it.

It carries:

- its zone (M16);
- its kind, one of: material, work;
- its name and, for a material, the material it uses;
- its quantity and unit;
- its applied price (M08);
- for a material, the mark "bought by the client": such a material does not enter the tax base (brief §5);
- its waste percentage, its markup percentage and its discount percentage, as the running core has them (the open question of the frame on the order of calculation);
- when its material was replaced, the material and the applied price it had before: the line stays the same line (OR-42);
- when the client refused a difference of this line, the mark "borne by the owner": the version whose difference the client refused, the client's earlier price, who set the mark, when, the category of its reason and its reason as text (OR-12).

The client side is the name, the material, the quantity, the unit, the discount and the price and total calculated for the client. The internal side is the applied price, the waste percentage and the markup percentage.

Zone OR-41; kind, name, quantity, unit and price R0-15; applied price R0-20; the mark of a material bought by the client brief §5; the earlier material OR-42 and OR-09; the mark "borne by the owner" OR-12; the category of a reason brief §4, which keeps categories after free text is cleared. The three percentages rest on the running core and on that open question only, and wait for the owner (see the open question).

Written once: who set the mark "borne by the owner" and when, for each setting. The line records no author of its own: the estimate's editor and revision say who changed it.

It belongs to one estimate (M01) and one zone (M16) and holds one applied price (M08). The organisation fee (M03), a proposed change (M20), a comment (M14) and a version line (M18) name it.

Its name and the reason of its mark are free text and hold no name or address of a client (R0-02). The internal side is not shown to the client (OR-09). The agent reads and edits it through the kernel (R0-37).

### Identity

entity

### Identity evidence

- Substitution: No. Two lines with the same material and quantity are two positions of the work; a reconciliation of purchases and a proposal name one of them, not either (R0-26).
- Continuity: Yes. The line stays the same position while its quantity, material and price change (OR-42); the difference between two versions is told line by line.
- Identified by: An identifier PresuPro mints when the line is added to the estimate; it is kept through every change of the line, and a version line (M18) keeps naming it after the line is removed.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

None of its own: a line is added, changed and removed with the working estimate. A removed line no longer exists; versions fixed while it was there keep their version lines (M18).

### Persistence candidate

Durable, as part of its estimate.

### Open questions

No question changes its identity. Two questions of the owner remain about facts: whether a line carries separate waste, markup and discount percentages or one ready price with at most a discount; and which categories a reason has.

## Model M03 — Organisation fee

### Meaning

The calculated line "organisation, a percentage of the base" that the client sees (OR-16). It is a condition agreed with the client, distinct from the markup inside a line.

The current editor of the estimate sets, changes and removes it. The owner and the agent read it; the client sees it as a line of the offer.

It carries the percentage and the lines (M02) it is taken from.

Both facts are named by OR-16: the percentage and its base are client conditions.

Nothing of its own: it is written with the estimate and fixed with a version.

It belongs to one estimate (M01), names lines (M02) of that estimate, and is copied into every version (M04) fixed from it.

It holds no sensitive fact of its own and is shown to the client by design (OR-16).

### Identity

value

### Identity evidence

- Substitution: Yes. A fee with the same percentage over the same lines is the same condition; nothing distinguishes two equal ones.
- Continuity: No. It has no life apart from its estimate; a changed percentage is another condition of the same estimate.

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

An immutable numbered snapshot of an estimate, made by an explicit action (R0-08). The client's consent belongs to one version (R0-10), and a document is made from one version.

The owner or the agent fixes it from the working estimate. Nobody changes it afterwards: an error is removed by a new version (R0-08). The owner and the agent read it; the owner publishes it and orders documents from it.

It carries:

- its estimate and its number within it;
- who fixed it, the owner or the agent, and when;
- the zones of the estimate as they stood, each with the identifier of the zone (M16) and its name;
- a version line (M18) for every line as it stood;
- the organisation fee (M03), the tax mode and the marks of that mode as they stood;
- the calculation breakdown (M09) calculated at the fixing;
- the version of the algorithm and the edition of the calculation rules it was calculated with (R0-17). Both are numbers the program's release carries; PresuPro keeps no separate record of a set of rules (OR-44);
- for a version moved from the running service, the mark that its sums were carried over: they are the sums as they were shown to the client or invoiced, and are not recalculated (OR-35).

The snapshot and its number R0-08; who fixed it R0-08; the kept inputs, calculated values and edition R0-17; the carried-over sums OR-35.

Everything in it is written once, at the fixing: who fixed it and when, and all it carries.

It belongs to one estimate (M01) and holds its version lines (M18). An offer (M05), a client answer (M06), a manual mark (M17), a document link (M07) and a fixed comment (M19) name it.

A snapshot of it crosses to the service «Documents» when the owner orders a document (R0-03); it holds no personal data (R0-02). Its number is shown to the client.

### Identity

entity

### Identity evidence

- Substitution: No. Two versions with equal content are two fixings; the client answered one of them, and a document was made for one of them.
- Continuity: Yes. A version never changes; later facts — an offer, a client answer, a manual mark, a document link, a fixed comment — name this one version.
- Identified by: Its estimate and its number, which PresuPro gives in order when the version is fixed. A moved version keeps the number it had within its estimate (OR-35).

### Source of truth

PresuPro's own record, issued once from the working estimate.

### Lifecycle candidate

None of its own: a version is fixed and stays. Whether it was published, accepted, refused or replaced is told by its offer (M05).

### Persistence candidate

Durable.

### Open questions

None.

## Model M05 — Offer

### Meaning

The fact that a version was published to the client (R0-08). Not every version becomes an offer. The product needs it to know which version the client is answering.

It is recorded when the service «Documents» confirms the publication the owner ordered; until then only the document link of that request exists (M07). Only the owner orders the publication (R0-23). The owner and the agent read it.

It carries:

- the version it presents;
- the document link (M07) of its publication;
- when it was published;
- its status, one of: waiting, accepted, refused, replaced (R0-08);
- when it left the status waiting.

The publication, its version and its statuses are named by R0-08; the document link by R0-03.

Written once: the version, the document link and when it was published.

It names one version (M04) and one document link (M07).

The published document lives in «Documents», beyond PresuPro's boundary; the offer holds only the link to it and no personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two offers are two publications, each with its own document link and time of publication.
- Continuity: Yes. The offer stays the same one while its status changes.
- Identified by: An identifier PresuPro mints when the publication is confirmed; it is kept through every change of status.

### Source of truth

PresuPro's own record of a publication the owner ordered; the service «Documents» carries the publication out (R0-03).

### Lifecycle candidate

Statuses: waiting, accepted, refused, replaced. waiting → accepted or refused; waiting, accepted or refused → replaced (R0-08). What moves an offer from one status to another is a rule of State 2.

### Persistence candidate

Durable.

### Open questions

None.

## Model M06 — Client answer

### Meaning

PresuPro's copy of the client's answer to one whole version, as the decisions service recorded it (R0-10, R0-11). The product needs it to know which version is agreed.

The agent or the owner carries it over from the decisions service. Nobody in PresuPro writes or changes its content (R0-11). The owner and the agent read it.

It carries:

- the identifier of the record in the decisions service;
- the version it answers;
- the outcome, one of: accepted, refused;
- when the client answered, as the decisions service says;
- when PresuPro copied it, and who carried it over, the owner or the agent.

The answer to a whole version R0-10; the copy and who carried it R0-11.

All of it is written once: the outcome, the times, and who carried it over.

It names one version (M04).

It crosses a trust boundary: it arrives from the decisions service. It carries the outcome and times only, no name of the client (R0-02).

### Identity

entity

### Identity evidence

- Substitution: No. Two answers with the same outcome are two records of the decisions service; each copy names one.
- Continuity: Yes, trivially: an answer is copied once and does not change.
- Identified by: The identifier the decisions service gave to its record; PresuPro mints none, and a moved answer keeps that identifier (OR-35).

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

The trace of a document the owner asked the service «Documents» to make from a version (R0-03). PresuPro keeps no document itself (R0-39); it needs the trace to show what was issued and to survive a lost answer (R0-21).

Only the owner requests a document (R0-23). The answer of «Documents» fills in the outcome. The owner and the agent read the link.

It carries:

- the version;
- the kind of document, one of: PDF, offer, Holded document;
- when the owner requested it;
- its status, one of: requested, confirmed, needs reconciliation, refused;
- once confirmed, the link to the document, its amount and its checksum, and when «Documents» answered (R0-21).

The request and its kinds R0-03; the kept outcome and the state "needs reconciliation" R0-21.

Written once: the version, the kind and when it was requested; then, once, the answer of «Documents».

It names one version (M04); an offer (M05) names it.

It crosses a trust boundary to «Documents»; the link it keeps opens a document that holds the client's data, which PresuPro itself does not hold (R0-02).

### Identity

entity

### Identity evidence

- Substitution: No. Two documents made from one version are two documents; each link names one.
- Continuity: Yes. The link stays the same one while the outcome of the request goes from unknown to known.
- Identified by: An identifier PresuPro mints when the owner hands the snapshot over; the repeated request carries the same identifier.

### Source of truth

The service «Documents» for the document; PresuPro for the fact that it was requested and what was answered.

### Lifecycle candidate

Statuses: requested, confirmed, needs reconciliation, refused. requested → confirmed or refused; requested → needs reconciliation, when the answer is lost; needs reconciliation → confirmed or refused (R0-21). The names "requested" and "refused" are the author's; R0-21 names "needs reconciliation" and a confirmed outcome. What a repeated request does is a rule of State 2.

### Persistence candidate

Durable.

### Open questions

None.

## Model M08 — Applied price

### Meaning

The values a line keeps when a price is chosen for it (R0-20). With them the estimate opens and recalculates after a catalogue is disconnected.

The current editor of the estimate applies it to a line; applying another price replaces it. The calculation reads it.

It carries:

- the price and its currency;
- the unit and the base quantity the price is given for;
- whether the price includes tax, one of: includes, does not include, unknown (brief §5);
- its source, one of three:
  - a catalogue item (M15): the applied price names the item and its catalogue edition (M11);
  - an own price item (M12): the applied price names the item and the revision of it that was applied;
  - entered by hand: the applied price names who entered it and when, and no catalogue.

Price, unit, tax basis, source and edition R0-20; currency and base quantity INV-04 of brief §6; the unknown tax inclusion brief §6. A price entered by hand rests on the running service only (see the open question).

All of it is written once, when the price is applied.

It belongs to one line (M02) and is copied into a version line (M18). It names a catalogue item (M15) with its edition (M11), or an own price item (M12) with its revision.

It is on the internal side of a line and is not shown to the client (OR-09).

### Identity

value

### Identity evidence

- Substitution: Yes. Two applied prices with equal values mean the same; nothing distinguishes them.
- Continuity: No. Applying another price replaces the value; it has no history of its own.

### Source of truth

An immutable observation: a copy taken at the moment of applying.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its line and of a version line.

### Open questions

It stays a value either way. One question of the owner remains about a fact: whether a price may be entered by hand into a line, with no item of the price list or of a catalogue behind it. R0-20 says an applied price keeps its source and edition; a price by hand has neither.

## Model M09 — Calculation breakdown

### Meaning

What the calculation core gives for an estimate, so that the owner sees which line changed the total (R0-15). With the same inputs, the same version of the algorithm and the same edition of the rules it is the same (R0-17).

The core calculates it after any change of the working estimate and at the fixing of a version. The owner and the agent read it; nobody writes it.

It carries:

- for every line, its internal cost, its price for the client and its total for the client;
- the amount of the organisation fee;
- the base;
- the share of materials in the base, shown in the mode 10 % and not shown in the mode no IVA (brief §5);
- the tax, at the rate of the tax mode;
- the total;
- the sum borne by the owner (OR-12).

The breakdown of the working estimate is the sum the frame calls "plan"; the breakdown kept in the last accepted version is the sum it calls "agreed" (R0-26).

Line totals and the total R0-15; the fee OR-16; base, tax and the share of materials brief §5; the sum borne by the owner OR-12.

In a version it is written once, at the fixing. For a moved version it holds the sums as they were, not recalculated (OR-35).

It is calculated from the lines (M02), their applied prices (M08), the organisation fee (M03) and the tax mode of an estimate (M01); a version (M04) keeps one.

It holds internal cost, which is not shown to the client (OR-09).

### Identity

value

### Identity evidence

- Substitution: Yes. Two breakdowns of the same inputs are equal and interchangeable.
- Continuity: No. A recalculation gives another breakdown; it does not continue the earlier one.

### Source of truth

A calculated projection: PresuPro's core calculates it from the estimate.

### Lifecycle candidate

None.

### Persistence candidate

Calculated on demand for the working estimate; durable as part of a version.

### Open questions

None.

## Model M10 — Supplier catalogue

### Meaning

One outside source of prices connected to PresuPro: the offers of a shop or a regional reference book (R0-20). The owner's own price list is not a catalogue of this model: it is the own price items (M12) themselves.

The owner and the agent connect it, disconnect it and load its editions; both read it.

It carries:

- its kind, one of: shop, reference book;
- its name;
- who first connected it and when;
- its status, one of: connected, disconnected.

Independent sources of two kinds, connected and disconnected, are named by R0-20.

Written once: who first connected it and when.

It holds its editions (M11).

Its content arrives from outside as a file and crosses a trust boundary at loading (R0-27). It holds no personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two catalogues with equal prices are still two sources; an applied price names the one it came from.
- Continuity: Yes. The catalogue stays the same source while its editions change and while it is disconnected and connected again.
- Identified by: An identifier PresuPro mints when the catalogue is first connected; disconnecting and connecting again keep it.

### Source of truth

An external authority: the supplier's publication, brought by the importer or by the owner (R0-27). PresuPro's own record says only that it is connected.

### Lifecycle candidate

Statuses: connected, disconnected. connected ⇄ disconnected (R0-20).

### Persistence candidate

Durable.

### Open questions

None.

## Model M11 — Catalogue edition

### Meaning

The prices of a supplier catalogue as one loaded file gave them (R0-20). An applied price names the edition it came from, so that an old estimate still says where its price came from.

The owner or the agent loads it, whole or not at all: a failed load leaves the previous edition in use (R0-20). Nobody changes it. The owner and the agent read it.

It carries:

- its catalogue (M10);
- the designation the supplier or the importer gave to the edition;
- who loaded it, the owner or the agent, and when;
- its items (M15).

The edition and its source are named by R0-20; who loaded it by R0-27.

All of it is written once, at loading: who loaded it and when, and its items.

It belongs to one catalogue (M10) and holds its items (M15); an applied price (M08) names it.

It arrives from outside as a file and crosses a trust boundary at loading. It holds no personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two editions with equal prices are two publications; an applied price names one.
- Continuity: Yes, trivially: an edition does not change after it is loaded.
- Identified by: Its catalogue and the order in which PresuPro loaded it; nothing changes it afterwards.

### Source of truth

An external authority: the file prepared by the importer or by the owner (R0-20).

### Lifecycle candidate

None: loaded whole, or not at all.

### Persistence candidate

Durable.

### Open questions

None.

## Model M12 — Own price item

### Meaning

One priced thing of the owner's price list: a material or a work at the owner's price (R0-20). The product needs it because the owner prices most lines from this list.

The owner and the agent add and change it, one by one or by a loaded file (OR-43); only the owner archives it and brings it back (OR-36). Both read it when they choose a price.

It carries:

- the code the owner gave it, by which a row of a loaded file names it (the author's reading of OR-43);
- its kind, one of: material, work;
- its name;
- its unit, its price and whether the price includes tax;
- its revision; an applied price names the item and the revision applied (M08);
- who added it and when;
- its status, one of: active, archived, and for an archived one who archived it and when.

The editable price list R0-20; loading it whole OR-43; archiving OR-36; the revision R0-20, since an applied price keeps its edition. The owner's code is the author's reading of OR-43, not the owner's words.

Written once: who added it and when. Who archived it and when is written at each archiving.

An applied price (M08) names it with its revision.

It holds the owner's prices. Whether an item is handed to the public estimator is the owner's choice (R0-28); PresuPro sends nothing there itself.

### Identity

entity

### Identity evidence

- Substitution: No. Two items with the same price are different things to buy.
- Continuity: Yes. An item stays the same thing while its price changes and after it is archived.
- Identified by: An identifier PresuPro mints when the item is added; a change of price, name or status keeps it.

### Source of truth

PresuPro's own record.

### Lifecycle candidate

Statuses: active, archived. active ⇄ archived (OR-36); an item is never deleted. Which changes raise the revision is a rule of State 2.

### Persistence candidate

Durable.

### Open questions

Two questions of the owner remain, and the first touches continuity. When a loaded file brings another code or name for a known item: is it the same item with its earlier code and name kept, the same item without them, or a new item? And what goes into the public edition of the price list the owner hands over as a file (R0-28): every item, the items the owner marked, or marked items at separate public prices? The second decides whether an item carries a public mark and a public price.

## Model M13 — Proposal

### Meaning

A proposed change of the working estimate that changes nothing until the owner decides (R0-22). The product needs it so that one who is not the current editor, or a reconciliation of purchases, can suggest a change.

The owner, the agent and Cabinet's reconciliation of purchases make one (R0-26); the owner and the agent read it; only the owner decides it. It proposes nothing about the facts of the estimate that only the owner writes.

It carries:

- its estimate and the revision of it the proposal was made on;
- its author, one of: the owner, the agent, a reconciliation of purchases (R0-26);
- when it was made;
- its proposed changes (M20);
- its status, one of: waiting, accepted, rejected;
- when the owner decided.

The proposal and the owner's decision R0-22; the reconciliation as an author and the revision it was made on R0-26. The status rejected rests on the author's reading (see the open question).

Written once: its author, when it was made, the revision it was made on and its changes; then, once, when the owner decided.

It names one estimate (M01) and holds its proposed changes (M20).

One made by a reconciliation arrives from Cabinet and crosses a trust boundary (R0-26). Its reasons are free text without names and addresses (R0-02).

### Identity

entity

### Identity evidence

- Substitution: No. Two proposals of the same change are two proposals; the owner decides on one.
- Continuity: Yes. The proposal stays the same one from the moment it is made to the owner's decision on it.
- Identified by: An identifier PresuPro mints when the proposal is recorded; the decision keeps it.

### Source of truth

PresuPro's own record of what its author sent.

### Lifecycle candidate

Statuses: waiting, accepted, rejected. waiting → accepted or rejected. What accepting does to the estimate, and what happens to a proposal made on a revision that has since changed, are rules of State 2.

### Persistence candidate

Durable.

### Open questions

No question changes its identity. One question of the owner remains about a fact: whether a declined proposal is kept as rejected, or is simply removed.

## Model M14 — Comment

### Meaning

A free text that explains a change of one or several lines of one estimate (OR-12). The owner needs it to remember later why a line changed.

The owner and the agent write, read and edit it (R0-37); the owner deletes the comments of an estimate by clearing its free text (OR-31).

It carries:

- its estimate;
- its text;
- the lines (M02) it explains, named by their identifiers;
- who wrote it and when.

A comment that may explain several lines is named by OR-12; its author by R0-37.

Written once: who wrote it and when.

It names one estimate (M01) and one or several of its lines (M02); a fixed comment (M19) copies it.

It is free text: it is written without names and addresses, and the window reminds of that at entry (R0-02). The agent reads and edits it (R0-37, which replaces the earlier ban of brief §1). Comments of the running service are not moved, because they may hold names and addresses (OR-40).

### Identity

entity

### Identity evidence

- Substitution: No. Two comments with the same text on different lines explain different changes.
- Continuity: Yes. A comment stays the same one while its text is edited and while lines are added to those it explains.
- Identified by: An identifier PresuPro mints when the comment is written; editing keeps it.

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

One priced thing as one edition of a supplier catalogue holds it (R0-20). The same supplier's code in a later edition of the catalogue is the same thing to buy at its later price.

Nobody changes it: it arrives with its edition. The owner and the agent read it when they choose a price.

It carries:

- its edition (M11);
- the supplier's code;
- its kind, one of: material, work;
- its name;
- its unit and base quantity, its price and currency, and whether the price includes tax, one of: includes, does not include, unknown (brief §5).

The facts are those an applied price must be able to copy (R0-20, brief §6).

All of it is written once, with its edition.

It belongs to one edition (M11); an applied price (M08) names it.

It arrives from outside with its edition. It holds no personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two items with the same price are different things to buy; the same thing in two editions is two records, each with its own price.
- Continuity: Yes, trivially: an item does not change after its edition is loaded.
- Identified by: Its edition and the supplier's own code; nothing changes it afterwards.

### Source of truth

An external authority: the supplier's publication, brought as the file of its edition (M11).

### Lifecycle candidate

None: loaded with its edition.

### Persistence candidate

Durable, as part of its edition.

### Open questions

None.

## Model M16 — Zone

### Meaning

A named group of the lines of one estimate, such as a room. Zones only group lines (OR-41).

The current editor of the estimate adds, renames and removes it. The owner and the agent read it. A client does not accept or refuse a zone: consent covers the whole version (R0-10).

It carries its estimate and its name, which holds no name or address of a client (R0-02). Every line belongs to one zone.

Grouping is all OR-41 asks of a zone; it carries nothing else.

Nothing of its own: the estimate's editor and revision say who changed it.

It belongs to one estimate (M01); lines (M02) name it, and a version (M04) keeps its identifier and name as they stood.

Its name is free text and holds no name or address of a client (R0-02).

### Identity

entity

### Identity evidence

- Substitution: No. Two zones with the same name in one estimate are two groups; a line belongs to one of them.
- Continuity: Yes. The zone stays the same group while it is renamed and while lines are added to it and removed from it.
- Identified by: An identifier PresuPro mints when the zone is added; renaming keeps it.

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

The owner's own record that the client accepted or refused one whole version outside the portal (OR-30). It is a separate kind of record from a client answer (M06) (R0-11).

Only the owner makes it (R0-23); the owner and the agent read it. Nobody changes it.

It carries:

- the version;
- the outcome, one of: accepted, refused;
- the channel by which the client told the owner, one of: telephone, WhatsApp, in person;
- the date of the client's decision, as the owner states it;
- when the owner recorded the mark.

The mark and its two outcomes are named by OR-30; that it is kept apart from the client's own answer by R0-11.

All of it is written once, by the owner.

It names one version (M04).

Only the owner may make it (R0-23). It names no client: the channel and the date only.

### Identity

entity

### Identity evidence

- Substitution: No. Two marks with the same outcome are two acts of the owner; a mark and a client answer of the same outcome are two records, and both are kept.
- Continuity: Yes, trivially: a mark is recorded once and does not change.
- Identified by: An identifier PresuPro mints when the mark is recorded.

### Source of truth

PresuPro's own record of the owner's action in the window.

### Lifecycle candidate

None: recorded once.

### Persistence candidate

Durable.

### Open questions

None.

## Model M18 — Version line

### Meaning

The copy of one estimate line inside a version, as the line stood when the version was fixed (R0-08). The version needs it because the line itself goes on changing or is removed.

It is made when a version is fixed and never changes. The owner and the agent read it with its version.

It carries the identifier of the line (M02) it was taken from, the identifier of its zone (M16), and the facts of that line as they stood: kind, name, material, quantity, unit, applied price (M08), the mark "bought by the client", the waste, markup and discount percentages, the earlier material and applied price of a replaced material, and the mark "borne by the owner" with the category of its reason and without the reason's text. The text is kept as a fixed comment (M19). The line it names may no longer exist.

A fixed version keeps its inputs (R0-17); the reason's text is kept apart so that it can be cleared without touching the version (OR-31).

All of it is written once, at the fixing.

It belongs to one version (M04), names the line (M02) and the zone (M16) it was taken from, and holds a copy of an applied price (M08).

It holds the internal side of a line, which is not shown to the client (OR-09), and no free text of a reason.

### Identity

value

### Identity evidence

- Substitution: Yes. Within one version a copy is told from the others by the line it names; two copies with all facts equal mean the same.
- Continuity: No. It never changes and has no life apart from its version.

### Source of truth

An immutable observation: a copy taken when the version is fixed.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its version.

### Open questions

It stays a value either way; the open question on the percentages of a line (M02) decides which of them it copies.

## Model M19 — Fixed comment

### Meaning

The free text that explained lines of a version when it was fixed, kept so that the version can be read with its explanations and so that the text can be removed without touching the version (OR-31).

It is made when a version is fixed. Nobody edits it. The owner deletes the fixed comments of an estimate by clearing its free text (OR-31). The owner and the agent read it (R0-37).

It carries:

- its version (M04);
- the text as it stood;
- the lines it explained, named by their identifiers;
- what it copies: a comment (M14), or the reason of a mark "borne by the owner" of a line (M02).

OR-31 asks that clearing free text reach fixed versions while lines, prices, versions and sums stay; that needs the text to be a record apart from the version.

All of it is written once, at the fixing.

It names one version (M04) and lines (M02) by their identifiers, and copies a comment (M14) or the reason of a line's mark (M02).

It is free text, written without names and addresses (R0-02); the owner can clear it (OR-31). A moved version has no fixed comments (OR-40).

### Identity

entity

### Identity evidence

- Substitution: No. Two fixed comments with the same text in two versions are two records; clearing removes each.
- Continuity: Yes. It does not change from the fixing to its deletion.
- Identified by: An identifier PresuPro mints when the version is fixed; nothing changes it afterwards.

### Source of truth

An immutable observation: a copy taken when the version is fixed.

### Lifecycle candidate

None: copied once, and deleted.

### Persistence candidate

Durable.

### Open questions

None.

## Model M20 — Proposed change

### Meaning

One change a proposal (M13) proposes for the working estimate. The owner reads it to decide on the proposal.

The author of the proposal writes it with the proposal. The owner and the agent read it and edit its reason (R0-37).

It carries the category of its reason, its reason as text, and one of three contents:

- add a line: the zone and the facts of the line to add, as a line (M02) carries them;
- remove a line: the line (M02) to remove;
- change a line: the line (M02) and the new values of its facts that change.

A change may carry a reason (OR-12); the categories of reasons stay after free text is cleared (brief §4). The three contents are what the current editor can do to lines (R0-22); a proposal reaches no further.

Its content is written once, with the proposal; only the reason is edited afterwards.

It belongs to one proposal (M13) and names a line (M02) or a zone (M16) of the proposal's estimate.

Its reason is free text, written without names and addresses (R0-02), and is removed when the owner clears the free text of the estimate (OR-31); the category stays.

### Identity

value

### Identity evidence

- Substitution: Yes. Two equal changes in one proposal mean the same.
- Continuity: No. It has no life apart from its proposal; an edited reason (R0-37) gives another value in the same proposal.

### Source of truth

PresuPro's own record of what the author of the proposal sent, with its reason as it was last edited.

### Lifecycle candidate

None.

### Persistence candidate

Durable, as part of its proposal.

### Open questions

It stays a value either way. One question of the owner remains about a fact: which categories a reason has, and whether the owner may add to them.
