# State 1 — Domain models

## Model M01 — Estimate

### Meaning

An estimate is the owner's calculation of one part of the work on an object, kept under a permanent identity from the moment its draft is created. It holds the working state that is edited freely: its lines, its tax mode, its editor and its link to a Registry project. The product needs it as the thing that is drafted, linked, edited, fixed into versions, archived and found again; "agreed" and "plan" are told for each estimate.

Created by "create a draft estimate without an object" (owner; agent) and by the one-time move of the existing estimates (owner). The move brings an estimate with its lines and fee line, its fixed versions, the client's decisions on them and the links to issued documents, where a link or number that holds the earlier number or the client's data is replaced by an anonymised reference (OD-43); old comments and the notes of the versions do not move (OR-40, OR-70). Changed by: linking the draft to a Registry project, changing or removing that link (owner; OR-67); editing its lines (the current editor), which advances the revision; handing editing to the agent or taking it back (owner); choosing the tax mode and its marks (owner only); archiving and restoring (owner). Deleted only as a draft without an object, by the owner. Read by the owner and the agent, by the calculation core, by fixing a version, by comparison and by giving the plan to a reconciliation of purchases.

- F01: estimate identity: permanent and free of personal data (decision: R0-07)
- F02: project number: the number Registry gives the object's project; absent while the estimate is a draft (decision: R0-02)
- F03: part of work: a designation of the part of the object's work this estimate covers, written without names and addresses (inference: R0-08 and OR-41 give one object several estimates, one for each part of the work, so the owner has to tell them apart; the sources name no fact for it)
- F04: tax mode: 21 %, 10 % or no IVA (inversión del sujeto pasivo) (decision: OR-18)
- F05: marks behind the tax mode, set by the owner: "private person, dwelling for own use" and "house older than two years" for 10 %; "the client acts as an entrepreneur or professional" and "the works are urbanisation, construction or rehabilitation under a direct contract" for no IVA (decision: brief §5)
- F06: revision: the technical revision of the working estimate that guards concurrent edits (decision: brief §3)
- F07: current editor: the owner or the agent (decision: R0-22)
- F08: editor assignment number: the kept number of the confirmed assignment of the editor, changed at every handover (decision: brief §8)
- F09: archived mark (decision: OR-13)
- F10: reference to the earlier number: an anonymised reference kept in place of the number the estimate had in the running service, which may hold the client's name and address and does not come into PresuPro; each moved estimate has its own, so one reference stands for one estimate; the table that joins the reference to the earlier number and the project number stays on the home server, outside PresuPro, and the owner searches by an earlier number through it: if estimates of two projects had the same number, the search shows both; only on a moved estimate (decision: OR-101, OD-39)
- F11: created by: the owner or the agent; the creator is the first editor. A moved estimate is created by the owner, who starts the move (OR-35), and the owner is its first editor (decision: brief §8)

Written once: the identity and who created the draft, at creation; the anonymised reference to the earlier number, at the move. The sources name no date of creation and no record of who archived an estimate or why, so none is carried.

Has lines (M02) and at most one organisation fee line (M03), explanations (M05), proposals (M06) and versions (M07). Refers to one Registry project by its number; a project may hold several estimates (R0-08).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). The identity is addressable by the owner's window and by Kernel acting for the agent. The model has no field for personal data; the project number is not anonymous while Registry holds the project (R0-02). The part of work is text typed by a person and is written without names and addresses (R0-02); a name or any other personal data typed there against this is not caught, which is an engineering reading of OR-96. The tax mode and its marks are the owner's alone to set (R0-23).

### Identity

entity

### Identity evidence

- Substitution: No. Two estimates with equal lines and sums are still two estimates: each has its own versions, client decisions and documents, and they may belong to different objects.
- Continuity: Yes. Linking, a changed or removed link (OR-67), renaming of the object in Registry, editing, a new version, a handover of editing and archiving leave it the same estimate (R0-07).
- Identified by: PresuPro mints the identity when the draft is created, from nothing personal: neither the client's name nor the address takes part (R0-07). A moved estimate gets a new identity minted the same way at the move and carries an anonymised reference in place of its earlier number (OR-101); the reference is not its identity. Linking, renaming, new versions and archiving keep the identity.

Author checks (not product rules):
- S1-05 Separation: It holds the identity, the link, the tax mode, the editor switch and the archive mark. They are changed by different actions, but each is one fact of the one estimate with no life or history of its own that the sources ask for, so they stay together. What is addressed and changed on its own is separate: lines (M02), organisation fee lines (M03), explanations (M05), proposals (M06) and versions (M07). The editor assignment was weighed as a model of its own and kept here: the sources ask for the current editor and the current assignment number, not for a history of handovers.
- S1-06 Structure: No. The tax mode is a closed vocabulary, the marks are four named marks, the editor is one of two. The part of work is one designation, not a container.
- S1-11 Projection: No, it is a primary record. The total of the working estimate, the sums "agreed" and "plan" and the sum borne by the owner are calculated from lines, versions and decisions and are not facts of this model.

### Source of truth

The product's own record. Registry is the authority for the project number and for the object and client behind it; PresuPro keeps the number only (R0-02).

### Lifecycle candidate

Draft (no project number) to linked (a project number is set). A linked estimate is archived and can be restored (OR-13). A draft without an object can be deleted (OR-13). Tax mode: 21 %, 10 %, no IVA; the default is 21 % (OR-18). Editor: owner, agent (R0-22). A draft without an object is not archived (OR-68). The link can be changed or removed (OR-67); an estimate whose link is removed is a draft again, which is an engineering reading.

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M02 — Estimate line

### Meaning

One position of the working estimate: what is done or supplied, in what quantity and at what price. It has a client side, which is what the client sees, and an internal side, which is the owner's cost. The product needs it to calculate the estimate, to show which line changed the total and to compare versions line by line.

Created by editing the working estimate (the current editor: owner or agent) and by the one-time move. Changed by editing (the current editor), by applying a price to the line (the current editor), by a proposal the owner decides to apply, by marking a refused difference as borne by the owner, and by correcting or removing that mark (owner only; OR-64). Removed by editing. Read by the owner and the agent, by the calculation core at every recalculation, by fixing a version, by comparison and by giving the plan to a reconciliation.

- F01: line identity: what an edit, a comment and a comparison address the line by (decision: OR-42)
- F02: estimate: the estimate the line belongs to (decision: brief §3)
- F03: zone: the group the line is shown in inside the estimate (decision: OR-41)
- F04: name (client side) (decision: OR-09)
- F05: material (client side) (decision: OR-09)
- F06: quantity and its unit (client side) (decision: OR-09)
- F07: client price: the ready price of one unit for the client; waste and markup are inside it and are not kept apart (client side) (decision: OR-46)
- F09: applied price behind the client price: the values taken when that price was chosen (M04); may be absent (decision: R0-20, OR-75)
- F10: composition of cost: what the line costs the owner, in three parts: material, work and delivery (internal side) (decision: OR-54)
- F11: discount: a percentage, given apart from the price and seen by the client (client side) (decision: OR-46, OR-57)
- F12: borne-by-owner mark; its reason is a change explanation (M05) of this line and is not a text of the mark (decision: OR-12)
- F13: client's earlier price: the price the client keeps when a difference is borne by the owner (decision: OR-12)
- F14: internal actual price: the price the owner actually bears for the line (internal side) (decision: OR-12, OD-36)
- F15: bought-by-client mark: the material is bought by the client and stays out of the base (decision: brief §5)
- F16: kind: material or work; the whole line counts as one of them for the share of materials (decision: OR-55)
- F17: applied price behind the cost: the values taken when a price was chosen for the cost of the line (M04); may be absent (internal side) (decision: OR-75)

