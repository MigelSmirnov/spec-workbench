# State 1 — Domain models

## Model M01 — Estimate

### Meaning

An estimate is the owner's calculation of one part of the work on an object, kept under a permanent identity from the moment its draft is created. It holds the working state that is edited freely: its lines, its tax mode, its editor and its link to a Registry project. The product needs it as the thing that is drafted, linked, edited, fixed into versions, archived and found again; "agreed" and "plan" are told for each estimate.

Created by "create a draft estimate without an object" (owner; agent) and by the one-time move of the existing estimates (owner). Before the move the owner points out, once, which small estimates were kept for an invoice and which common estimate each of them belongs to; one he does not point out is treated as an ordinary estimate, also when it has a recorded Holded document (OD-53). The move brings an ordinary estimate whose lines all have one IVA rate, with that rate as its tax mode; one whose lines have different IVA rates stays in the running service and is named in the report (OD-53). It comes with its lines and fee line, its fixed versions, the client's decisions on them and its issued documents; its Holded document, of which there is at most one, comes as an invoice of the estimate (M17, OD-53); a link or number that holds the earlier number or the client's data is replaced by an anonymised reference (OD-43); old comments and the notes of the versions do not move (OR-40, OR-70). Only a small estimate without a recorded Holded document can be a copy left by a failed sending, and the owner points such a copy out (OD-53). Any other small estimate that the owner pointed out as kept for an invoice, each one with a recorded Holded document among them, does not come as an estimate: it comes as exactly one invoice of the common estimate the owner names for it or, when that would lose a sum, a document or a decision of the client or when its lines have different tax rates, stays in the running service and is named in the report (OR-117, OD-53). No invoice is made from a small estimate without a recorded Holded document that the owner points out as a copy left by a failed sending: when it has an object and its lines all have one IVA rate, it comes as an estimate into the archive, with that rate as its tax mode; when it has no object, and so cannot be archived (OR-68), or when the rates of its lines differ, it stays in the running service (OD-53). That such a copy has no Holded document is told by the records of the running service alone, without a check of Holded; the report names every such copy (OD-53). Changed by: linking the draft to a Registry project (owner); changing or removing that link (owner; OR-67), until the first sending of an invoice of the estimate or the first record of an invoice made in Holded at it (OD-50); editing its lines (the current editor), which advances the revision; handing editing to the agent or taking it back (owner); choosing the tax mode and its marks (owner only); archiving and restoring (owner). Deleted by the owner only as a draft without an object at which no invoice was ever created, a cancelled one included, and no invoice has an attempt to send, and only when no reconciliation after a restore is unfinished (OD-12); its draft invoices are deleted with it (OD-50). Read by the owner and the agent, by the calculation core, by fixing a version, by comparison, by preparing an invoice and by giving the plan to a reconciliation of purchases.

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
- F12: taken version numbers: the numbers of versions that are not in the store after a restore from a copy but are taken in «Documents»; only the number is kept of such a version, whatever documents were found for it, and the next version gets a number greater than the greatest taken one; absent when no version was lost. That the estimate holds them is an engineering reading: a lost version has no record of its own to hold its number (decision: OD-12, OD-13)

Written once: the identity and who created the draft, at creation; the anonymised reference to the earlier number, at the move. A taken version number is written by the reconciliation after a restore, when it finds that the number is taken in «Documents» and the version is not in the store (OD-12, OD-13). The sources name no date of creation and no record of who archived an estimate or why, so none is carried.

Has lines (M02) and at most one organisation fee line (M03), explanations (M05), proposals (M06), versions (M07) and any number of invoices (M17; OR-102, OR-117). Refers to one Registry project by its number; a project may hold several estimates (R0-08).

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
- S1-11 Projection: No, it is a primary record. The total of the working estimate, the sums "agreed" and "plan" and the sum borne by the owner are calculated from lines, versions and decisions and are not facts of this model. Nor are the sums in all, invoiced and left, which are calculated from the latest accepted version and the links of the invoices (M17; OR-117, OD-49).

### Source of truth

The product's own record. Registry is the authority for the project number and for the object and client behind it; PresuPro keeps the number only (R0-02).

### Lifecycle candidate

Draft (no project number) to linked (a project number is set). A linked estimate is archived and can be restored (OR-13). A draft without an object can be deleted (OR-13) when it has no created invoice, a cancelled one included, none of its invoices has an attempt to send, whatever the outcome of that attempt, and no reconciliation after a restore is unfinished; its draft invoices are deleted with it (OD-50). Until that reconciliation ends no estimate is deleted, because it is not known whether an invoice of it was sent (OD-12). Tax mode: 21 %, 10 %, no IVA; the default is 21 % (OR-18). Editor: owner, agent (R0-22). A draft without an object is not archived (OR-68). The link can be changed or removed (OR-67) until an invoice of the estimate is first sent or one made in Holded is recorded at it (OD-50); an estimate whose link is removed is a draft again, which is an engineering reading. An estimate that came by the move without an object and with a created invoice can still be linked (OD-50). A draft without an object may have draft invoices; an invoice is sent, or recorded as made in Holded, only at an estimate with an object (OD-50). At an archived estimate no invoice is prepared or sent, no invoice made in Holded is recorded, no invoice is made in place of another and no found document is recorded in a moved draft: the estimate is restored first. An invoice it has can still be cancelled, its links changed, its outcome or kind named and its change into a factura marked (OD-50).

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

Belongs to one estimate (M01). Holds up to two applied prices (M04), one behind the client price and one behind the cost (OR-75). Explained by any number of explanations (M05). Addressed by proposals (M06). May stand in the base of an organisation fee line (M03). Copied into every version fixed while it exists (M07). Named by the links of invoice lines, each of which carries the sum it closes (M17; OD-49); since its identity is the same in every version, an invoiced line stays invoiced in a version accepted later (OR-105). It may be invoiced in part, by sum, and by several invoices (OR-117); no part of its quantity is kept as bought or invoiced (OR-111). Which purchases are tied to the line is known to Cabinet and is not a fact of this model; a scenario through Kernel joins them with the invoices of the line (OR-112).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). A line is addressed by its identity inside its estimate. The model has no field for personal data (R0-02). Names of lines and materials are calculation data the agent reads as they are; a name of a person or any other personal data typed into the text of a line is not caught, which is an engineering reading of OR-96. The internal side is not presented to the client (OR-09), and neither a snapshot nor the data of an invoice handed to «Documents» carries it (OD-36, OD-50). The borne-by-owner mark is the owner's alone to set (R0-23).

### Identity

entity

### Identity evidence

- Substitution: No. Two lines with equal content, as for two equal rooms, are still two lines: each is addressed by its own identity, has its own comments and is followed on its own from version to version.
- Continuity: Yes. A changed quantity, a changed price and a replaced material leave it the same line; its comments stay (OR-42).
- Identified by: PresuPro mints the identity when the line is added to the working estimate, from nothing in its content. Every change keeps it, the replacement of the material included (OR-42). Dividing a line in two, for instance when only part of its material is bought, is ordinary editing and has no operation of its own (OR-111): the line that is changed keeps its identity and the line that is added gets a new one, which is an engineering reading of OR-111 and OR-42. The copy of the line in a fixed version carries the same identity, which is what lets a comparison show "was, became" (OR-09). A moved line gets its identity at the move.

Author checks (not product rules):
- S1-05 Separation: The client side and the internal side change for different reasons, client conditions against the owner's cost, but OR-09 defines them as two sides of one line and they are compared together, so they stay in one model. The values of a chosen price are a value of their own (M04). Reasons and comments are separate (M05), because one of them may explain several lines. A zone was weighed as a model and kept as a fact: OR-41 gives it no purpose but grouping lines.
- S1-06 Structure: No. The composition of cost has three named parts (OR-54) and the kind is a closed choice of two (OR-55).
- S1-11 Projection: No. Three things about it are derived and are not kept as facts of their own: the client total is calculated from the quantity, the price and the discount (OR-57); the "was, became" of a replaced material is read from the comparison of versions (OR-42); and whether the line is invoiced, by which invoices and for what sum, is read from the links of invoices that name it (M17; OR-102, OR-117).

### Source of truth

The product's own record. Values copied from a catalogue belong to the line from the moment they are applied (R0-20).

### Lifecycle candidate

No status vocabulary of its own. A line exists from the moment it is added until it is removed from the working estimate; the fixed versions keep their copies. Two marks: borne by the owner, set and removed by the owner (OR-12, OR-64), and bought by the client (brief §5). A removed line is gone and is not restored; it stays only in the versions fixed while it existed (OR-52). Removing a line, whoever the current editor is, changes no link of an invoice that names it; while the line stands neither in the working estimate nor in any version, such a link closes nothing (M17, OD-49).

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

Belongs to one estimate (M01). Names lines of the same estimate (M02) as its base. Explained by explanations (M05). Copied into every version fixed while it exists (M07). Its share for the taken lines of an invoice is a separate line of that invoice, and that line is always linked to this fee line; an invoice line of its own may be linked to this fee line too (M17; OD-49).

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
- S1-11 Projection: No. Its amount is calculated, and so is the share of it that enters an invoice, from the taken lines that remain in the invoice and stand in its base and the percentage of the version they are taken from (OR-106, OD-24, OD-49); in the invoice that share is a separate invoice line, and an invoice in which no taken line remains has no such line (M17, OD-49). But the percentage and the choice of base lines are decisions of the owner that nothing else holds.

### Source of truth

The product's own record.

### Lifecycle candidate

No status vocabulary. It exists from the moment it is added until it is removed from the working estimate. An estimate holds at most one fee line (OR-53). Removing it changes no link of an invoice that names it; while it stands neither in the working estimate nor in any version, such a link closes nothing (M17, OD-49).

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

Created by "fix a version" (owner; agent, for comparison) and by the one-time move, which brings the fixed versions of a moved estimate. Its lines, prices and sums are never changed. Clearing the free text of the estimate removes the text of its comments and reasons and its note (owner; OR-31, OR-70); one version can be archived. Read by the owner and the agent, by comparison, by taking its lines into an invoice (M17; OD-49), and by handing its snapshot to «Documents» (owner only).

- F01: estimate: the estimate the version is a snapshot of (decision: R0-08)
- F02: number: issued at the moment of fixing; edits between two fixings spend no numbers; it is greater than the greatest number taken in the estimate, the numbers of versions lost in a restore included (M01) (decision: R0-08, OD-12)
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

Belongs to one estimate (M01). May be published by the owner as one offer (M08), also when the agent fixed it (OR-60). Receives client's decisions (M09, M10). Has records of its publication and of its estimate documents (M11). Its lines may be taken into invoices (M17), which belong to the estimate and not to the version (OR-117).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). The snapshot of it that is handed over, for the estimate document or for the publication of an offer, crosses the boundary to «Documents» together with the project number (R0-03). Every such snapshot goes as data, not as a file (OD-36); for the estimate document the data is JSON, and the file is made by «Documents» (OR-115). No such snapshot carries the internal side of the lines: the margin, the cost of a line with its composition, the applied price behind the cost, and the internal actual price of a line borne by the owner (OD-36); the data of an invoice that takes lines from the version does not carry it either (M17, OD-50). The version kept here holds the internal side of its lines (OD-36). Whether the comments, the reasons and the note of the version go to «Documents» is open, and the sources hold no binding decision on whether the client sees them (OD-36, State 5). The exact composition of the snapshot is otherwise decided with the operation (OR-115, State 5). The model has no field for personal data (R0-02), and PresuPro adds none to the text it copies (OR-96). Its note is free text: it is written without names and addresses and the window says so at input (R0-02), and it is cleared at the owner's wish (OR-70). A name or any other personal data typed against the notice into the note or into the explanations it copies is not caught, and may remain in Kernel after the text is cleared (OR-96). The text of the lines it copies is read as in M02. The agent reads it and may fix one for comparison (R0-23).

### Identity

entity

### Identity evidence

- Substitution: No. Two versions with equal content are still two versions: each has its number, and a client's decision, a publication and an estimate document belong to one exact version.
- Continuity: Yes, in a narrow sense. Its lines, prices and sums never change (R0-08), but it stays the same version while an offer, decisions and documents are attached to it, while it is archived and when its free text is cleared (OR-31, OR-70).
- Identified by: PresuPro mints the identity at the explicit fixing: the estimate's identity and the next number of that estimate. A repeated command returns the one version (R0-21). A moved version is identified by the new identity of its moved estimate and the number it had there; it keeps that number: this is an engineering reading of OR-40 and R0-11, since the client's decisions and the issued documents that move with it name an exact version.

Author checks (not product rules):
- S1-05 Separation: No. Everything in it is fixed in one action and stands together. The copies of lines, fee lines and explanations inside it are not models of their own: they never change apart from the version and mean nothing outside it; their typed shape is the State 6 closure. What happens to a version afterwards is separate: its publication (M08), the client's decision (M09, M10), the handing of its snapshot to «Documents» (M11) and the invoices that take lines from it (M17).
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

Created when the publication the owner ordered (owner only, R0-23) is confirmed by «Documents» or, when «Documents» does not know the outcome, by the owner's word that it exists (OD-54); a hand-over not yet confirmed is a record of M11 and no offer yet (R0-21). Also created by the reconciliation after a restore, for a publication found in «Documents» whose version is in the store with the same content (OD-13, OD-14), and by the one-time move, for a moved version whose publication document moves with it (OR-40; an engineering reading). Its status is changed by recording the client's decision (carried over by the agent, or put by the owner by hand) and by the publication of a newer offer of the same estimate. Read by the owner and the agent.

- F01: version: the version the offer publishes (decision: R0-08)
- F02: status: waiting, accepted, refused or replaced (decision: R0-08)
- F03: published at: the moment the waiting counts from; the object shows how long an offer has waited; it is the time by PresuPro's clock when the confirmation is recorded; for an offer that the reconciliation after a restore itself recorded, the date of publication given by «Documents»; for an offer that comes by the move, the moment of publication the running service recorded (decision: brief §3, OD-14)
- F04: publication document: the record of the publication made by «Documents» (M11); when two orders to publish the version are confirmed, the one confirmed first (decision: R0-03, OD-56)

Written once, when the offer is recorded: the version and the moment of publication, which is taken as "published at" says (OD-14). When a second order to publish the same version is confirmed later, the offer keeps the publication and the date confirmed first (OD-56).

Publishes one version (M07). Refers to its publication document (M11); when two orders to publish the version are confirmed, it refers to the one confirmed first, the other stays a record of M11 at the same version, and PresuPro tells the owner of it (OD-56). Its decision comes from the client answer copies (M09) and the owner's manual marks (M10) on the same version; both kinds may stand on it (OR-61).

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). Only the owner publishes; the owner gives no standing approval for it (R0-23). The offer holds no personal data: the client is known to Registry and «Documents» (R0-03).