The line identity is written once. The sources ask for no author and no date of a line, so none is carried.

Belongs to one estimate (M01). Holds up to two applied prices (M04), one behind the client price and one behind the cost (OR-75). Explained by any number of explanations (M05). Addressed by proposals (M06). May stand in the base of an organisation fee line (M03). Copied into every version fixed while it exists (M07). Named, as it stands in an accepted version, by the factura or the external invoice that covers it (M11); since its identity is the same in every version, an invoiced line stays invoiced in a version accepted later (OR-105). It is invoiced whole, and no part of its quantity is kept as bought or invoiced (OR-102, OR-111). Which purchases are tied to the line is known to Cabinet and is not a fact of this model; a scenario through Kernel joins them with the invoice of the line (OR-112).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). A line is addressed by its identity inside its estimate. The model has no field for personal data (R0-02). Names of lines and materials are calculation data the agent reads as they are; a name of a person or any other personal data typed into the text of a line is not caught, which is an engineering reading of OR-96. The internal side is not presented to the client (OR-09), and no snapshot handed to «Documents» carries it (OD-36). The borne-by-owner mark is the owner's alone to set (R0-23).

### Identity

entity

### Identity evidence

- Substitution: No. Two lines with equal content, as for two equal rooms, are still two lines: each is addressed by its own identity, has its own comments and is followed on its own from version to version.
- Continuity: Yes. A changed quantity, a changed price and a replaced material leave it the same line; its comments stay (OR-42).
- Identified by: PresuPro mints the identity when the line is added to the working estimate, from nothing in its content. Every change keeps it, the replacement of the material included (OR-42). Dividing a line in two, for instance when only part of its material is bought, is ordinary editing and has no operation of its own (OR-111): the line that is changed keeps its identity and the line that is added gets a new one, which is an engineering reading of OR-111 and OR-42. The copy of the line in a fixed version carries the same identity, which is what lets a comparison show "was, became" (OR-09). A moved line gets its identity at the move.

Author checks (not product rules):
- S1-05 Separation: The client side and the internal side change for different reasons, client conditions against the owner's cost, but OR-09 defines them as two sides of one line and they are compared together, so they stay in one model. The values of a chosen price are a value of their own (M04). Reasons and comments are separate (M05), because one of them may explain several lines. A zone was weighed as a model and kept as a fact: OR-41 gives it no purpose but grouping lines.
- S1-06 Structure: No. The composition of cost has three named parts (OR-54) and the kind is a closed choice of two (OR-55).
- S1-11 Projection: No. Three things about it are derived and are not kept as facts of their own: the client total is calculated from the quantity, the price and the discount (OR-57); the "was, became" of a replaced material is read from the comparison of versions (OR-42); and whether the line is invoiced, and by which invoice, is read from the version documents that name it (M11; OR-102).

### Source of truth

The product's own record. Values copied from a catalogue belong to the line from the moment they are applied (R0-20).

### Lifecycle candidate

No status vocabulary of its own. A line exists from the moment it is added until it is removed from the working estimate; the fixed versions keep their copies. Two marks: borne by the owner, set and removed by the owner (OR-12, OR-64), and bought by the client (brief §5). A removed line is gone and is not restored; it stays only in the versions fixed while it existed (OR-52).

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M03 — Organisation fee line

### Meaning

The line "organisation, a percentage of the base": the owner's fee for organising the work, calculated as a percentage of chosen lines and shown to the client as a line of its own. The product needs it apart from a markup hidden in a line's price, because its percentage and its base are conditions the client agrees to.

Created and changed by editing the working estimate (the current editor: owner or agent). Read by the calculation core at every recalculation, by fixing a version, by comparison, by the owner and the agent. Also created by the one-time move, for a moved estimate (OR-40).

- F01: line identity: what an edit, a comment and a comparison address the fee line by (inference: OR-16 makes it a line the client sees; comparison goes line by line and a comment explains lines (OR-12), so it is addressed as lines are)
- F02: estimate: the estimate the fee line belongs to (decision: OR-16)
- F03: percentage (decision: OR-16)
- F04: base lines: the lines of the estimate the percentage is taken from (decision: OR-16)
- F05: fee amount: calculated by the core from the percentage and the base lines (decision: OR-16)

The line identity is written once. The sources ask for no author and no date.

Belongs to one estimate (M01). Names lines of the same estimate (M02) as its base. Explained by explanations (M05). Copied into every version fixed while it exists (M07).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Calculation data the agent reads and, as the editor, edits. No personal data.

### Identity

entity

### Identity evidence

- Substitution: No. It is a line of one estimate that the client sees and agrees to, and it is followed from version to version as that line.
- Continuity: Yes. A changed percentage or a changed base leaves it the same fee line, shown in a comparison as a change of that line.
- Identified by: PresuPro mints the identity when the fee line is added to the working estimate, from nothing in its content; a change of percentage or base keeps it. This is an engineering reading: the sources say only that it is a line. A fee line that comes by the move gets its identity at the move, as a new one does; its copies in the moved versions carry that same identity. An estimate holds at most one fee line (OR-53), so every fee line found in the versions of one moved estimate is that one fee line.

Author checks (not product rules):
- S1-05 Separation: No. The percentage and the base change together, as one client condition. It is kept apart from the estimate line (M02) because it has neither material, quantity nor an applied price and is calculated from other lines.
- S1-06 Structure: No. The base is a list of named lines, not a rule in text.
- S1-11 Projection: No. Its amount is calculated, and so is the share of it that enters a factura, from the chosen lines that stand in its base and the percentage of the version invoiced (OR-106, OD-24); but the percentage and the choice of base lines are decisions of the owner that nothing else holds.

### Source of truth

The product's own record.

### Lifecycle candidate

No status vocabulary. It exists from the moment it is added until it is removed from the working estimate. An estimate holds at most one fee line (OR-53).

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M04 — Applied price

### Meaning

The values an estimate line keeps when a price is chosen for it. With them the estimate opens and recalculates after the catalogue is disconnected, and a new edition can be compared with what the line uses without changing it.

Created by "apply a price to a line" (the current editor: owner or agent) and by the one-time move, which brings the applied price of a moved line as it stood. Never edited in part: another application for the same side of the line replaces it whole and leaves the applied price of the other side (OR-75). Read by the calculation core, by fixing a version, which copies it, and by the comparison of a line with a new edition of its source.

- F01: price and currency (decision: INV-04)
- F02: unit and base quantity: the unit the price is given for and how many units the price covers (decision: INV-04)
- F03: tax basis: whether the price includes IVA (included, without IVA, unknown) and the rate when it is known (decision: R0-20)
- F04: source: the catalogue the price was taken from, or the mark "entered by hand" for a price typed into the line (decision: OR-47)
- F05: edition: the edition of that catalogue; for an item of the owner's price list, the date of the item's change the price stood at (OR-51); a price entered by hand has none (decision: R0-20)
- F06: price list item: for a price taken from the owner's price list, the item it was taken from (M15) (decision: OR-51)

All its facts are written once: at the application, or at the move for a price that comes by it.

Part of one estimate line (M02), behind its client price or behind its cost (OR-75). Names a price catalogue (M12) and an edition (M13) by their designations and does not need them present (R0-20). Its values come from a catalogue price entry (M14), from an item of the owner's price list (M15), or are typed by hand; a price typed by hand names no catalogue and no edition and is marked as entered by hand (OR-47). A price that comes by the move keeps every fact it had, its source, its edition and its price list item among them, whether or not what they name is present here (R0-20).

It follows its line. Prices and sources are calculation data the agent reads. No personal data.

### Identity

value

### Identity evidence