### Identity

entity

### Identity evidence

- Substitution: No. Each offer is the publication of one exact version and takes its own decision of the client.
- Continuity: Yes. It is the same offer while it waits and after it ends.
- Identified by: It is identified by the version it publishes: an offer is that version, published (R0-08). PresuPro creates it when the publication is recorded as confirmed, by the reconciliation after a restore or by the move. That a version has at most one offer is an engineering reading of R0-08 and OD-56: when a second order to publish the same version is confirmed too, no second offer appears, and the offer keeps the publication and the date confirmed first (OD-56).

Author checks (not product rules):
- S1-05 Separation: No. It is kept apart from the version because a version exists without being published and its lines, prices and sums never change, while the offer changes with the client's answer. It is kept apart from the document record (M11) because that one tells whether the publication reached «Documents», and this one what the client did with it.
- S1-06 Structure: No. The status is the offer's own closed vocabulary (R0-08) and stands for nothing else.
- S1-11 Projection: Not wholly. The publication and its moment are facts nothing else holds. Accepted and refused follow from the decision records (M09, M10) and replaced from a newer offer; whether the status is kept or worked out from them is left to the later states.

### Source of truth

The product's own record of a publication. What the client sees in the portal is held by «Documents», and the first record of the client's answer by the decisions service (R0-11).

### Lifecycle candidate

Waiting, then accepted, refused or replaced (R0-08). Waiting has no time limit and is closed by an answer, a manual mark or a replacing offer (R0-11). An offer is replaced when a newer offer of the same estimate is published, whatever its state then (R0-08). A publication that «Documents» confirms late, after its own refusal or after the owner's word that it does not exist, is not newer than an offer published after it, although its confirmation is recorded later: it does not replace that offer, and PresuPro tells the owner of it (OD-56).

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
- Continuity: Yes. It stays the same record when the owner withdraws it (OR-50). Nothing else about it changes; a later action that needs an accepted version, such as sending a factura with lines taken from the estimate (OD-50), relies on a mark in force when the acceptance was recorded by hand. A Holded presupuesto needs no mark (OR-114).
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

## Model M11 — Hand-over to Documents

### Meaning

The record of one hand-over to «Documents»: of a version's snapshot, for the estimate document (OR-115) or for the publication of an offer, or of an invoice's data, which is one attempt to send that invoice to Holded (OR-117, OD-50). It keeps what came back: the outcome and, for a document that was made, its link or number, amount and checksum. PresuPro keeps no file of a document (R0-03, OR-115) and no payment (OR-103). The product needs the record so that the history ties a document to the exact version or to the exact data of the invoice it was made from, so that a failed sending stays an attempt of the same invoice, and so that a lost answer never leads to a second document: PresuPro sends nothing again until the outcome is known or named by the owner (R0-21, OD-27, OD-50, OD-54). What is invoiced is told by the invoice (M17), not by this record.

Created when the owner hands a version's snapshot to «Documents» or sends an invoice (owner only, R0-23, OD-50), from the window or at a node of a scenario where Kernel stops for the owner's approval. Changed when the answer arrives, when the outcome is confirmed by reconciliation, when the owner names an outcome that «Documents» does not know (OD-50, OD-54), or when «Documents» answers late, after an earlier answer or after the owner's word (OD-56). Cancelling or redoing an invoice, or marking that its presupuesto became a factura, changes the invoice (M17) and not this record. Read by the owner and the agent, and by the invoice, which takes its document facts from here. Also created by the reconciliation after a restore: for an estimate document or a publication found in «Documents», only at a version that is in the store with the same content (OD-13); for a finished Holded document whose invoice is in the copy but whose attempt is not, as a confirmed attempt of that invoice, also when the copy holds a refused attempt of it, which is an engineering reading of OD-56; and for a document that «Documents» calls still being created, which is an unfinished hand-over even when the copy has no record of it (OD-21). That such an unfinished hand-over is a record of this model with the outcome "sent", and for a Holded document an attempt of its invoice (M17), is an engineering reading. A finished Holded document whose invoice is not in the copy gets no record here: the invoice made for it has no attempt and holds the document facts itself (M17, OD-56). The reconciliation takes nothing away from a record the copy already has (OD-13). Also created by the one-time move, for an issued estimate document or publication of a moved estimate (OR-40); a moved Holded document comes as an invoice with its own document facts and no record here (M17, OD-53, OD-56).

- F01: action identity: what a repetition of the same hand-over is recognised by; for a hand-over the owner orders in PresuPro it is set before anything is sent (inference: R0-21 keeps an action whose answer was lost at "needs reconciliation" until its outcome is confirmed or named by the owner, and a lost answer never leads to a second document: PresuPro sends nothing again until the outcome is known or named by the owner (OD-27, OD-50, OD-54), so the action has to be known before its answer)
- F02: version: the version whose snapshot was handed over, for an estimate document or a publication; absent for an attempt to send an invoice (decision: R0-03)
- F03: kind: estimate document, publication of an offer, invoice sent as a presupuesto or invoice sent as a draft factura; the file format of an estimate document is the matter of «Documents» and is not a kind; for an invoice it is the kind that was sent, and the kind the invoice has now is in M17; on an attempt to send an invoice whose kind «Documents» did not name to the reconciliation after a restore it is absent until a later answer of «Documents» names it, and that answer fills it in (OD-56); a kind the owner names is a fact of the invoice and is not written here (OD-52) (decision: R0-03, OR-107, OR-115, OR-117, OD-52, OD-56)
- F04: link to the document or its number; a number that can be kept is kept in the same way as a link, also for an estimate document and a publication, and also when it is the only one known (OD-53); absent when neither was recorded or given, and when the owner said that the document of a sent invoice exists and its link or number holds the client's data or the earlier number of the estimate, and nothing is then kept in its place; for a moved document whose link or number holds the earlier number of the estimate or the client's data, an anonymised reference of that document in its place, while the full link or number is kept on the home server, outside PresuPro, in the table that holds the earlier numbers of estimates (decision: R0-03, OD-43, OD-50, OD-51, OD-53)
- F05: amount of the document; absent where it was not recorded or given (decision: R0-03, OD-43, OD-50)
- F06: checksum of the document; absent where it was not recorded or given (decision: R0-03, OD-43, OD-50)
- F07: outcome: sent, confirmed, refused, needs reconciliation or failed; "confirmed" comes from «Documents» or from the owner's word that the document exists, and "failed" is the owner's word that it does not exist, when «Documents» does not know the outcome; a refused or failed hand-over becomes confirmed when «Documents» later reports a finished document (OD-56) (inference: R0-21 names "needs reconciliation" and a confirmed outcome, OD-50 names a refused sending, and OD-50 and OD-54 let the owner say that a document of unknown outcome exists or does not; "sent" is the author's name for the time before an answer, and "failed" is the author's name for the owner's word that the document does not exist, after OD-54, which calls such a publication or order failed)
- F09: invoice: the invoice this record is an attempt to send (M17); absent for an estimate document or a publication (decision: OR-117, OD-50)
- F10: data sent: for an attempt to send an invoice, the exact data that went out; absent on an attempt recorded by the reconciliation after a restore when the data is not known, which is an engineering reading (decision: OD-50)
- F11: answers: everything «Documents» answered about this hand-over, a refusal included; every answer is kept, and a later one does not take the place of an earlier one (OD-56); kept apart from the owner's word (F12), also when an answer comes after that word; absent while no answer has come (decision: OD-50, OD-56)
- F12: owner's word: that the document or publication exists or does not exist, said when «Documents» does not know the outcome; kept apart from the answer (F11), so neither takes the place of the other; absent when the owner named no outcome (decision: OD-50, OD-54, OD-56)

Written once, at the command: the action identity, the kind, the version or the invoice and, for an invoice, the data sent. Written when an answer comes or the outcome is settled: the answer, the owner's word, the link or number, the amount and the checksum. Every answer of «Documents» is kept, a later one beside the earlier ones (OD-56). Once the document is confirmed, by «Documents» or by the owner's word, a later answer adds only the facts that are missing, the kind that was sent among them, and replaces none that is recorded (OD-56). A late answer after the owner's word is written beside that word (OD-56). When the owner says that the document exists, he gives its number or link, for an invoice only when it holds neither the client's data nor the earlier number of the estimate; otherwise both stay absent, and the invoice still counts as created (OD-50, OD-51). He need not name the amount (OD-50). That the amount and the checksum are absent after the owner's word unless he or «Documents» gave them is an engineering reading. For a record made by the reconciliation after a restore each fact is written once: those known then when the record is made, and the rest when the outcome is settled or when a later answer of «Documents» names what is still missing (OD-56); that the record is filled in this way before the outcome is settled is an engineering reading of OD-13 and OD-21. For a record that comes by the move these facts are written once, at the move, with an anonymised reference in place of a link or number that holds the earlier number of the estimate or the client's data, and a fact the running service did not record stays absent (OD-43).

A record of an estimate document or a publication belongs to one version (M07); an attempt to send belongs to one invoice (M17), and through it to an estimate (M01). A version is published as one offer and has any number of estimate documents (OR-86); an order that failed may be given again (OD-54), and when both orders to publish one version are then confirmed, both records stay and the offer keeps the publication confirmed first (M08, OD-56). An invoice has any number of attempts, and refused and confirmed ones may stand at the same invoice (OD-56). A new sending is made only while the invoice has no confirmed attempt, and only after the last attempt was refused or the owner said that no document exists (OD-50, OD-56). While an outcome is unknown and the owner has not named it, a second such estimate document, a second publication of the same estimate and a second sending of the same invoice are refused (OD-13, OD-50); another invoice of the same estimate is not held back (OD-27). A record of the kind "publication of an offer" stands behind an offer (M08). Which estimate lines an invoice closes is told by its links (M17), not here.

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). A hand-over crosses the boundary to «Documents»; whatever its kind, it goes as data and without the internal side of the lines (OD-36, M07), and the data of an invoice carries no client's data (OD-50). The link of a hand-over leads to a document with personal data that «Documents» keeps; the link, the amount and the checksum may pass through Kernel, and the record has no field for personal data (R0-03, R0-05). A link or number of a moved document that holds the earlier number of the estimate or the client's data does not come into PresuPro; the record holds an anonymised reference in its place (OD-43). The number or link the owner gives when he says that the document of a sent invoice exists is written without the client's data and without the earlier number of the estimate; one that holds them is left out and stays absent (OD-50, OD-51). Personal data typed into the number or link against this is not caught, which is an engineering reading of OR-96. The agent reads the record and cannot create one or name its outcome (R0-23, OD-50).

### Identity

entity

### Identity evidence

- Substitution: No. Each record stands for one particular hand-over; two documents with the same amount are two documents, and two attempts to send one invoice with the same data are two attempts.
- Continuity: Yes. It is the same action while its answer is awaited, when the answer is lost and when the outcome is confirmed or named by the owner. A new attempt to send the same invoice after a refusal, or after the owner's word that no document exists, is another record, and so is a new order of a publication or an estimate document; the old ones stay (OD-50, OD-54).
- Identified by: For a hand-over the owner orders, PresuPro mints the identity when the owner gives the command, before anything is sent, so that a repeated command and a late answer meet the same record (R0-21). This is an engineering reading. The link, the number, the anonymised reference in their place and the checksum are facts, not the identity. Whether a record made by the reconciliation after a restore takes the identity «Documents» knows the hand-over by or gets a new one is not settled by the sources; it is left to State 5, with the operation. A record that comes by the move gets its action identity at the move. Only confirmed documents move, since OR-40 names the links to issued documents; this is an engineering reading. Each comes with those of its link, amount and checksum that the running service recorded, and a fact it did not record is absent. Where the recorded link or number holds the earlier number of the estimate or the client's data, an anonymised reference stands in its place, and the same rule holds for the other facts: a missing one is absent, and the document and its estimate move all the same (OD-43). Moved Holded documents follow this too, as invoices (M17, OD-53).

Author checks (not product rules):
- S1-05 Separation: No. The request and its answer are one outside action. The kinds are kept in one model because each is one hand-over to «Documents» with the same facts of the answer: link, amount, checksum and outcome (R0-03); that is an engineering reading. The invoice is a model of its own (M17): it lives before the first attempt, through all of them and after them, and has its own lines, links and cancellation.
- S1-06 Structure: No. Kind and outcome are closed vocabularies. The record names either a version or an invoice; one that names an invoice is an attempt to send it, also when the kind that was sent is not known (F03, OD-52). The data sent is a copy of the invoice's content as it went out (M17); its exact composition is decided with the operation, in State 5. Cancellation is not an outcome here: it is a fact of the invoice (M17, OD-51).
- S1-11 Projection: No. It is the only place where PresuPro knows what was handed over, what data went out for an invoice and what came back. Whether an invoice is a draft, refused, of unknown outcome or created is worked out from its attempts here, its origin and, for a draft that came by the move from a small estimate, the document the owner recorded in it (M17, OD-53). Which lines of the estimate are invoiced, and for what sum, is worked out from the invoices and their links and not from these records (M17, OD-49).

### Source of truth

The product's own record of an outside action. «Documents» is the authority for the document it made and for its file; the link names it and does not transfer authority (R0-03). When «Documents» does not know the outcome, the record rests on the owner's word, and PresuPro assumes no outcome without it (OD-50, OD-54). For a moved document with an anonymised reference in place of its link, the full link or number is held by the table on the home server, outside PresuPro (OD-43). An invoice made directly in Holded has no record here, since PresuPro did not send it; it is recorded in M17 (OD-51). Nor has a document found in Holded for a draft made by the move from a small estimate: the owner records it in that draft (M17, OD-53).

### Lifecycle candidate

Sent, then confirmed or refused; sent, then needs reconciliation when the answer is lost, then confirmed or refused (R0-21) or, when «Documents» does not know the outcome, confirmed or failed by the owner's word (OD-50, OD-54). A confirmed publication is followed by the record of the offer (M08), and a confirmed estimate document counts as issued (OD-54); a confirmed attempt makes its invoice created (M17, OD-50). After a refusal or a failure a new hand-over is another record. Confirmed is final: a later answer does not take it off, and a discrepancy is shown to the owner (OD-56). When «Documents» confirms the same hand-over twice with different facts, the facts of the first confirmation stay, the later answer only adds missing ones, and the discrepancy is shown to the owner (OD-56). Refused and failed stay unless «Documents» later reports a finished document: the record then becomes confirmed (OD-56). If the invoice already had a confirmed attempt, its document stays the earlier one, and PresuPro tells the owner of the extra document in Holded and cancels nothing because of that document (OD-56); an invoice whose replacement is already created in Holded is cancelled by itself because of that replacement, once none of its attempts has an unknown outcome (M17, OD-51). After the owner's word that the document exists, a late answer only adds missing facts; one that says the opposite leaves the outcome as it is, and the discrepancy is shown to the owner (OD-56). The same holds for a publication and an estimate document (OD-56). What happens to a created invoice later, its cancellation, its redoing and the change of its kind, is told in M17 (OD-51). "Sent" and "failed" are the author's names.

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