- Substitution: Yes. Two applied prices with equal values mean the same and oblige the same; nothing in the product tells them apart.
- Continuity: No. A new application puts another value in its place; nothing follows one applied price across a change.
- Identity applicability: It has no identity of its own. It lives inside the estimate line that applied it (M02) and inside the copies of that line in fixed versions (M07).

Author checks (not product rules):
- S1-05 Separation: No. The six facts are taken together in one action and replaced together.
- S1-06 Structure: No. The tax basis is a closed vocabulary with a rate; source and edition are designations of a catalogue and of its edition, or the one mark "entered by hand" (OR-47).
- S1-11 Projection: No. It is a copy taken at one moment and deliberately not derived from the catalogue: it must stay when the catalogue is updated or disconnected (R0-20).

### Source of truth

An immutable observation: what the source said when the price was applied; a moved price is that observation as the running service kept it. The catalogue is the authority for what was published, the estimate for what was applied.

### Lifecycle candidate

No status vocabulary and no lifecycle of its own.

### Persistence candidate

Durable storage, as part of the line and of the version.

### Open questions

None.

## Model M05 — Change explanation

### Meaning

The reason and the comment given to a change of an estimate: why a quantity, a composition or a price became different. One explanation may cover several lines. The product needs it so that the owner can tell which decisions explain the difference between what was agreed and the plan, and so that the category of a reason stays for analysis after the free text is cleared.

Created and edited by the owner and by the agent on the estimates it works with (R0-37); the agent carries a reason over from its task and leaves an unknown one open. Its free text is removed by clearing the free text of the estimate (owner). Copied into a version at fixing. Read by the owner and the agent. No explanation comes by the one-time move: old comments are not moved (OR-40), and the running service has no reason categories.

- F01: explanation identity: what a later edit of the text addresses it by (inference: comments of a line stay through a replacement of its material (OR-42) and are edited later (R0-37), so each has to be addressed on its own)
- F02: estimate: the estimate the explanation belongs to (decision: OR-12)
- F03: explained lines: the one or several lines of that estimate it explains (decision: OR-12)
- F04: reason category: one reason category (M16), kept for analysis after the free text is gone (decision: OR-49)
- F05: reason text: the reason in free words, written without names and addresses (decision: OR-12)
- F06: comment text: the comment in free words, written without names and addresses (decision: OR-12)

The explanation identity is written once. The sources ask for no author and no date of a comment, so none is carried.

Belongs to one estimate (M01). Explains one or several lines (M02) and fee lines (M03) of it. Copied into versions (M07), from which clearing also removes its free text (OR-31). The reason of a borne-by-owner mark (M02) is such an explanation of that line; this is an engineering reading, so that a reason is written in one place and clearing reaches it (OR-31). Names one reason category (M16).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Free text is a place where a person may type personal data; it is written without names and addresses and the window says so at input (R0-02). PresuPro itself adds no personal data to it (OR-96). The agent reads and edits it (R0-37), and reads it through Kernel as it is; a name or any other personal data typed in against the notice is not caught (OR-96). At the owner's wish the free text is cleared in the working estimate and in the fixed versions (OR-14, OR-31); personal data removed this way may still remain in Kernel (OR-96).

### Identity

entity

### Identity evidence

- Substitution: No. Two explanations with the same words on two changes are two explanations: each belongs to its own lines and is edited on its own.
- Continuity: Yes. Its text is edited, an open reason is given later, and after clearing it stays as the same explanation with its category only.
- Identified by: PresuPro mints the identity when the explanation is written, from nothing in its text. Editing and clearing keep it. This is an engineering reading: the sources give no identity to a comment.

Author checks (not product rules):
- S1-05 Separation: No. The category, the reason and the comment are given together for one change. The free text and the category have different lives, since clearing removes the first and keeps the second, but they describe one thing.
- S1-06 Structure: No. The reason category is a record of the owner's list (M16), named by its identity, so that renaming a category keeps it on the explanations that carry it (OR-49).
- S1-11 Projection: No. The actual difference in quantity, composition or price is shown by the product from the lines; the explanation is what a person or the agent adds to it and nothing else holds it.

### Source of truth

The product's own record.

### Lifecycle candidate

A reason may be open, that is not yet known, and is given later (brief §4). Free text is present until it is cleared (OR-31). No other status.

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M06 — Change proposal

### Meaning

A change of the working estimate that somebody has calculated and put beside the current values without making it. It changes nothing until the owner decides. The product needs it so that the one who is not the editor, and a reconciliation of purchases, can offer a change that waits for the owner.

Created by "propose a change without editing" (owner; agent) and by taking the result of a reconciliation of purchases from Cabinet (agent; owner). Ended by the owner's decision. Read by the owner and the agent.

- F01: proposal identity: what the owner's decision addresses the proposal by (inference: the owner decides on one particular proposal and a repeated delivery of the same proposal has one result (R0-21), so proposals are told apart)
- F02: estimate: the estimate the proposal is made for (decision: R0-22)
- F03: proposed changes: the lines addressed and, for each, the proposed values shown beside the current ones; a line proposed to be added carries the facts of a line (decision: R0-22)
- F04: origin: the owner, the agent or a reconciliation of purchases (decision: R0-26)
- F05: plan revision: the revision of the working estimate the proposal was calculated on (decision: R0-26)
- F06: outcome: waiting for the owner or applied; a proposal the owner does not take is deleted (decision: OR-48)

Written once, when the proposal is made: the proposed changes, the origin and the plan revision.

Belongs to one estimate (M01). Addresses lines (M02) and fee lines (M03) of it.

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). A proposal from a reconciliation crosses the boundary from Cabinet and is trusted for the proposed change only; it brings no purchases into PresuPro (R0-26). The model has no field for personal data (R0-02); the text of a proposed line is read as the text of a line is (M02).

### Identity

entity

### Identity evidence

- Substitution: No. Two proposals with equal values are still two: each has its origin, the revision it was calculated on and its own decision of the owner.
- Continuity: Yes. It stays the same proposal from the moment it is made until the owner applies it or declines it; a declined one is deleted (OR-48).
- Identified by: PresuPro mints the identity when the proposal is received, from nothing in its content; it is kept until the proposal ends. This is an engineering reading.

Author checks (not product rules):
- S1-05 Separation: No. The proposed values, their origin and the revision they were calculated on are given together and do not change afterwards; only the outcome changes.
- S1-06 Structure: The proposed changes are written as lines and their facts (M02, M03), not as free data. How Cabinet names a line of the plan in the result of a reconciliation is open question 07 of the frame, decided in State 5.
- S1-11 Projection: A stored proposal is not derived: nothing else holds what was offered. A replacement that a new edition of a catalogue allows to propose (R0-20) is taken here as calculated on demand from the applied price (M04) and the new edition, and not as an instance of this model; that is an engineering reading.

### Source of truth

The product's own record. For a proposal that comes from a reconciliation, Cabinet is the authority for the purchases behind it; PresuPro holds only the proposed change (R0-26).

### Lifecycle candidate

Waiting for the owner's decision, then applied. A proposal the owner does not take is deleted and leaves no record (OR-48).

### Persistence candidate

Durable storage: a proposal waits for the owner across restarts.

### Open questions

None.

## Model M07 — Estimate version

### Meaning

A numbered snapshot of an estimate, made by an explicit action; its lines, prices and sums never change. It is what a client is shown and agrees to, what a document is made from and what two states of an estimate are compared by. The product needs it so that what was agreed stays as it was while the working estimate goes on changing, and so that a calculation can be reproduced later.

Created by "fix a version" (owner; agent, for comparison) and by the one-time move, which brings the fixed versions of a moved estimate. Its lines, prices and sums are never changed. Clearing the free text of the estimate removes the text of its comments and reasons and its note (owner; OR-31, OR-70); one version can be archived. Read by the owner and the agent, by comparison, and by handing its snapshot to «Documents» (owner only).