## Model M17 — Invoice

### Meaning

An invoice («Счёт») is a document at an estimate that asks for payment for a piece of the estimate or for all of it. It has its own lines, and each line shows what it closes in the estimate (OR-117). It goes to Holded as a presupuesto or as a draft factura. The product needs it so that the owner can ask for money without a new estimate or a new version, so that a failed sending stays an attempt of the same invoice, and so that the estimate can show how much there is in all, how much is invoiced and how much is left (OR-117). It is not a payment: payments are kept by Cabinet (OR-103).

Created when the owner or the agent prepares a draft invoice at an estimate, with or without an object, that is not in the archive (OD-50); when the owner makes a new invoice from a created one that is not cancelled, in order to redo it, at an estimate that is not in the archive (OD-50, OD-51); when the owner records an invoice made directly in Holded, at an estimate with an object that is not in the archive (OD-50, OD-51); when the reconciliation after a restore finds a Holded document, finished or still being created, whose invoice is not in the copy (OD-12, OD-21, OD-52); and by the one-time move, from a Holded document of a moved estimate or from a small estimate that was kept for an invoice (OR-117, OD-53). Changed by editing its content and links while it has neither a created document nor a sending of unknown outcome, also after a refusal or the owner's word that the last sending made no document (the owner or the agent, whoever is the current editor of the estimate; OD-50, OD-56); by changing its links when it has a created document or a sending of unknown outcome (owner only; OD-49, OD-50); by the owner's choice of the kind at sending (OR-107); by the owner's mark that a presupuesto became a factura in Holded (OD-51); by the owner naming the kind of a created invoice that has none: one moved with its Holded document, one found after a restore, or one that was a draft in the restored copy and was confirmed by the reconciliation (OD-52, OD-53); by the owner recording, in a draft made by the move from a small estimate, the document found for it in Holded, while the estimate is not in the archive: its kind and amount, and its link or number when that can be recorded (F09; OD-50, OD-51, OD-53); by the owner adding the sum without IVA or the tax mode that «Documents» did not name for an invoice found after a restore (OD-52); and by cancelling, which is the owner's action with a reason or happens by itself once the invoice made in its place is created in Holded and no attempt of the invoice itself has an unknown outcome (OD-51). Nothing is changed in a cancelled invoice (OD-51). A draft invoice is deleted together with its estimate when that estimate is a draft without an object that can be deleted: none of its invoices was ever created, a cancelled one included, or has an attempt to send (M01, OD-50). Sending is the owner's alone and adds an attempt in M11 (OD-50). Read by the owner and the agent, by the estimate when it shows what is invoiced and what is left, by the preview and the sending, and by a scenario through Kernel that joins it with payments and purchases (OR-103, OR-112).