- F01: estimate: the estimate the version is a snapshot of (decision: R0-08)
- F02: number: issued at the moment of fixing; edits between two fixings spend no numbers (decision: R0-08)
- F03: date of fixing (decision: brief §3)
- F04: note: free text the history of versions shows beside the number, the date and the sum (decision: brief §3, OR-70)
- F05: fixed by: the owner or the agent (inference: R0-23 lets the agent fix a version for comparison, so who fixed a version has to stay known)
- F06: tax mode and its marks as they stood at fixing (decision: OR-18)
- F07: lines as they stood: for every estimate line its identity, client side, internal side and applied prices (decision: R0-17, OR-75)
- F08: organisation fee line as it stood: identity, percentage, base lines (decision: OR-16)
- F09: calculated values: the total of every line, the fee amount, the base, the tax for each rate and the total (decision: R0-17)
- F10: edition of rules: which edition of the calculation rules and version of the algorithm the version was calculated with (decision: OR-44)
- F11: explanations as they stood: the comments and reasons of the estimate at fixing; clearing removes their free text (decision: OR-31)
- F12: archived mark of the version; archiving one version keeps the numbers of the others (decision: brief §4)
- F13: moved mark: the version came by the move and its sums are kept as they were shown, not recalculated (decision: OR-35)
- F14: measure of the cost of materials: which of the two the share of materials was calculated by, the price for the client or the internal cost (decision: OR-77)

Written once, at fixing: everything except the note and the free text of its explanations, which clearing removes (OR-31, OR-70), and the archived mark. For a moved version the date of fixing and who fixed it are carried as the running service recorded them, and stay absent where it recorded none; its note does not come (OR-70).

Belongs to one estimate (M01). May be published by the owner as one offer (M08), also when the agent fixed it (OR-60). Receives client's decisions (M09, M10). Has documents (M11).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). The snapshot of it that is handed over crosses the boundary to «Documents» together with the project number (R0-03). Every such snapshot goes as data, not as a file (OD-36); for the estimate document the data is JSON, and the file is made by «Documents» (OR-115). No snapshot handed over, whether for the estimate document, the publication of an offer, a presupuesto or a factura, carries the internal side of the lines: the margin, the cost of a line with its composition, the applied price behind the cost, and the internal actual price of a line borne by the owner (OD-36). The version kept here holds the internal side of its lines (OD-36). Whether the comments, the reasons and the note of the version go to «Documents» is open, and the sources hold no binding decision on whether the client sees them (OD-36, State 5). The exact composition of the snapshot is otherwise decided with the operation (OR-115 and open question 04 of the frame, State 5). The model has no field for personal data (R0-02), and PresuPro adds none to the text it copies (OR-96). Its note is free text: it is written without names and addresses and the window says so at input (R0-02), and it is cleared at the owner's wish (OR-70). A name or any other personal data typed against the notice into the note or into the explanations it copies is not caught, and may remain in Kernel after the text is cleared (OR-96). The text of the lines it copies is read as in M02. The agent reads it and may fix one for comparison (R0-23).

### Identity

entity

### Identity evidence

- Substitution: No. Two versions with equal content are still two versions: each has its number, and a client's decision and a document belong to one exact version.
- Continuity: Yes, in a narrow sense. Its lines, prices and sums never change (R0-08), but it stays the same version while an offer, decisions and documents are attached to it, while it is archived and when its free text is cleared (OR-31, OR-70).
- Identified by: PresuPro mints the identity at the explicit fixing: the estimate's identity and the next number of that estimate. A repeated command returns the one version (R0-21). A moved version is identified by the new identity of its moved estimate and the number it had there; it keeps that number: this is an engineering reading of OR-40 and R0-11, since the client's decisions and the issued documents that move with it name an exact version.

Author checks (not product rules):
- S1-05 Separation: No. Everything in it is fixed in one action and stands together. The copies of lines, fee lines and explanations inside it are not models of their own: they never change apart from the version and mean nothing outside it; their typed shape is the State 6 closure. What happens to a version afterwards is separate: its publication (M08), the client's decision (M09, M10) and the documents made from it (M11).
- S1-06 Structure: No. The snapshot is made of the named facts of M02, M03, M04 and M05. The statuses of brief §3 (published, accepted, refused, replaced) are not kept here as one shared status: R0-08 gives them to the offer.
- S1-11 Projection: No. It is an issued snapshot: it keeps its calculated values, its inputs and the edition applied, and a later change of the catalogue, of the algorithm or of the working estimate does not rewrite it (R0-17). The difference between two versions is derived and is not kept.

### Source of truth

The product's own record; an observation of the working estimate at the moment of fixing, whose lines, prices and sums never change.

### Lifecycle candidate

Fixed is its only state. The archived mark is apart (brief §4). An error is repaired by a new version (R0-08). Published, accepted, refused and replaced are states of the offer (M08).

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M08 — Offer

### Meaning

A version published to the client, with its own status: it waits for the client's decision and ends accepted, refused or replaced. Not every version becomes an offer. The product needs it to tell what is waiting for the client, for how long, and how the offer ended; the agreed version may be one never published (OR-62).

Created when «Documents» confirms the publication the owner ordered (owner only, R0-23); a hand-over not yet confirmed is a version document (M11) and no offer yet (R0-21). Also created by the one-time move, for a moved version whose publication document moves with it (OR-40; an engineering reading). Its status is changed by recording the client's decision (carried over by the agent, or put by the owner by hand) and by the publication of a newer offer of the same estimate. Read by the owner and the agent.

- F01: version: the version the offer publishes (decision: R0-08)
- F02: status: waiting, accepted, refused or replaced (decision: R0-08)
- F03: published at: the moment the waiting counts from; the object shows how long an offer has waited; for an offer that comes by the move, the moment of publication the running service recorded (decision: brief §3)
- F04: publication document: the record of the publication made by «Documents» (M11) (decision: R0-03)

Written once, at the publication: the version and the moment of publication.

Publishes one version (M07). Refers to its publication document (M11). Its decision comes from the client answer copies (M09) and the owner's manual marks (M10) on the same version; both kinds may stand on it (OR-61).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Only the owner publishes; the owner gives no standing approval for it (R0-23). The offer holds no personal data: the client is known to Registry and «Documents» (R0-03).

### Identity

entity

### Identity evidence

- Substitution: No. Each offer is the publication of one exact version and takes its own decision of the client.
- Continuity: Yes. It is the same offer while it waits and after it ends.
- Identified by: It is identified by the version it publishes: an offer is that version, published (R0-08). PresuPro creates it at the publication. That a version is published as an offer at most once is an engineering reading: the sources define an offer as a published version and describe no second publication of one version.

Author checks (not product rules):
- S1-05 Separation: No. It is kept apart from the version because a version exists without being published and its lines, prices and sums never change, while the offer changes with the client's answer. It is kept apart from the document record (M11) because that one tells whether the publication reached «Documents», and this one what the client did with it.
- S1-06 Structure: No. The status is the offer's own closed vocabulary (R0-08) and stands for nothing else.
- S1-11 Projection: Not wholly. The publication and its moment are facts nothing else holds. Accepted and refused follow from the decision records (M09, M10) and replaced from a newer offer; whether the status is kept or worked out from them is left to the later states.

### Source of truth

The product's own record of a publication. What the client sees in the portal is held by «Documents», and the first record of the client's answer by the decisions service (R0-11).

### Lifecycle candidate

Waiting, then accepted, refused or replaced (R0-08). Waiting has no time limit and is closed by an answer, a manual mark or a replacing offer (R0-11). An offer is replaced when a newer offer of the same estimate is published, whatever its state then (R0-08).

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M09 — Client answer copy

### Meaning

PresuPro's copy of the client's answer to a published offer. The client answers in the decisions service, which keeps the first record; the copy names that record and the exact version. The product needs it to know which version is agreed without asking another service.

Created by carrying the decision over from the decisions service (the agent may run it; the owner too). Never changed: the agent cannot create or change a decision (R0-11). Read by the owner and the agent, and where an accepted version is required (R0-10). Also created by the one-time move, for a moved estimate (OR-40).

- F01: decision record identity: the identity of the first record in the decisions service (decision: R0-11)
- F02: version: the exact version the answer is given to (decision: R0-11)
- F03: outcome: accepted or refused (decision: brief §3)
- F04: date of the answer (decision: brief §4)

All its facts are written once, when the decision is carried over.

Belongs to one version (M07), which is published as an offer (M08).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). It enters across a trust boundary: from the decisions service, carried by the agent through Kernel. PresuPro accepts it only with the identity of the decisions service's record and the exact version (brief §3). It holds no personal data and nothing about the key the client answered with.

### Identity

entity

### Identity evidence

- Substitution: No. It stands for one particular record of the decisions service; another record with the same outcome is another answer.
- Continuity: It does not change. It remains the same record however many times it is delivered: a repeated delivery creates no second decision (R0-21).
- Identified by: The decisions service mints the identity, with the first record of the answer. PresuPro keeps that identity and mints none of its own; a delivery with the same identity is the same record. It is a local representative of a record held outside.

Author checks (not product rules):
- S1-05 Separation: No. It is kept apart from the owner's manual mark (M10): the two have different authorities and different identities, and R0-11 keeps the manual mark as a separate kind of record.
- S1-06 Structure: No. The outcome is a closed vocabulary of two.
- S1-11 Projection: No. It is a copy of an outside record, kept so that the agreed version is known on the workstation.

### Source of truth

An external authority: the decisions service holds the first record (R0-11). The copy does not transfer authority.

### Lifecycle candidate

No status vocabulary. Outcome: accepted, refused. Written once and not changed.

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M10 — Owner's manual mark

### Meaning

The owner's record that the client accepted or refused a version outside the portal, for instance by telephone, with the channel and the date. The product needs it because a client may decide without answering in the decisions service, and the agreed version must still be known.

Created by the owner only, by hand in the window (R0-23), and withdrawn by the owner only (OR-50). The agent cannot create or change one (R0-11). Read by the owner and the agent, and where an accepted version is required (R0-10). Also created by the one-time move, for a moved estimate (OR-40). The running service has no withdrawal, so no withdrawn mark comes by the move; this is an engineering reading.

- F01: mark identity: what tells one mark from another (inference: R0-11 keeps the manual mark as a record of its own kind and R0-21 gives a repeated command one result, so a mark is a record that is told apart)
- F02: version: the version the client decided on (decision: R0-10)
- F03: outcome: accepted or refused (decision: OR-30)
- F04: channel: telephone, WhatsApp or in person (decision: brief §3)
- F05: date of the client's decision (decision: OR-30)
- F06: withdrawn mark: that the owner withdrew the mark, and when; a withdrawn mark no longer counts and stays in the history (decision: OR-50)

All its facts are written once, when the owner puts the mark; the withdrawal is written once, when the owner withdraws it.

Belongs to one version (M07). That version need not be published as an offer (M08) (OR-62).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Only the owner puts a manual mark; it has legal weight (R0-23). It holds the channel and the date, never the client's name or telephone number (R0-02).

### Identity

entity

### Identity evidence

- Substitution: No. A mark is the owner's statement about one version, with legal weight; another mark with the same words on another version is another statement.
- Continuity: Yes. It stays the same record when the owner withdraws it (OR-50). Nothing else about it changes; a later action that needs an accepted version, such as a Holded factura, relies on a mark in force when the acceptance was recorded by hand. A Holded presupuesto needs no mark (OR-114).
- Identified by: PresuPro mints the identity when the owner puts the mark, from nothing personal. A repeated command gives the one mark (R0-21). This is an engineering reading. A mark that comes by the move gets its identity at the move, as a mark put by hand does.

Author checks (not product rules):
- S1-05 Separation: No. It is one statement of the owner, made at once.
- S1-06 Structure: No. Outcome and channel are closed vocabularies.
- S1-11 Projection: No. It is the only record of a decision the client gave outside the portal.

### Source of truth

The product's own record of the owner's statement. No outside service holds a first record of it.

### Lifecycle candidate

In force, then withdrawn (OR-50). Outcome: accepted, refused. Channel: telephone, WhatsApp, in person.

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M11 — Version document

### Meaning

The record of one hand-over or of one owner's mark made for a version. It is either one handing of the version's snapshot to «Documents» — for the estimate document (OR-115), for the publication of an offer, for a Holded presupuesto or for a Holded factura — with what came back: the link to the document, its amount and its checksum, where a moved document may have an anonymised reference in place of the link (OD-43); or the owner's mark that lines of the version are invoiced by an invoice made outside PresuPro (OD-26), which may be one of several marks of the same invoice (OD-38). PresuPro keeps no file of a document (R0-03, OR-115) and no payment (OR-103). The product needs the record so that the history ties a document to the exact calculation, so that the estimate shows which lines are invoiced and by which invoice (OR-102), and so that a lost answer never leads to a second document.

Created when the owner hands a version's snapshot to «Documents» (owner only, R0-23), from the window or at a node of a scenario where Kernel stops for the owner's approval; for a Holded document the owner chooses the kind, and for a factura the lines (OR-102, OR-107). A presupuesto is made for any fixed version, a factura only for an accepted one (OR-114). Created also when the owner marks free lines of an accepted version as invoiced outside PresuPro (OD-26). Changed when the answer arrives, when its outcome is confirmed by reconciliation, when the owner marks a confirmed Holded document in force as withdrawn (OR-98, OD-35), when a newer presupuesto of the same estimate is confirmed and replaces the one in force (OR-113, OD-33), or when the owner removes the mark of an external invoice (OD-26). When a restore leaves an estimate with several confirmed presupuestos, changed also when the owner puts a lost mark "withdrawn" on any of them again, or chooses the one in force, by which the others become replaced (OD-44). Read by the owner and the agent. Also created by the one-time move, for a moved estimate (OR-40).

- F01: action identity: what a repetition of the same hand-over or of the same mark is recognised by; for a hand-over it is set before anything is sent (inference: R0-21 requires that a lost answer never leads to a second document and that the action stays "needs reconciliation" until its outcome is confirmed, so the action has to be known before its answer)
- F02: version: the version whose snapshot was handed over, or whose lines the owner marked as invoiced outside PresuPro (decision: R0-03)
- F03: kind: estimate document, publication of an offer, Holded presupuesto, Holded factura or external invoice, that is an invoice made outside PresuPro and marked by the owner; the file format of an estimate document is the matter of «Documents» and is not a kind; a record that came by the move may instead be a Holded proforma or a Holded document whose kind the running service did not record (decision: R0-03, OR-107, OR-115, OD-26)
- F04: link to the document; for an external invoice its link or its number, written without the client's data; for a moved document whose link or number holds the earlier number of the estimate or the client's data, an anonymised reference of that document in its place, while the full link or number is kept on the home server, outside PresuPro, in the table that holds the earlier numbers of estimates (decision: R0-03, OD-26, OD-43)
- F05: amount of the document; the difference a partial rectificativa makes to a factura is not kept here and is seen in Holded (OR-116) (decision: R0-03, OR-116)
- F06: checksum of the document (decision: R0-03)
- F07: outcome: for a hand-over sent, confirmed, refused, needs reconciliation, withdrawn or replaced; "withdrawn" is the owner's mark on a confirmed Holded document that was deleted or made of the wrong kind or, for a factura only, was corrected in Holded for its whole sum by one rectificativa (a corrective invoice) or by several together; the document marked was in force or, after a restore, was one of several confirmed presupuestos of an estimate among which the owner had not yet chosen; "replaced" is the outcome of a presupuesto that was in force when a newer presupuesto of the same estimate was confirmed, or that the owner did not choose as the one in force among several confirmed after a restore; for an external invoice marked or mark removed (inference: R0-21 names "needs reconciliation" and a confirmed outcome, OR-98 names "withdrawn" and OR-116 adds a ground for it, for a factura only, which OD-42 extends to several rectificativas that together correct the whole sum, OD-34 keeps an earlier presupuesto in the history as replaced, OD-44 makes replaced the presupuestos the owner did not choose after a restore, and OD-26 lets the owner put and remove the mark of an external invoice; "replaced" is kept as an outcome because the record holds no other fact that tells which confirmed presupuesto was confirmed last or was chosen by the owner; "sent" and "refused" are the author's names for the time before an answer and for a refusal by «Documents», which R0-21 implies and does not name, and "marked" and "mark removed" are the author's names for the two states OD-26 describes)
- F08: invoiced lines: the lines of the version that a Holded factura or an external invoice covers, each whole and named by its line identity; a moved factura covers all lines of its version; the other kinds have none (decision: OR-102, OD-26)