- F01: invoice identity: what an edit, a sending, a link and a cancellation address the invoice by (inference: OR-117 and OD-50 make every sending an attempt of the same invoice, and OD-51 keeps a cancelled one in the history, so the invoice has to be told from every other one through all of this)
- F02: estimate: the estimate the invoice stands at (decision: OR-117)
- F03: kind: presupuesto or factura, as it is now; chosen by the owner at sending, which does not mean that a document already exists; absent before the choice and on a created invoice whose kind is not yet named: one moved with its Holded document, one found after a restore, or one that was a draft in the restored copy, a draft with a refused sending included, and was confirmed by the reconciliation; for an invoice confirmed or found after a restore it is the kind «Documents» named or, when they named none, the one the owner names, which is a fact of the invoice and not of the attempt (OD-52); a kind chosen for another sending, one that failed, is not the kind of the confirmed document, so it does not stand as the kind of the created invoice (OD-56); a kind that «Documents» name only in a later answer becomes the kind of the invoice only if the owner has not named one yet (OD-56); a found invoice whose attempt ended in a refusal or the owner's word that no document exists is an ordinary draft, and its kind is chosen at sending (OD-52); at the one-time move, a Holded document that the running service recorded as invoice becomes an invoice of the kind factura, and one recorded as estimate becomes a presupuesto; a proforma, and a document whose kind the running service did not record, become an invoice without a kind, which the owner names; a draft invoice that the move makes from a small estimate without a recorded Holded document has no kind and gets it when the owner sends it or records in it the document found in Holded (OD-53) (decision: OR-107, OR-117, OD-51, OD-52, OD-53, OD-56)
- F04: origin: prepared in PresuPro, recorded by the owner as made in Holded, found by the reconciliation after a restore, brought by the move with a Holded document, or brought by the move as a draft, from a small estimate for which the running service recorded no Holded document; a found invoice that became an ordinary draft and was then created by a new sending keeps its origin but is an ordinary created invoice, so what this model says of a created invoice found after a restore does not concern it (OD-52) (inference: OD-51 says PresuPro does not send an invoice made in Holded, and OD-53 brings both invoices that have a Holded document, whose facts may be missing, and drafts made from small estimates without a recorded document; neither has an attempt at the move, so without the origin an invoice whose document facts are missing could not be told from a draft that was never sent; a moved draft in which the owner later records the document found in Holded keeps its origin and is told to be created by that recorded document; an engineering reading)
- F05: version of the taken lines: the one version all lines taken from the estimate come from; absent when the invoice has only lines of its own (decision: OD-49)
- F06: tax mode: one for the whole invoice; the mode of the version the lines are taken from; when the invoice has only lines of its own, the mode of the estimate, which the invoice follows until it is sent and the attempt then fixes (OD-49); after a refusal or the owner's word that no document exists the mode is taken by this same rule again, from the lines the invoice then has, so an invoice left with only lines of its own follows the mode of the estimate until the next sending (OD-49); for an invoice recorded as made in Holded, the mode of the estimate unless the owner names another (OD-51); for an invoice found after a restore, the mode «Documents» named or, when it named none, the one the owner added, absent until then; once the attempt of a found invoice ends in a refusal or the owner's word that no document exists, the invoice is an ordinary draft and takes its mode by the same rule as any invoice prepared in PresuPro (OD-49, OD-52); an invoice made to redo another does not copy the mode of the earlier one but takes its own by the same rule as any invoice prepared in PresuPro, also when the earlier one was made in Holded with another mode, and only an invoice made by the move from a small estimate is redone differently (OD-51): it keeps the tax mode of that small estimate, which is the one rate of all its lines, even when the common estimate it now stands at has another mode, and an invoice made in its place keeps the same mode (OD-53); neither of these two takes lines of a version with another mode (OD-49) (decision: OD-49, OR-18, OD-51, OD-52, OD-53)
- F07: invoice lines: for each line its number inside the invoice, its name, its sum without IVA and how it came about: taken from the estimate, put together from several estimate lines, a line of the invoice's own, or the share of the organisation fee; a line of its own is written in by hand, or comes from dividing a line or from putting lines together when one of them is a line of its own (OD-49); a line taken or put together from estimate lines also keeps the identities of the estimate lines it came from, and a change of its links does not change them, while a line of its own has none (OD-49); a line already put together from estimate lines counts as a taken one when it is put together again, and the new line keeps the identities of the estimate lines of all the lines joined (OD-49); a taken line shows the client side of its estimate line as it stood in the version; a line put together from estimate lines equals their sum, without the share of the fee (OD-49); the share of the fee is calculated from the taken lines that remain in the invoice, and when none remains the invoice has no line for it (OD-49); an invoice moved from a Holded document of an estimate has all the lines of its version, and one made by the move from a small estimate has the lines of that estimate, its organisation fee included, as lines of its own, with their earlier sums and without links at the move; the lines are those of the one state the running service keeps of the small estimate, and there is no version they are taken from (OD-53); an invoice made to redo another starts with a copy of its lines and of those of its links whose estimate line stands in the working estimate or in a version, under line numbers of its own (OD-49, OD-51); an invoice recorded as made in Holded, or a created one found after a restore, whether its document was found finished or still being created, has one line of its own, for the amount of the document without IVA, which the owner names for the first and «Documents» or, failing that, the owner for the second; the line of a found invoice has a general name given by PresuPro, with neither the client's data nor the data sent in it (OD-50), and has no link when it appears, and data known to have been sent is a fact of the attempt (M11) and not the content of the invoice (OD-52); a found invoice has this line once it is created and both its sum and its tax mode are known; before that it has no line, and the sum or the mode already known is shown to the owner (OD-50, OD-51, OD-52); a found invoice whose attempt ended in a refusal or the owner's word that no document exists is an ordinary draft, and its lines are written in anew, whether the data sent is known or not; when a new sending of it is confirmed, its lines are those that were sent (OD-52) (decision: OR-117, OD-49, OD-50, OD-51, OD-52, OD-53)
- F08: links: each link joins one invoice line with one line of the estimate, named by its permanent line identity, and carries the sum without IVA that the invoice line closes there; a link is made to a line that stands in the working estimate or in any fixed version of the same estimate, and it stays when that line is removed; while the line stands in neither, the link closes nothing (OD-49); an invoice line may have several links or none, but at most one with the same estimate line, so a new sum replaces the earlier one, and the links of one line together are not more than its sum; the share of the organisation fee is always linked to its fee line (M03), and a line of the invoice's own may be linked to the fee line too (OD-49) (decision: OR-117, OD-49)
- F09: document facts of an invoice that has no attempt in PresuPro: the link or number of the Holded document, its amount and its checksum, each absent where it was not recorded or given; for a document the move brought whose link or number holds the earlier estimate number or the client's data, an anonymised reference in its place; for an invoice made directly in Holded and for a document found for a moved draft, a link or number that holds the client's data or the earlier estimate number is not recorded: both are absent, nothing is kept in their place, and the kind and the amount are recorded (OD-51); a draft made by the move from a small estimate has no document facts until the owner records in it the document found for it in Holded, and with that record it is a created invoice, also when the link and the number are absent (OD-51, OD-53) (decision: OD-51, OD-52, OD-53, OD-43, OD-56)
- F10: earlier invoice: the created invoice this one is made from in order to redo it; absent otherwise (decision: OD-51, OD-52)
- F11: cancellation: the mark that the invoice is cancelled, with the owner's reason when the owner cancelled it, or as the result of the invoice made in its place being created in Holded; absent while an attempt of this invoice has an unknown outcome, also when the invoice made in its place is already created (decision: OD-51)
- F12: reference to the earlier number: an anonymised reference of this invoice, kept in place of the number that the small estimate it was made from had in the running service; the earlier number does not come into PresuPro, and the table that joins the reference to it stays on the home server; only on an invoice made by the move from a small estimate (decision: OD-53)
- F13: attempt that gives the document: which confirmed attempt (M11) the document of the invoice belongs to; when several are confirmed, the one confirmed earlier, and when the reconciliation after a restore found several finished documents and the copy holds no confirmed attempt, the one recorded first; absent while no attempt is confirmed (decision: OD-56)
- F14: sum without IVA of the document of an invoice found after a restore: named by «Documents» or, failing that, by the owner; kept at the invoice and shown to the owner also while the invoice has no line yet, because its document is still being created or its tax mode is not known (OD-50, OD-52); absent until it is named; an invoice created by a new sending, after the found attempt ended in a refusal or the owner's word that no document exists, does not need it, since its content is what was sent (OD-52) (decision: OD-50, OD-52)

Written once: the identity, the estimate, the origin and, for an invoice made to redo another, the earlier invoice; an engineering reading. The anonymised reference of an invoice made from a small estimate is written at the move (OD-53). The number of an invoice line and the estimate lines it came from are written when the line appears and stay (OD-49). The content, that is the lines, the version of the taken lines and the tax mode, is edited only while the invoice has neither a sending of unknown outcome nor a created document (OD-50). For a created invoice found after a restore, the sum without IVA and the tax mode are written as «Documents» named them or, where it did not, as the owner adds them later; the sum is kept as soon as it is known (F14), and the one line appears when both are known (OD-52). A kind missing on a created invoice, whether moved with its document, found after a restore or a draft in the restored copy that the reconciliation confirmed, is also named by the owner later (OD-52, OD-53). Which attempt gives the invoice its document is written when the first one is recorded as confirmed, and a later confirmation of another attempt does not change it (F13, OD-56). Until the invoice is cancelled, the links stay changeable (OD-49), and the kind can still change from presupuesto to factura (OD-51). The cancellation is put by the owner, with the reason, or by itself once the new invoice is created and no attempt of the earlier one has an unknown outcome (OD-51), and PresuPro does not take it off; the owner puts it again only where a restored copy does not hold it (OD-52). Document facts held here are written when the invoice is recorded, found or moved or, for a draft made by the move from a small estimate, when the owner records in it the document found in Holded; what was not recorded or could not be recorded then is absent (F09; OD-51, OD-53). The sources name no author and no date for an invoice or its cancellation, so none is carried.