Written once, at the command: the action identity, the version, the kind and, for a factura, the invoiced lines. Written once, at the confirmed answer: the link, the amount and the checksum. For a record that comes by the move these facts are written once, at the move, with an anonymised reference in place of a link or number that holds the earlier number of the estimate or the client's data (OD-43). For an external invoice the identity, the version, the kind, the lines and the link or number are written once, when the owner puts the mark; it has no amount and no checksum, since OD-26 names only the link or the number.

Belongs to one version (M07): a presupuesto to any fixed version, a factura and an external invoice to an accepted one (OR-114, OD-26). A factura and an external invoice name the lines of that version they cover (M02). A version may have several invoices (OR-102). PresuPro takes an order or a mark only for free lines, not for a line that an invoice in force already covers or that a factura whose outcome is not yet known holds (OD-22, OD-40). Two invoices in force can be found with a common line only after a restore; they are shown to the owner (OD-22), and the lines of both stay taken until the owner withdraws one of them whole (OR-98) or removes the mark of an external one. An extra factura the owner first deletes in Holded or corrects there for its whole sum, by one rectificativa or by several together (OD-42), and then marks as withdrawn; this is an inference recorded with OR-116, because the mark "withdrawn" needs one of its grounds and PresuPro changes nothing in Holded itself. The common line gets no decision of its own: the other lines of the invoice withdrawn or unmarked become free, and the lines of the second, the common one included, stay taken. PresuPro itself withdraws neither and deletes nothing in Holded (OD-37). An estimate (M01) has at most one presupuesto in force, whichever of its versions it was made for: the last confirmed (OD-34) or, when a restore leaves several confirmed, the one the owner chooses or the only one left after the lost marks "withdrawn" are put again (OD-44). While several confirmed ones wait for the owner's choice, none is in force and no new presupuesto of the estimate is ordered (OD-44). An order for the version whose presupuesto is in force returns that document; a presupuesto confirmed for another version replaces it (OR-113, OD-33, OD-34). Replacing a presupuesto does not touch the invoiced lines (OD-33). Withdrawn documents, replaced presupuestos and removed marks stay beside the records in force, in any number (OR-104, OR-108, OR-113, OD-26). A record of the kind "publication of an offer" stands behind an offer (M08).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). A hand-over crosses the boundary to «Documents»; whatever its kind, the snapshot goes as data and without the internal side of the lines (OD-36, M07). The mark of an external invoice sends nothing (OD-26). The link of a hand-over leads to a document with personal data that «Documents» keeps; the link, the amount and the checksum may pass through Kernel, and the record has no field for personal data (R0-03, R0-05). A link or number of a moved document that holds the earlier number of the estimate or the client's data does not come into PresuPro; the record holds an anonymised reference in its place (OD-43). The link or number of an external invoice is written without the client's data (OD-26); a name or any other personal data typed there against this is not caught, which is an engineering reading of OR-96. The agent reads the record and cannot create one (R0-23), mark one as withdrawn (OR-98), choose the presupuesto in force after a restore (OD-44), or put or remove the mark of an external invoice (OD-26).

### Identity

entity

### Identity evidence

- Substitution: No. Each record stands for one particular hand-over, or one particular mark of the owner, for one version; two documents with the same amount are two documents. Two marks with the same link or number are two records of one external invoice: each stands on its own lines, and the versions they are made for may differ (OD-38).
- Continuity: Yes. It is the same action while its answer is awaited, when the answer is lost, when the outcome is confirmed, when the owner marks its document as withdrawn and when its presupuesto becomes replaced, by a newer one or by the owner's choice after a restore (OD-44). Every document made in place of a withdrawn or replaced one is another record, however many there are, and the old ones stay in the history (OR-98, OR-104, OR-108, OR-113). The mark of an external invoice is the same record after the owner removes it, and it stays in the history too (OD-26).
- Identified by: PresuPro mints the identity when the owner gives the command, before anything is sent, so that a repeated command and a late answer meet the same record (R0-21); for an external invoice it is minted when the owner puts the mark, and nothing is sent. This is an engineering reading. The link, the anonymised reference in its place, the number of an external invoice and the checksum are facts, not the identity. A record that comes by the move gets its action identity at the move. Only confirmed documents move, since OR-40 names the links to issued documents; each comes with the link, the amount and the checksum the running service recorded, absent where it recorded none. This is an engineering reading. Where the recorded link or number holds the earlier number of the estimate or the client's data, the record comes with an anonymised reference of the document in its place, and with its kind, amount and checksum (OD-43). A document the running service recorded as invoice comes as a factura for all lines of its version, one recorded as estimate comes as a presupuesto, and a proforma or a document without a recorded kind comes as such and covers no lines (OD-25, OD-26).

Author checks (not product rules):
- S1-05 Separation: No. The request and its answer are one outside action. The kinds handed to «Documents» are kept in one model because R0-03 gives them the same facts: link, amount, checksum. The mark of an external invoice was weighed as a model of its own and kept here: it names a version and its lines as a factura does, takes the lines in the same way and stays in the history as a withdrawn invoice does (OD-26). That is an engineering reading.
- S1-06 Structure: No. Kind and outcome are closed vocabularies. The outcome "withdrawn" is put only on a confirmed Holded document that is in force (OR-98, OD-35) or, after a restore, is one of several confirmed presupuestos of an estimate among which the owner has not yet chosen (OD-44); "replaced" applies to a presupuesto only (OR-113, OD-34, OD-44); "marked" and "mark removed" apply to an external invoice only (OD-26). The invoiced lines are a list of named lines, not a sum or a percentage (OR-102).
- S1-11 Projection: No. It is the only place where PresuPro knows that a document exists. Which lines of an estimate are invoiced and which are free, and where an invoiced line differs from a version accepted later, are worked out from these records and the versions and are not kept as facts (OR-102, OR-105). Only a factura and an external invoice take lines, while they are in force; a factura whose outcome is not yet known holds its lines too, though it is not yet in force. A presupuesto, a proforma and a document whose kind is not recorded take no lines even when in force (OD-22, OD-40). Whether a document is in force is read from its outcome and, for a presupuesto, also from the outcomes of the other presupuestos of the estimate (S1-13, OD-40, OD-44): the presupuesto of an estimate in force is the only confirmed one that is neither withdrawn nor replaced (OD-34), and while a restore leaves several such, none is in force (OD-44). The list of moved estimates whose invoiced lines the owner has to mark is read from the moved records of the kinds presupuesto, proforma and kind not recorded (OD-26). That these are derived and not kept is an engineering reading.

### Source of truth

The product's own record of an outside action. «Documents» is the authority for the document it made and for its file; the link names it and does not transfer authority (R0-03). For a moved document with an anonymised reference in place of its link, the full link or number is held by the table on the home server, outside PresuPro (OD-43). The mark of an external invoice is the product's own record of the owner's statement: PresuPro does not learn by itself of an invoice made outside it (OD-26). Nor does it make a rectificativa or learn by itself of one made in Holded: a rectificativa has no record and no kind here. That a factura was corrected for its whole sum, by one rectificativa or by several together, is the owner's statement, given by the mark "withdrawn"; PresuPro adds up no sums of rectificativas and does not check it (OR-116, OD-42).

### Lifecycle candidate

A hand-over: sent, then confirmed or refused; sent, then needs reconciliation when the answer is lost, then confirmed or refused (R0-21). A Holded document other than a presupuesto is in force when it is confirmed and not withdrawn; this holds for a moved one of any such kind too, a proforma and a document whose kind is not recorded included (OD-40). A presupuesto, a moved one included, is in force when it is the only confirmed one of its estimate that is neither withdrawn nor replaced (OD-34, OD-40, OD-44). A confirmed Holded document in force may then become withdrawn (OR-98, OD-35), a factura also on the ground that it was corrected in Holded for its whole sum, by one rectificativa or by several together (OR-116, OD-42); the lines of a withdrawn factura become free. A partial correction is not by itself a ground for "withdrawn" and does not prevent it when the factura was deleted or made of the wrong kind; until the owner marks a partly corrected factura as withdrawn, it stays in force and its lines stay taken (OR-116, OD-41). A confirmed presupuesto in force becomes replaced when a newer presupuesto of the same estimate is confirmed; while the newer one is not confirmed, the earlier one stays in force (OR-113, OD-33). When a restored copy has lost a replacement and after the reconciliation an estimate has several confirmed presupuestos neither withdrawn nor replaced, none of them is in force until the owner chooses one; the chosen one is then in force and the others become replaced. Before the choice the owner may put a lost mark "withdrawn" on any of them again; if one is left, it is in force without a choice, and if none is left, the estimate has no presupuesto in force (OD-44). A replaced presupuesto does not become withdrawn, even if the owner deleted it in Holded: it is no longer in force, and its record stays in the history as replaced (OD-35). Withdrawing the presupuesto in force does not bring a replaced one back into force (OD-34). An external invoice: marked, then mark removed (OD-26); it is in force until the owner removes its mark (OD-40). When an external invoice is corrected for its whole sum, by one rectificativa or by several together, the owner removes its mark; this is an inference from OR-116 and OD-42, because an external invoice has no outcome "withdrawn" and removing the mark is what frees its lines (OD-26, OD-38). Where one external invoice has several marks, each has its own outcome: a mark is removed only whole and frees only its own lines, and the other marks stay (OD-38). A moved presupuesto in force leaves force as any other does: when the owner withdraws it, when a newer confirmed presupuesto replaces it (OD-25, OD-33), or when a restore leaves it among several confirmed ones and the owner has not chosen it (OD-44). Where several presupuestos of one estimate come by the move, the last confirmed is in force and the others come as replaced, which is an engineering reading of OD-34. "Sent", "refused", "marked" and "mark removed" are the author's names.

### Persistence candidate

Durable storage.

### Open questions

None.

## Model M12 — Price catalogue

### Meaning

A source of prices the owner has connected: the owner's own price list, a shop's offers or a regional reference book. Catalogues are connected independently and used together. The product needs it to know where a price comes from and to connect, update and disconnect one source without touching the others.

Created by "connect or update a price catalogue" (owner; agent), from an edition prepared by the importer or by the owner. Changed by loading a new edition (owner; agent) and by connecting and disconnecting. Read by the search in the window and by applying a price to a line.

- F01: catalogue identity: what a new edition and a disconnection address the catalogue by (inference: R0-20 has a catalogue updated by a new edition and disconnected on its own, so it is told apart from the others across editions)
- F02: kind: the owner's price list, a shop's offers or a regional reference book (decision: R0-20)
- F03: source name: the shop or the reference book the prices come from (decision: R0-20)
- F04: connected or disconnected (decision: R0-20)
- F05: edition in use: the edition prices are taken from now; the owner's price list has none (OR-51) (decision: R0-20)
- F06: region: the region a regional reference book is published for (decision: brief §6)

The identity and the kind are written once, at the first connection. The sources ask for no record of who connected it.

Has editions (M13), one of them in use; the owner's price list has items (M15) instead (OR-51). Named as the source by applied prices (M04), which do not need it present.

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Editions enter as files prepared by the importer or by the owner; PresuPro calls no shop (R0-27). The agent may load a catalogue (R0-23). No personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two catalogues of two shops are two sources even with the same prices; an applied price records which one it came from.
- Continuity: Yes. It stays the same catalogue from edition to edition and while it is disconnected and connected again.
- Identified by: PresuPro mints the identity when the catalogue is first connected; the one who loads a later edition names the catalogue it belongs to. This is an engineering reading. How a prepared edition names its source is the importer's contract, State 5. The owner's price list is one catalogue that exists once.

Author checks (not product rules):
- S1-05 Separation: No. An edition has its own life and is a model of its own (M13).
- S1-06 Structure: No. Kind and state are closed vocabularies.
- S1-11 Projection: No. The search index is derived and can be rebuilt from the connected catalogues (brief §6); the catalogue itself is primary.

### Source of truth

The product's own record of a connection. The shop or the publisher is the authority for the prices; PresuPro holds what the importer prepared (R0-27).

### Lifecycle candidate

Connected and disconnected (R0-20). A failed or interrupted load leaves the previous edition in use (frame, boundary "Files").

### Persistence candidate

Durable storage; brief §5 keeps catalogues in files of their own that are connected and disconnected, within PresuPro's one data directory.

### Open questions

None.

## Model M13 — Catalogue edition

### Meaning

One prepared publication of a catalogue's prices, loaded whole: the prices of a source as of one edition. The product needs it so that an applied price can say which edition it was taken from, and so that a new edition proposes replacements without rewriting estimates.

Created by loading a prepared edition (owner; agent), which the importer or the owner prepared. Not edited. It stops being the edition in use when a later edition of the same catalogue is loaded. Read by the search in the window, by applying a price and by comparing an applied price with a newer edition.

- F01: catalogue: the catalogue the edition belongs to (decision: R0-20)
- F02: edition designation: the name or date the source gives the edition (decision: R0-20)

Everything is written once, at the load. The sources ask for no record of who loaded it.

Belongs to one catalogue (M12). Holds catalogue price entries (M14). Named by applied prices (M04). The owner's price list has no editions of this model: an applied price taken from it names the item and the date of its change (OR-51).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). It enters across the file boundary from the importer; its input is a source of prices, never of changes to an estimate (frame, actor "Importer"). No personal data.

### Identity

entity

### Identity evidence

- Substitution: No. Two editions of one catalogue are two publications even when most prices are equal; an applied price names the one it was taken from.
- Continuity: Yes. It is the same edition while it is in use and after a later one replaced it; its prices do not change.
- Identified by: It is identified by its catalogue and the edition designation that the prepared file carries; PresuPro mints nothing. This is an engineering reading: R0-20 has the estimate keep "source and edition", so the designation is what an edition is known by.

Author checks (not product rules):
- S1-05 Separation: No. Its entries are values inside it (M14).
- S1-06 Structure: No.
- S1-11 Projection: No. It is the loaded content itself.

### Source of truth

An immutable observation of what the source published, as the importer prepared it. The publisher is the authority for the prices.