Belongs to one estimate (M01), which may have several invoices (OR-102). Its taken lines come from one version (M07): in a draft, any fixed one; for an invoice PresuPro sends as a draft factura, the latest accepted one, and for one it sends as a presupuesto, any fixed one (OD-49); for an invoice moved from the Holded document of an estimate, the version that document was made for (OD-53). When the lines of a factura are not from the latest accepted version, its sending is refused, and PresuPro does not change the lines itself (OD-49). A presupuesto that the owner marks as become a factura is the same invoice with its kind changed, so its taken lines keep their version, accepted or not; the lack of the client's consent does not forbid the mark (OD-51). Lines of its own need no version (OD-49); the lines of an invoice made by the move from a small estimate are such lines, so they need no accepted version even when the common estimate has none (OD-53). A link tells its estimate line (M02) or fee line (M03) by the permanent identity of that line, which is the same in the working estimate and in every version, so an invoiced line stays invoiced in a later version (OR-42, OR-105). Removing a line from the working estimate changes no link, so the current editor, the agent included, may remove a line that an invoice names, and the links of a created invoice or one of unknown outcome are still changed by the owner alone (OD-49, OD-50). While the line stands neither in the working estimate nor in any version, the link closes nothing and its sum is shown as a sum without a link; for a cancelled invoice, which closes nothing at all, no such sum is shown (OD-49). A link tells its sum by carrying it: the whole price of the estimate line when a line is taken or put together from several, and the sum named at linking for a line of the invoice's own (OD-49). The lines of an invoice moved from a Holded document of an estimate, the share of the fee included, are linked at the move to their estimate lines for the whole price (OD-53). So an advance of 500 € linked to a line of 1 000 € leaves 500 € on that line (OR-117). Several invoices may be linked to one estimate line; when one of them is cancelled, only its own links stop counting, and the links of the others go on counting (OD-49, OD-51). The share of the organisation fee is a separate invoice line, always linked to its organisation fee line; a line of the invoice's own may be linked to the fee line too (M03; OD-49). An invoice may be made from one earlier invoice (M17) in order to redo it, and it remembers that invoice; an invoice has at most one such replacement that is not yet created, while the number of redoings is not limited (OD-51, OD-52). It has any number of attempts in M11. Each attempt names its invoice; M11 holds the data sent, the answer, the link, the amount and the checksum and is the authority for them, and M17 is the authority for the current content, links, kind and cancellation. When a finished document is reported for one more attempt of an invoice that already has a confirmed one, the document of the invoice stays that of the earlier confirmed attempt (OD-56). When the reconciliation finds several finished documents of an invoice that is in the copy without a confirmed attempt, its document is the one recorded first; the invoice remembers which (F13), and the others are shown to the owner (OD-56). An invoice with no attempt holds its document facts itself: one made in Holded, one moved with a document or with a document found for it later, and one found by the reconciliation with a finished document (OD-56). After the owner marks that a presupuesto became a factura, the current kind is in M17, and the attempt in M11 still tells the kind that was sent, where it is known (OD-52). The client's consent is read from the decisions on the version (M09, M10) when a factura is sent (OD-50). Payments and purchases are in Cabinet and are joined by a scenario (OR-103, OR-112). A rectificativa has no record here: a factura corrected by one for its whole sum is cancelled by the owner as any invoice, and one corrected in part keeps its earlier sum, the difference being seen in Holded (OD-51). Open for State 2: what happens when the amount or the content of a document the owner records in a moved draft differs from the lines of that draft; OD-53 says only which facts the owner records.

One owner, no tenants. Every caller is checked by its token, apart from knowing an identity (R0-05, R0-07); nothing is reachable from the internet (R0-06). The agent reads invoices and may prepare one and edit its content and links, whoever is the current editor of the estimate, while it has neither a created document nor a sending of unknown outcome; this holds after a refusal or the owner's word that no document exists, also for an invoice found after a restore that became an ordinary draft this way, for a draft that came by the move and for a draft made to redo another invoice (OD-50, OD-51, OD-52, OD-53). Only the owner sends an invoice, names the outcome of a sending and cancels an invoice (OD-50), and only the owner makes a new invoice from a created one (OD-51). While an invoice has a created document or a sending of unknown outcome, only the owner changes its links, whether it was prepared in PresuPro, made in Holded, found after a restore or moved with its document (OD-50, OD-51, OD-52, OD-53). Only the owner records an invoice made in Holded, records in a moved draft the document found for it in Holded, marks that a presupuesto became a factura, names the kind of a created invoice that has none, whether moved with its document, found after a restore or a draft in the restored copy that the reconciliation confirmed, and adds the sum without IVA or the tax mode that «Documents» did not name for a found one (OD-51, OD-52, OD-53). The invoice crosses the boundary to «Documents» when it is sent, as data, without the internal side of the lines and without the client's data (OD-36, OD-50). The model has no field for personal data (R0-02). The number or link that the owner enters, for an invoice made in Holded or for a document found for a moved draft, is written without the client's data and without the earlier number of the estimate; one that holds them is left out and stays absent, with no anonymised reference in its place (OD-51, OD-53). The names of lines that come by the move are checked against the client's name and address (OR-99, OD-53), a link or number that the move brings and that holds the earlier number or the client's data is replaced by an anonymised reference (OD-43), and the earlier number of a small estimate that became an invoice does not come into PresuPro (OD-53). The names of hand-written lines and the reason of a cancellation are text typed by a person and are written without names and addresses; personal data typed there, or in a number or link the owner enters, by mistake is not caught, which is an engineering reading of OR-96.

### Identity

entity

### Identity evidence

- Substitution: No. Two invoices with equal lines and sums are two requests for payment. Each has its own attempts, its own Holded document and its own cancellation, and both count against the same estimate lines. Putting one in place of the other would change what is invoiced and which document stands behind it.
- Continuity: Yes. It is the same invoice while its draft is edited, after a refused sending and the next attempt (OR-117, OD-50), while the outcome is unknown, when its links are changed (OD-49), when the owner records in a moved draft the document found for it in Holded (OD-53), when a presupuesto becomes a factura (OD-51) and after it is cancelled. A new version of the estimate does not change it. Redoing a created invoice is different: it makes a new invoice (OD-51).
- Identified by: PresuPro mints the identity from nothing in the content: when the draft is prepared, when the owner records an invoice made in Holded, when the reconciliation records a found document that has no invoice in the copy, and at the move. This is an engineering reading. Each found document whose invoice is not in the copy gets an invoice of its own, even when «Documents» refer several of them to one invoice; the owner cancels the one that is not needed (OD-52). The number or link of the Holded document is a fact, not the identity: a draft has none, and a moved invoice may lack it. Still, a document with the same number or link as that of an invoice in effect is not recorded a second time; when there is neither, PresuPro warns of an invoice of the same estimate with the same kind and sum, and the owner decides whether it is another one (OD-51). Editing, every attempt, a change of links, a change of kind and cancellation keep the identity. An invoice made to replace another gets its own identity. PresuPro gives each invoice line a number inside its invoice when the line appears; the line keeps it when it is edited, and a number that has become free is not given again in the same invoice (OD-49). An invoice made to replace another has line numbers of its own, and its copied links name those numbers (OD-49). Putting lines together or dividing one gives new lines with new numbers (OD-49). Taken lines put together give a line put together from their estimate lines, linked to each of them for its whole price; dividing a line, or putting lines together with a line of the invoice's own, gives lines of its own without source lines and without links, and the links are made anew (OD-49). Links know the invoice line by its number, which is an engineering reading.

Author checks (not product rules):
- S1-05 Separation: No. The lines and their links live inside the invoice: a line means nothing without its invoice, and a link means nothing without its invoice line. The content and the links do change at different times, since a link may still be changed once the document is created and the content may not (OD-49, OD-50). They were weighed as separate models and kept here, because a link does not change the content and the sources give it no life of its own; an engineering reading. Each attempt to send is separate and lives in M11. M17 is the authority for what the invoice is now: its lines, links, current kind, tax mode, redoing and cancellation. M11 is the authority for what happened at a sending: the exact data sent, the answer and outcome, and the link, amount and checksum of the document that attempt created. The data kept at an attempt is a copy of the invoice's content as it was sent, not a second place for its current content. The link, the amount and the checksum of an invoice with a confirmed attempt belong to that attempt and are read from M11, also when the invoice has refused attempts beside it; the invoice holds document facts itself (F09) only when it has no attempts (OD-56). So the decision that a created document gives the invoice its link, amount and checksum (OD-50) is kept, with one place for each case.
- S1-06 Structure: No. Kind, origin and the way a line came about are closed vocabularies. Lines and links are lists of named facts. There is no shared status field: whether the invoice is a draft, refused, of unknown outcome or created is read from its attempts in M11, its origin and, for a draft that came by the move from a small estimate, whether the owner recorded a Holded document in it (F09, OD-53); cancellation is a fact of its own. This is an engineering reading. An absent kind on a created invoice, whether moved, found after a restore or a draft in the restored copy that the reconciliation confirmed, is a real gap that the owner fills (OD-52, OD-53), not a hidden status; on a draft it means only that the kind is not chosen yet.
- S1-11 Projection: No. Which lines are asked for, in what words and for what sum, and what they close in the estimate, are held nowhere else. Several things are worked out from invoices and are not facts of this model: the sums in all, invoiced and left; the sum shown as having no link, which is the part of an invoice line without a link together with the sum of a link whose estimate line stands neither in the working estimate nor in any version, and which is not shown for a cancelled invoice (OD-49); what stands in a presupuesto or in a factura of unknown outcome, shown beside (OD-49); the difference between an invoiced line and a later accepted version (OR-105, OD-23); the warnings about a line invoiced above its price and about a line without the client's consent (OD-49); the mark that the version of a factura's taken lines is not agreed now, which is shown and not kept (OD-15); and that an earlier invoice waits for cancellation, which the estimate shows (OD-51): that this is worked out and not kept is an engineering reading, since it follows from the created invoice that names the earlier one (F10) and from the attempt of the earlier one whose outcome is unknown (M11). The base, the IVA and the total of the invoice are calculated from its lines and tax mode, which is an engineering reading; the sums that went out are in the data sent, in M11.

### Source of truth

The product's own record. PresuPro is the authority for the invoice, its lines, its links and its cancellation. Holded is where the document itself lives: the owner approves it there, and PresuPro deletes and corrects nothing in it (OD-50, OD-51). For an invoice made directly in Holded, for a document the owner found in Holded and recorded in a moved draft, for a presupuesto that became a factura and for an outcome that «Documents» does not know, the record rests on the owner's word (OD-50, OD-51, OD-53). PresuPro does not learn by itself of an invoice made outside it (OD-26). Cancelling here is the owner's statement, whose grounds PresuPro does not check (OD-51). Cabinet is the authority for payments (OR-103).

### Lifecycle candidate

States implied by the decisions: draft; sent with the outcome not yet known; refused; created; cancelled. These English names are the author's. A draft is sent and becomes created, refused or of unknown outcome; a draft made by the move from a small estimate also becomes created, without a sending, when the owner records in it the kind and the amount of the document found for it in Holded, with its link or number when that can be recorded (F09), and it is then not sent any more (OD-51, OD-53). An invoice that has a confirmed attempt counts as created, whatever its other attempts say and whether the confirmed one is known from the answer of «Documents» or from the reconciliation after a restore, and it is not sent again (OD-56). An invoice with no confirmed attempt whose last sending was refused can be edited and sent again as a new attempt (OD-50, OD-56). An unknown outcome is settled by «Documents» or, when «Documents» does not know it, by the owner: «exists» makes the invoice created, also when the number and the link of the document cannot be recorded (OD-51), and after «does not exist» an invoice with no confirmed attempt can be edited and sent again as a new attempt, as after a refusal (OD-50, OD-56). If «Documents» reports a finished document after a refusal or after «does not exist», that attempt becomes confirmed and the invoice counts as created and is not sent again (OD-56). While the outcome of an attempt is unknown, the content of the invoice is not edited and the invoice is not sent again or cancelled, even when another of its attempts is confirmed; its links the owner may change (OD-49, OD-50, OD-51). The content of a created invoice is not edited, while its links the owner may change (OD-49, OD-50); for an invoice found after a restore the owner supplies what «Documents» did not name (F03, F06, F14; OD-52). A created invoice none of whose attempts has an unknown outcome can be cancelled by the owner with a reason, and is cancelled by itself when the invoice made from it is created in Holded (OD-51), whether that is known from the answer of «Documents», the owner's word or the reconciliation after a restore (OD-52). When the invoice made from it is created while an attempt of the earlier one still has an unknown outcome, the earlier one is cancelled by itself when that outcome becomes known or is named by the owner; until then the estimate shows that it waits for cancellation (OD-51). An invoice made to redo another starts as a draft without a kind; when the earlier invoice is cancelled before that, it stays an ordinary draft (OD-51). When a restored copy does not show from which invoice the new one was made, the earlier invoice is not cancelled by itself: whether it is cancelled is the owner's decision (OD-52). A cancelled invoice stays in the history, nothing in it is changed, its links included, no invoice is made from it, and neither an action in PresuPro nor the reconciliation after a restore brings it back into effect (OD-49, OD-51, OD-13). A restored copy holds only what was recorded before it was made: when a cancellation mark, a mark that a presupuesto became a factura or the record of an invoice made in Holded is not in it, the owner puts it again (OD-08, OD-52). Until the reconciliation after a restore ends, no invoice is sent and the owner cancels none; an invoice being redone that has no attempt of unknown outcome stops being in effect as soon as the reconciliation confirms the one made from it (OD-52), and one that has such an attempt is cancelled by itself when that outcome is known or named by the owner (OD-51). That the first limit concerns the owner's cancelling and not this one is an engineering reading, since OD-52 names the reconciliation among the confirmations that end the earlier invoice. An invoice made in Holded, moved from a Holded document or found by the reconciliation with a finished document starts as created, which is an engineering reading; one found while «Documents» still calls its document being created starts with the outcome not yet known (OD-21) and has no line, and so nothing to link, until it is created (F07, OD-50). When that attempt is confirmed, the invoice is created with the same content as one found with a finished document: one line of its own without a link (F07, OD-52). When that attempt ends in a refusal or in the owner's word that no document exists, the invoice becomes an ordinary draft, whether the data sent is known or not: its content is written in anew, its tax mode follows the rule of any draft, its kind is chosen at sending, and the owner and the agent edit its content and links (OD-49, OD-50, OD-52). When a new sending of such a draft is confirmed, it is an ordinary created invoice: its content is what was sent, and the rules of a found invoice do not apply to it (OD-52). One moved from a small estimate without a recorded Holded document starts as a draft without a kind and stays a draft until the owner sends it or records its document (OD-53). Kind: a presupuesto may become a factura by the owner's mark (OD-51). Apart from that mark, the owner names a kind without a sending only on a created invoice that has none, whether moved with its document, found after a restore or a draft in the restored copy that the reconciliation confirmed, or together with the document he records (OD-51, OD-52, OD-53); the kind of a draft without a document is chosen at sending, and the choice does not mean that a document already exists (OD-53). Only a created factura that is not cancelled counts as invoiced, by its linked sums, also while it is still a draft factura in Holded; a created invoice without a kind does not count until its kind is named (F03; OD-49, OD-52, OD-53, OD-56), and an invoice whose document was found after a restore does not count while its sum without IVA, its tax mode or its kind is missing: its document is shown beside (OD-52). A found invoice comes without links, so by itself it does not raise what is invoiced on the lines of the estimate (OD-52). A draft invoice in PresuPro and a draft factura in Holded are different things. Left open by the sources, for State 2: whether a draft or a refused invoice that is no longer wanted can be deleted or cancelled on its own, apart from the deletion of its estimate (OD-50), and what to show when the content in a restored copy differs from what was sent (OD-52).

### Persistence candidate

Durable storage. Cancelled invoices stay in the history (OD-51).

### Open questions

None.