### Lifecycle candidate

No status of its own: which edition of a catalogue is in use is a fact of the catalogue (M12), and it moves to a later edition when one is loaded. An interrupted or malformed load creates no edition and leaves the previous one in use (frame, boundary "Files").

### Persistence candidate

Durable storage, in the catalogue's file.

### Open questions

None.

## Model M14 — Catalogue price entry

### Meaning

One position of a catalogue edition with its price as the source published it: what is sold or priced, in what unit, at what price and with what tax. The product needs it to search loaded catalogues and to apply a price to a line.

Created with its edition, by loading a prepared edition (owner; agent). Never changed. Read by the search in the window and by applying a price to a line (the current editor), which copies its values into an applied price.

- F01: edition: the edition the entry belongs to (decision: R0-20)
- F02: source code: the code the source gives the position (decision: brief §6)
- F03: name of the position (inference: R0-27 has the search in the window go over loaded catalogues, so a position has a name to be found by)
- F04: unit and base quantity: the unit the price is given for and how many units it covers (decision: INV-04)
- F05: supplier's original price and currency, as published (decision: brief §5)
- F06: IVA inclusion: included, without IVA or unknown (decision: brief §5)
- F07: IVA rate, when the source gives it (decision: brief §5)
- F08: composition: what a position of a regional reference book is made of (decision: brief §6)

All its facts are written once, at the load of its edition.

Part of one edition (M13). Its values are copied into an applied price (M04) when it is chosen for a line.

It follows its edition. Published prices; no personal data.

### Identity

value

### Identity evidence

- Substitution: Yes. An entry is fully described by its edition and its content; an equal entry of the same edition means the same.
- Continuity: No. An entry does not change. The next edition brings new entries; that two entries of two editions are the same position is told by the source code they carry.
- Identity applicability: It has no identity of its own. It is found inside its edition (M13), by the code the source gave it where there is one.

Author checks (not product rules):
- S1-05 Separation: No. All its facts come from one publication and are loaded together.
- S1-06 Structure: No. The IVA inclusion is a closed vocabulary of three; an unknown inclusion is kept as unknown and not guessed (brief §5). The composition is named by brief §6 without its parts; its shape follows the reference book chosen, which the brief leaves open.
- S1-11 Projection: No. It is the published price itself; the price without IVA worked out from it is a calculation and is not kept here.

### Source of truth

An immutable observation of what the source published. The shop or the publisher is the authority.

### Lifecycle candidate

No status vocabulary and no lifecycle of its own; it lives and goes with its edition.

### Persistence candidate

Durable storage, in the catalogue's file.

### Open questions

None.

## Model M15 — Owner's price list item

### Meaning

One position of the owner's own price list: the owner's own work or a usual price, with its price, unit and tax basis. The product needs it because the owner prices by own prices too, including positions no outside catalogue has, and changes them as working data.

Created and changed by the owner and the agent (OR-36). Archived and brought back by the owner only (OR-36). Its public mark is set and removed by the owner only (OR-72). Never deleted. Read by the search in the window and by applying a price to a line. The owner and the agent may also change the owner's code itself; the earlier code is then not kept and no longer names the item. This is an engineering reading: no source asks for a history of codes. A change of the name alone leaves the code as it is.

- F01: item identity: what a change and an archiving address the item by (decision: OR-36)
- F02: name of the position (inference: an item is offered for new lines (OR-36), so it has a name to be chosen by)
- F03: price (decision: OR-36)
- F04: unit (decision: OR-36)
- F05: tax basis (decision: OR-36)
- F06: archived mark: an archived item is no longer offered for new lines and stays in the history (decision: OR-36)
- F07: owner's code: the code the owner gave the item, by which a row of a loaded file names it; an item may have none, and then no row of a file names it (decision: OR-45)
- F08: changed at: the date the item was added, then the date of the last change of its price, unit or tax basis; an applied price names it (decision: OR-51)
- F09: public mark: that the owner marked the item as public (decision: OR-72)

The item identity is written once. The date of change is written at every change of price, unit or tax basis (OR-51). The sources ask for no author of an item.

Belongs to the owner's price list, which is one price catalogue (M12). Its values are copied into an applied price (M04) when it is chosen for a line.

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). It is working data that does not leave the workstation (OR-36), apart from the public edition below and the encrypted backup copy (OR-71). The agent adds and changes items; only the owner archives one and brings it back. What goes into the public edition of the price list the owner hands to the public estimator (R0-28) is decided by OR-72. The model has no field for personal data (R0-02); a name of a person or any other personal data typed into the name or the code of an item is not caught, which is an engineering reading of OR-96.

### Identity

entity

### Identity evidence

- Substitution: No. Two items with the same price are two positions of the list; each is changed and archived on its own.
- Continuity: Yes. A changed price, an archiving and a bringing back leave it the same item (OR-36). A row of a loaded file that carries the item's code is the same item and updates it (OR-45).
- Identified by: PresuPro mints the identity when the item is added, from nothing in its content; a change and an archiving keep it. When the price list is loaded from a file again, a row with the owner's code of an item is that item; a row with no code, or with a code no item has, adds a new item (OR-45). A code names at most one item of the price list, an archived one included: otherwise a row could not say which item it is. This follows from OR-45 and is an engineering reading.

Author checks (not product rules):
- S1-05 Separation: No. It is kept apart from the catalogue price entry (M14): that one is a published price that never changes, this one is the owner's working data that is edited and archived.
- S1-06 Structure: No.
- S1-11 Projection: No. It is the owner's primary data.

### Source of truth

The product's own record; the owner is the authority for the prices.

### Lifecycle candidate

Offered, then archived, and back to offered (OR-36). Never deleted. Estimates that applied it keep their applied values (R0-20).

### Persistence candidate

Durable storage. The owner's price list is the one catalogue the backup copies (brief §5).

### Open questions

None.

## Model M16 — Reason category

### Meaning

One kind of reason for a change of an estimate, such as a forgotten work or a wrong quantity. The product needs it so that the kind of a reason stays for analysis after the free text of an explanation is cleared, under a name the owner chooses.

The product starts with four categories: forgotten work or delivery, wrong quantity, material missing or replaced, other (OR-49). The owner adds a category and renames one (OR-49). Read by the owner and the agent when an explanation is written, and by the analysis of estimates.

- F01: category identity: what an explanation names the category by (inference: OR-49 lets the owner rename a category while explanations keep it for analysis, so an explanation has to name the category by something a rename does not change)
- F02: name: the words the owner sees and chooses (decision: OR-49)

The category identity is written once. The sources ask for no author and no date of a category.

Named by change explanations (M05), and through them by the copies of explanations in versions (M07).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07). The name is the owner's free words and is written without a name or address of a client (R0-02); a name of a person or any other personal data typed there against this is not caught, which is an engineering reading of OR-96. Only the owner changes the list (OR-49); the agent reads it.

### Identity

entity

### Identity evidence

- Substitution: No. Two categories are two kinds of reason even if the owner gives them similar names; each explanation names one of them.
- Continuity: Yes. A renamed category is the same category, and the explanations that carry it now show the new name (OR-49).
- Identified by: PresuPro mints the identity when the category is added, and for the four starting ones when the product is first set up, from nothing in the name. Renaming keeps it.

Author checks (not product rules):
- S1-05 Separation: No. It is a name and nothing else.
- S1-06 Structure: No.
- S1-11 Projection: No. The list is the owner's own data and cannot be worked out from the explanations.

### Source of truth

The product's own record; the owner is the authority for the list.

### Lifecycle candidate

No status vocabulary. OR-49 lets the owner add and rename; it names no removal, so none is given here. Whether a category in use may be removed or merged is left to the owner and State 2.

### Persistence candidate

Durable storage.

### Open questions

None.
