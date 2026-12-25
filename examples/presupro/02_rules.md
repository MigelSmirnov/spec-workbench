# State 2 — PresuPro rules and decisions

Sources are cited as in States 0 and 1: `R0-nn` (frame), `OR-nn` (owner rules), `Mnn` (models), `brief §n`. A rule marked **(inference)** is the author's reading, not the owner's words. An unmarked rule restates a cited source.

`INV-01` to `INV-04` keep their numbers from the brief; new invariants start at `INV-05`. New questions start at `OQ-11`. Frame question OQ-01 continues here as OQ-11. OQ-02 is closed by A3, except for the discount, which is OQ-12.

"Responsibility" names the one future responsibility that must hold an invariant. State 3 decides which module carries it.

## Accepted decision A1 — Time: one source, one representation, one reading

### Normative rules

1. Every instant PresuPro produces itself comes from one time source: the system clock of the workstation, handed to the operation that needs it. No operation obtains the current time another way. (inference: PresuPro runs on the workstation and must work without the platform, R0-33)
2. An instant is kept in UTC with its offset stated, to the microsecond. An instant without an offset is refused. It is shown in the workstation's time zone. (inference)
3. One operation takes at most one reading of the clock and uses it for everything it writes or compares. A repeated command takes no new instant: it returns the result with the instant first written. (inference from R0-21)
4. These instants come from the PresuPro clock:
   - the fixing of a version (M07 F03);
   - the publication of an offer, read when the confirmation of «Documents» is recorded (M08 F03);
   - the withdrawal of a manual mark (M10 F06);
   - the adding of a price list item and each change of its price, unit or tax basis (M15 F08);
   - the time of a backup copy.
5. These times are taken from others and never replaced by the PresuPro clock:
   - the date of a client's answer, as the decisions service recorded it (M09 F04);
   - the date of the client's decision in a manual mark, typed by the owner as a calendar date without a time (M10 F05);
   - the designation of a catalogue edition, which is text even when it looks like a date (M13 F02);
   - every date brought by the move, as the running service recorded it.
6. A date the running service did not record stays absent. A moved offer without a moment of publication is shown as waiting, with no duration. (inference: M07 and M11 leave unrecorded facts absent)
7. The change date of a price list item is kept as an instant and may be shown as a date. Two changes on one day therefore remain two different designations in applied prices. (inference from OR-51)
8. The time an offer has waited is the current reading minus the moment of publication. If the clock stands earlier than that moment, the wait is shown as zero.
9. Precedence between commands, revisions, versions, editor assignments and offers never rests on comparing clock readings. It rests on their numbers and on the order in which they were recorded. (inference: a workstation clock can be set back)

### Formal invariants

- INV-05: all instants written by one operation from the PresuPro clock are equal, carry an offset and come from the one time source. Responsibility: supplying time.
- INV-06: setting the clock back changes neither the order of versions, revisions, assignments and offers nor the outcome of any refusal. Responsibility: ordering of changes.

### Required tests

- INV-05: with a controlled clock that advances at every reading, an operation that writes several instants writes one equal value with an offset. Repeating the command returns that same value.
- INV-06: after the clock is set back a day, the next version takes the next number, a stale command is still refused, and a newly published offer still replaces the earlier one.

### Consequence

Any operation that writes a fresh instant must receive the time source in its contract. Time supplied by another party remains that party's statement.

## Accepted decision A2 — Which decided values reach code, and how

### Normative rules

1. A decided value that code reads has one home and one of the three paths of SPEC_STANDARD 15.3.1, as below.

| value | path |
|---|---|
| tax mode: 21 %, 10 %, no IVA (OR-18) | enumeration in `models` |
| four marks behind the tax mode (M01 F05) | enumeration in `models` |
| editor and author: owner, agent (R0-22) | enumeration in `models` |
| line kind: material, work (OR-55) | enumeration in `models` |
| IVA inclusion: included, without IVA, unknown (M14 F06) | enumeration in `models` |
| price source mark "entered by hand" (OR-47) | enumeration in `models` |
| proposal origin and outcome (M06) | enumeration in `models` |
| offer status (M08) | enumeration in `models` |
| client decision outcome; manual mark channel (M09, M10) | enumeration in `models` |
| document kind and outcome (M11) | enumeration in `models` |
| catalogue kind; connected or disconnected (M12) | enumeration in `models` |
| refusal kinds a caller must tell apart (A5) | enumeration in `models` |
| rate of each tax mode: 21 %, 10 %, 0 % | constant of the data supplier |
| limit of the share of materials: 40 % | constant of the data supplier |
| calculation currency: euro; money step: 0.01 | constant of the data supplier |
| edition of rules and version of the algorithm (OR-44) | constant of the data supplier |
| four starting reason categories (OR-49) | constant of the data supplier |
| backup interval of one hour; hourly copies kept 24 hours; daily copies kept 30 days; trial restore monthly (brief §5) | constant of the data supplier |
| data directory; local interface address; addresses of platform services | run setting in `config` |
| largest accepted catalogue file, 512 MiB by default (inference, A12) | run setting in `config` |

2. Tokens are secrets. They are read from the system keyring or the protected configuration (R0-06) and are never values of the specification.
3. The order of calculation (A3) is behaviour of the program. It is neither a setting nor editable data (OR-44).
4. The owner changes the tax rate of an estimate by choosing its mode (OR-18). A change of a rate or limit in law arrives with a new version of the program and a new edition of rules. (inference from OR-44)
5. These stay design facts outside the spec: the layout of machines, disk encryption, the grounds in `ES_RULE_SOURCES.md`, and the reasons for each decision.
6. The measure of the cost of materials has no settled path until OQ-14 is answered.

### Formal invariants

- INV-07: a value outside a closed vocabulary is refused at entry and never stored or replaced by a default. Responsibility: typed domain vocabulary.

### Required tests

- INV-07: for each closed vocabulary, an unknown value is refused and the store is unchanged. An unknown IVA inclusion stays "unknown" after saving and reopening.

### Consequence

A changed threshold or vocabulary is a visible change of the program. Only facts of the environment vary between installations.

## Accepted decision A3 — Calculation of an estimate

### Normative rules

1. Money, prices, quantities, rates and percentages are exact finite decimals from entry to storage and back. A binary fraction, an infinity or a non-number is refused (brief §5).
2. The client price is the ready price of one unit without IVA. Waste and markup are inside it and are never added by the core (OR-46, brief §5).
3. The order of calculation is:
   1. line amount = quantity × client price, less the discount of the line (OQ-12), rounded once to the cent;
   2. fee = percentage × the sum of the rounded totals of its base lines, rounded once;
   3. base = the sum of rounded line totals plus the fee;
   4. IVA = base × the rate of the tax mode, rounded once;
   5. total = base + IVA.
4. The rounded line total after the discount is the one canonical total of a line. Every sum, comparison and snapshot uses it. (inference closing OQ-02 from brief §5 and OR-46)
5. Rounding is half up and occurs only at the points named in rule 3. Unit prices and quantities are never rounded.
6. A price for a base quantity, or a price including IVA, is brought to one unit without IVA with no intermediate rounding. The line total equals the rounding of the exact value of quantity × price ÷ base quantity ÷ (1 + rate).
7. A price whose IVA inclusion is unknown, or which includes IVA at an unknown rate, gives no value without IVA. The core shows what is missing and does not guess. IVA is never charged again on a price that includes it (brief §5).
8. A price in a currency other than the euro is kept and shown but not used in calculation, since no source gives a conversion rule. (inference)
9. Quantities, prices, parts of cost and the fee percentage are zero or more, and a discount does not exceed its line. Anything else is refused. (inference: no source describes a negative line)
10. A line bought by the client enters neither the base, nor the fee, nor the share of materials (brief §5).
11. An estimate has at most one fee line (OR-53). Its base is a list of lines of the same estimate. A line removed from the estimate leaves that list. A new line enters it only by an explicit edit. An empty list gives a fee of zero. (last three: inference)
12. A line without a quantity or a client price makes the working total incomplete. The total is shown as incomplete and the lines are named. (inference)
13. After every change of volume, composition or price the estimate is recalculated and the lines that changed the total are shown (R0-15).
14. The internal cost of a line is the sum of material, work and delivery (OR-54). It does not enter the client total.

### Formal invariants

- INV-02: with the same inputs, version of the algorithm and edition of rules, the core gives the same breakdown, rounding and total. Responsibility: calculation core.
- INV-08: for every calculated estimate, base = sum of included rounded line totals + fee, and total = base + IVA, to the cent. Responsibility: calculation core.
- INV-09: an estimate never holds two fee lines, and its fee line never names a line outside the estimate. Responsibility: working estimate composition.

### Required tests

- INV-02: generated valid inputs around rounding boundaries give identical results when calculated twice, and again after saving, restarting and reopening.
- INV-08: these control examples hold to the cent:
  - O1: lines of 1,000.00 and a fee of 5 % give fee 50.00, base 1,050.00, IVA at 21 % 220.50, total 1,270.50.
  - T2: two lines of 0.03 at 21 % give IVA 0.01.
  - T1: 30 pieces priced at 7.35 per 100 have the exact amount 2.205 and the line total 2.21, never 2.10.
  - A price of 12.10 including 21 % IVA, for two units, gives base 20.00 and total 24.20.
- INV-09: a second fee line is refused, including when two are added at once. Removing a base line removes it from the fee base and recalculates the fee.

### Consequence

Every total shown, fixed or handed to «Documents» comes from one calculation, and a difference of one cent can be traced to a named step.

## Accepted decision A4 — Tax mode and share of materials

### Normative rules

1. A new estimate has the mode 21 % (OR-18). Only the owner chooses the mode and its marks; an agent's command to do so is refused (R0-23, brief §5 I2).
2. The mode 10 % requires both marks "private person, dwelling for own use" and "house older than two years". The mode without IVA requires both "the client acts as an entrepreneur or professional" and "the works are urbanisation, construction or rehabilitation under a direct contract". A mode without its marks is refused. PresuPro does not verify the facts behind the marks (brief §5).
3. Without IVA the tax is zero, the total equals the base, and the version carries the mark "inversión del sujeto pasivo". A rate of 0 % is a rate, not an absent one (brief §5 T6).
4. Share of materials = included totals of lines of the kind material ÷ base. The base includes the fee, and the fee is not material. A line counts wholly as its kind (OR-55). The default measure is the price for the client (brief §5; OQ-14).
5. The limit is passed when the exact share is greater than 40 %. Exactly 40 % does not pass it. The displayed rounding does not affect the comparison. With a zero base the share is absent and gives no warning. (the last two: inference)
6. The share is not shown in the mode without IVA (brief §5).
7. When an estimate in the mode 10 % passes the limit, PresuPro shows the rate of 21 % on the whole work and the difference for the client before a version is fixed. A version of that state is fixed only after the caller has received this warning for the same revision and confirmed. (confirmation: inference from OR-18)
8. The warning never changes the mode. The agent's confirmation, when it fixes a version for comparison, is not a choice of mode.
9. A fixed version keeps its mode, marks, rate and sums when the mode of the estimate changes (OR-18).

### Formal invariants

- INV-10: the tax mode and its marks change only by the owner's command, and a mode is never in force without its marks. Responsibility: tax conditions of the estimate.
- INV-11: no version whose share of materials passes the limit in the mode 10 % is fixed without the warning having been given for that revision. Responsibility: fixing a version.

### Required tests

- INV-10: an agent's command to change the mode or a mark is refused, also when the agent is the editor. The owner's command without a required mark is refused. Base 10,000 without IVA gives total 10,000; after the owner's change to 21 % it gives 12,100, and the earlier version is unchanged.
- INV-11: with base 10,000, materials of 3,000 give no warning. Materials of 4,200 give share 42 %, IVA of 2,100 instead of 1,000, and a difference of 1,100 before fixing. A change after the warning requires a new warning. A share of exactly 40 % gives none.

### Consequence

PresuPro warns and shows the money at stake. The owner bears the choice of rate.

## Accepted decision A5 — Callers, rights and order of refusals

### Normative rules

1. Every request carries a token, and PresuPro checks it itself (R0-05). Knowing an identity gives no access (R0-07). A request without a valid token is refused and learns nothing about any record.
2. PresuPro tells two callers apart: the owner's window, and Kernel acting for the agent. The agent has no other way in (R0-34). What the interface displays never grants a right.
3. The agent may: read and calculate within the scope of OQ-20; create a draft; propose a change; edit the working estimate and its explanations while it is the editor; load catalogues; add and change price list items; fix a version for comparison; and start the carrying over of client decisions (R0-23, R0-37, OR-36).
4. Only the owner may:
   - link, archive and restore an estimate, and delete a draft;
   - hand over and take back editing;
   - choose the tax mode and its marks;
   - apply or decline a proposal;
   - set a borne-by-owner mark;
   - put and withdraw a manual mark;
   - archive and restore a version;
   - archive and bring back a price list item;
   - add and rename a reason category;
   - clear free text;
   - hand a version to «Documents»;
   - hand out the public price list;
   - restore from a backup and start the move.
5. Handing a version to «Documents» is accepted from the window. It is accepted through Kernel only with the owner's approval of that exact action and input (M11, brief §1). One approval serves one action. PresuPro must be able to verify it; a bare statement by the agent is not approval. No standing approval is accepted (R0-23). Every other owner-only action is refused when it comes through Kernel. (last sentence: inference from I2 and M10)
6. Refusals follow this order, because it changes what the caller learns or whether a repetition succeeds (inference):
   1. invalid token;
   2. no right to the action or the estimate;
   3. a command already carried out, answered with its first result;
   4. the record is gone or archived;
   5. the caller is not the current editor or names an earlier assignment;
   6. stale revision;
   7. invalid content.
7. Without the platform the window works as the owner and the agent does not reach PresuPro. An action that needs another service is refused with that service named (R0-33). How the window is recognised is OQ-21.
8. Tokens are random secrets issued by the installation, not words chosen by a person. The owner can replace a token, and the replaced one is refused from that moment. (inference)
9. A token never appears in source control, logs, errors, results, snapshots or backup copies. Technical records hold the operation identity, revision, stage and result, with no tokens and no free text. (inference from R0-06 and brief §8)
10. Text received from any caller or file is data. It never becomes part of a query, command, path, formula or markup, and it is displayed as text. (inference)
11. The local interface accepts no authority from a browser's stored session or from the origin of a request. A web page opened on the workstation cannot act without the token. (inference from R0-05)

### Formal invariants

- INV-12: no action reserved to the owner takes effect on a command of the agent. A hand-over through Kernel takes effect only with a verified approval of that exact input, used once. Responsibility: caller authorisation.
- INV-13: a request without a valid token changes nothing and discloses nothing about stored records. Responsibility: caller authentication.
- INV-14: text supplied by a caller or a file never changes the structure of a query, command, path or displayed page. Responsibility: input boundary.

### Required tests

- INV-12: each owner-only action sent with the agent's token is refused and the store is unchanged. A hand-over through Kernel is refused without approval, with approval of other input, and with an approval already used.
- INV-13: missing, altered and replaced tokens give the same refusal for existing and non-existing identities, and nothing is written.
- INV-14: names, comments, codes and search words containing query, path, formula and markup syntax are stored and shown literally, and other records are unaffected.

### Consequence

The agent prepares everything up to an action of legal weight; the owner performs it.

### Security review

Security review: PERFORMED

- authentication_credential_abuse: UNRESOLVED; references: A5, OQ-21; rationale: token checking is decided, recognition of the window without the platform is not; affected: owner's window, Kernel boundary
- secrets: APPLICABLE; references: A2, A5; rationale: PresuPro holds its own tokens, which must not propagate and can be replaced; affected: keyring, protected configuration, technical records
- authorization: UNRESOLVED; references: A5, A6, OQ-20; rationale: rights to act are decided, the agent's reading scope is not; affected: M01 to M16
- injection_interpreted_input: APPLICABLE; references: A5, A12; rationale: names, comments, search words and loaded files are text from outside; affected: M02, M05, M13, M14, M15, M16
- external_callbacks_webhooks: APPLICABLE; references: A9, A10, A7; rationale: client answers, document outcomes and reconciliation results enter from other services; affected: M06, M09, M11
- browser_boundary: APPLICABLE; references: A5; rationale: a local interface can be addressed by a page open on the workstation; affected: local interface, owner's window
- files_artifacts: UNRESOLVED; references: A12, A14, OQ-26, OQ-27; rationale: loading is decided, the place of copies and the contents of the public price list are not; affected: M12 to M15, backup copies
- concurrency: APPLICABLE; references: A6, A7, A8, A10, A11; rationale: the owner and the agent send commands at the same time; affected: M01, M02, M06, M07, M08, M11
- dependencies: NOT_APPLICABLE; references: A5; rationale: PresuPro has no connection to or from the internet and no source sets an operational requirement for dependency updates; affected: none

## Accepted decision A6 — One editor, revisions and repeated commands

### Normative rules

1. Every estimate has exactly one current editor from its creation: the owner or the agent. The creator of a draft is its first editor, with assignment number 1 (brief §8; the starting number is an inference). The owner is the first editor of a moved estimate (M01).
2. Only the owner hands editing over and takes it back. Each confirmed handover gives the next assignment number, even when an editor returns. A handover to the present editor changes nothing. (last sentence: inference)
3. After a handover is confirmed, no command of an earlier assignment changes the estimate, even if the editor and revision look the same (brief §8 P8). Input not yet saved is saved before the handover or kept as a proposal, never dropped silently.
4. A change of the working estimate names the estimate, the revision read and the assignment number. It is refused unless both are current, even when it touches other lines than the change before it (brief §8 P3). The whole change is written or none of it.
5. The revision advances by one for each saved change of lines, fee line, tax mode or marks, borne-by-owner marks or explanations, and for the application of a proposal or the clearing of free text. One command advances it once. (inference from M01 F06 and brief §8 R1)
6. The revision does not advance for a handover, linking, archiving, a fixed version, a client decision, a document or a new proposal. (handover and client decision: brief §8; the rest: inference)
7. Rights of the owner and of the editor add up. To choose the tax mode, set a borne-by-owner mark or apply a proposal, the owner must also be the current editor. Otherwise the action is refused with the offer to take editing back. (R0-22; brief §8 "in the mode «Я» the owner may apply the agent's proposal")
8. Linking, archiving, declining a proposal and clearing free text do not need the owner to be the editor. (inference: they do not edit the plan, and clearing protects data, OR-31)
9. Reading, opening an object, a client's answer and an outside action do not change the editor (R0-22). Estimates are independent of each other in editor, assignment and revision.
10. Every changing command has an identity. The same identity with the same content returns the first result and changes nothing. The same identity with other content is refused as a conflict. This holds after a restart and does not expire. (brief §8 R2; no expiry: inference)
11. "Saved" is shown only after the whole change is durable. A failed save is shown, and the input stays available for another attempt in the current session (R0-21, brief §8 R1).

### Formal invariants

- INV-03: a confirmed action keeps its result through failure and repetition, and one command has one result. Responsibility: durable recording of commands.
- INV-15: a working estimate changes only by a command naming the current assignment and the current revision, except for the clearing of free text by the owner. Responsibility: concurrency control of the working estimate.
- INV-16: after any interruption the store opens at a complete earlier or a complete later revision, never between them. Responsibility: durable storage.

### Required tests

- INV-03: a command repeated by a double click, by the agent, and after a restart between writing and answering gives one result. The same identity with other content is refused.
- INV-15: two simultaneous commands on one revision give one change and one refusal. For a handover coinciding with an edit, both orders are shown. After agent → owner → agent, a delayed command of the first assignment is refused, also after a restart.
- INV-16: a save interrupted at each step, and a save on a full disk, leave quantity, price, total, explanation and revision consistent with one revision. "Saved" was never shown for a lost one.

### Consequence

A comment also makes earlier unsaved work and waiting proposals stale. The cost is a recalculation; in return no change is silently overwritten.

## Accepted decision A7 — Proposals

### Normative rules

1. A proposal shows the earlier, current and proposed values and changes nothing until the owner decides (R0-22, brief §8 P2).
2. The owner applies a proposal while being the current editor (A6 rule 7). Applying it changes the estimate and marks the proposal applied together.
3. A proposal is applied whole. (inference: M06 has only the outcomes waiting and applied) To take a part, the owner edits the lines or asks for another proposal.
4. A proposal made on a revision that is no longer current cannot be applied. It is shown as needing recalculation (brief §8 P4).
5. The result of a reconciliation of purchases made on a plan that has since changed is refused on arrival (frame, primary actions). It carries proposed changes only; purchases in it are not stored (R0-26).
6. A declined proposal is deleted and its content is not kept (OR-48). Repeating the command to decline still reports that it was carried out.
7. A proposal cannot carry a tax mode, its marks or a borne-by-owner mark. (inference from R0-23)
8. A replacement suggested by a new catalogue edition is calculated on request and is not stored as a proposal (M06).

### Formal invariants

- INV-17: a proposal alters the working estimate only through the owner's application, whole, on the revision it was calculated on, and at most once. Responsibility: proposal decisions.

### Required tests

- INV-17: creating a proposal leaves the estimate and its revision unchanged. Application is refused for the agent, for an owner who is not the editor, and on a changed revision. Two simultaneous applications change the estimate once. A declined proposal can no longer be read.

### Consequence

Applying one proposal makes the other waiting proposals of that estimate stale.

## Accepted decision A8 — Versions, comparison, and what was agreed

### Normative rules

1. Versioning begins when a draft is linked to a project (brief §3). Fixing a version of an unlinked draft is refused.
2. A version is fixed by an explicit command naming the revision seen. If that revision is no longer current, the command is refused. Neither the owner nor the agent has to be the current editor to fix. (inference: fixing does not change the working estimate)
3. An estimate with an incomplete total cannot be fixed; the lines are named. (inference)
4. The number is issued at fixing and is one greater than the highest number of that estimate, starting at 1. Edits, refusals and repeated commands spend no number. Archiving frees none. A moved version keeps its number, and new ones continue after the highest (R0-08, M07).
5. The agent's version takes an ordinary number and records that the agent fixed it (M07). Whether it can be published is OQ-15.
6. A fixed version keeps its lines, applied prices, tax mode, calculated values and edition of rules. Nothing recalculates it. An error is repaired by a new version. The only changes admitted are the clearing of free text and the archived mark (R0-08, R0-17, OR-31).
7. A comparison matches lines by identity. It shows added, removed and changed lines, replaced material as "was, became", and the differences of fee, tax and total (OR-09, OR-42).
8. Where the free text of an explanation was cleared, a comparison shows the difference and the category without text. (inference from M05)
9. "Agreed" is the last accepted version (OQ-18). While none is accepted it is shown as absent, not as zero. "Plan" is the current total of the working estimate.
10. A version counts as accepted through its decision records in force, not through the status of its offer. An accepted version whose offer was later replaced stays agreed until a new consent (R0-08, R0-10).

### Formal invariants

- INV-01: a client's consent belongs to one fixed version as a whole, and no later calculation or edit changes that version. Responsibility: version record.
- INV-18: version numbers of one estimate are unique and never reused. Responsibility: fixing a version.

### Required tests

- INV-01: version 3 of 1,000 is accepted, and then the working estimate changes to 1,035. "Agreed" remains 1,000 from version 3, also after version 4 is published and while it waits or is refused. Catalogue and program updates leave the content of version 3 identical.
- INV-18: two simultaneous fixings by different commands give two consecutive numbers. A repeated command gives one version. After archiving the highest version, the next number is still greater.

### Consequence

The owner can always show the exact calculation a client accepted.

## Accepted decision A9 — Client decisions

### Normative rules

1. A client's answer is recorded only with the identity of the first record in the decisions service and the exact version (R0-11).
2. The outcome, version and date of an answer are those of the first record. The agent only starts the carrying over. An answer that cannot be confirmed as the content of that record is refused. (inference: the agent cannot create or change a decision)
3. The same record delivered again creates nothing. The same identity with other content is refused, the kept copy stays, and the owner is told.
4. An answer to a version whose publication is still sent or needs reconciliation is kept for that version. When the offer is recorded, it takes the status given by the decisions already kept. (inference from R0-10 and R0-11)
5. An answer to an unknown version, or to one with no publication ordered or with its publication refused, is refused and shown. Its first record remains in the decisions service and can be carried over later. (inference)
6. An answer or mark concerning a replaced offer does not change that offer's status. An answer given before the replacement and carried over after it is still kept and counts for its version (M08, R0-11).
7. A manual mark records acceptance or refusal of a whole version, with channel and date (OR-30). Only the owner puts it, in the window. Which versions may take one is OQ-17.
8. Only the owner withdraws a mark, once. A withdrawn mark no longer counts and stays visible with the time of withdrawal (OR-50). The offer then takes the status given by the remaining records: waiting if there are none, and replaced if it was replaced. (inference)
9. Client answers and manual marks are kept as separate kinds, also when they disagree (R0-11). Which one prevails is OQ-16.
10. Silence, viewing, elapsed time and a small amount never create a decision (brief §3).

### Formal invariants

- INV-19: one record of the decisions service gives at most one answer copy, whose content is never changed. Responsibility: receiving client decisions.
- INV-20: no manual mark is created or withdrawn except by the owner, and a withdrawn mark never contributes to acceptance. Responsibility: manual decision records.

### Required tests

- INV-19: carrying the same answer twice, simultaneously and after a restart, leaves one record. Altered content under the same identity is refused. An answer arriving before the publication is confirmed is kept, and the offer appears already decided.
- INV-20: the agent's attempts to put or withdraw a mark are refused. After the only accepting mark is withdrawn, the version is not accepted, its offer waits again, a Holded hand-over is refused, and the history shows the mark.

### Consequence

Consent can always be traced to the client's own record or to the owner's dated statement.

## Accepted decision A10 — Offers, documents and outside actions

### Normative rules

1. The action identity is durably recorded before anything is sent to «Documents» (R0-21).
2. If the answer is lost, or PresuPro restarts while an action is sent, the action becomes "needs reconciliation". A new press then starts reconciliation, not a second sending (brief §8 R5).
3. A definite refusal is kept as a record with the outcome "refused" (M11). The owner may then give a new command, which has its own record.
4. For one version and kind there is at most one unresolved hand-over. For publication and for a Holded document there is also at most one confirmed record. A further order creates nothing and returns the existing record. A new client's PDF by a separate command is a separate record. (inference from M08, OQ-10 of the frame and R0-21)
5. An offer appears only when its publication is confirmed. One version is published as an offer at most once (M08).
6. When an offer is recorded, the earlier offer of the same estimate becomes replaced in the same change, whatever its status (R0-08). Offers of other estimates of the project are untouched (OR-41).
7. A new publication is refused while another publication of the same estimate is unresolved. (inference: otherwise it is unknown which offer is newer)
8. A snapshot for a Holded document is given only for an accepted version (R0-10). Otherwise the command is refused, showing the unconfirmed difference and three ways out: obtain the client's confirmation, use the accepted version, or put a manual mark (brief §7).
9. What crosses to «Documents» is the immutable snapshot and the project number. PresuPro keeps the link, amount and checksum, and no file (R0-03).
10. An amount returned by «Documents» that differs from the total of the version is shown to the owner as a discrepancy. The version is not changed. (inference)
11. A change of editor neither cancels nor repeats an outside action (brief §8 P9).
12. Waiting for another service is bounded and does not block work on estimates. The duration belongs to the contracts of later states.

### Formal invariants

- INV-21: a lost answer, a repetition or a restart never leads to a second sending of an unresolved hand-over. Responsibility: outside actions.
- INV-22: an estimate has at most one offer that is not replaced, and a version has at most one offer. Responsibility: offer status.
- INV-23: no snapshot for a Holded document leaves PresuPro for a version that is not accepted. Responsibility: outside actions.

### Required tests

- INV-21: with a test receiver that creates the document and loses the answer, repeated commands and a restart leave one document. The record shows "needs reconciliation" until the outcome is confirmed, and then the link.
- INV-22: publishing version 4 after version 3 leaves version 4 waiting and version 3 replaced, for each earlier status of version 3. Simultaneous orders give one publication. An interruption never shows two current offers.
- INV-23: a command for a waiting version sends nothing and shows the three ways out. After the owner's accepting mark, one command makes one document.

### Consequence

An uncertain outcome is shown as uncertain. PresuPro waits for the truth and does not send again.

## Accepted decision A11 — Life of an estimate

### Normative rules

1. The permitted transitions are below. Any other is refused.

| record | transitions |
|---|---|
| Estimate | created → draft; draft → linked; linked → archived; archived → linked; draft → deleted |
| Proposal | created → waiting; waiting → applied; waiting → deleted |
| Offer | confirmed publication → waiting, or accepted or refused where a decision is already kept; waiting → accepted, refused or replaced; accepted or refused → replaced; accepted or refused → the status given by the remaining records after a withdrawal |
| Manual mark | put → in force; in force → withdrawn |
| Version document | command → sent; sent → confirmed, refused or needs reconciliation; needs reconciliation → confirmed or refused |
| Version | fixed; the archived mark is set and removed apart from it |
| Catalogue | connected ↔ disconnected |
| Price list item | offered ↔ archived |

2. A draft is linked only to a project Registry confirms. An unknown project is refused. If Registry does not answer, linking is refused with Registry named, and the draft stays usable. A project may hold several estimates (R0-08).
3. A linked estimate is never deleted (OR-13).
4. Only the owner deletes a draft. Its lines, fee line, explanations and proposals go with it. Deletion is refused if any version exists. (inference; by A8 rule 1 only moved data could contain such a case)
5. An archived estimate is readable and comparable. Edits, handovers, fixing, new proposals and new hand-overs to «Documents» are refused until it is restored (brief §8 P5; extent: inference). Client answers, document outcomes and clearing of free text are still accepted.
6. Archiving and restoring change no line, version, decision, editor or number.
7. A removed line is not restored (OR-52). A replaced material does not make a new line (OR-42).
8. Archiving a version leaves its decisions in force and other numbers unchanged. Several versions may be archived. An archived version can be compared; its other uses are OQ-24.

### Formal invariants

- INV-24: an estimate that is linked, archived or has a version is never deleted. Responsibility: estimate lifecycle.
- INV-25: linking, editing, handover, fixing, archiving and restoring keep the identity of the estimate, which contains nothing personal. Responsibility: estimate lifecycle.

### Required tests

- INV-24: deletion is refused for each such estimate, also when linking and deletion are sent at once. Deleting a draft leaves none of its dependent records.
- INV-25: one estimate taken through every listed action, with a restart and a renaming of the object, has one unchanged identity. Two estimates of one project have different ones.

### Consequence

Nothing that was part of an object's history disappears by a single action.

## Accepted decision A12 — Catalogues, price list and applied prices

### Normative rules

1. When a price is chosen the line keeps the price and currency, unit and base quantity, tax basis, source and edition. For a price list item it also keeps the item and the instant of its change (INV-04, OR-51). A price typed by hand is marked so and has no catalogue or edition (OR-47).
2. Connecting, updating or disconnecting a catalogue and changing or archiving an item never change an applied price. Changing the working price is a separate action of the current editor (R0-20). What applying a price changes on the line beyond the applied price is OQ-13.
3. Search and pricing offer only the edition in use of each connected catalogue: the edition last loaded successfully (M12, M13).
4. A load is taken whole or not at all. An interrupted, malformed or refused load leaves the previous edition in use (frame, "Files").
5. A load with a designation the catalogue already has and the same content is a repeated delivery and changes nothing. With other content it is refused (M13; inference from brief §8 R2).
6. A new edition allows PresuPro to show a replacement and its difference. Entries are matched by source code. (matching: M14)
7. An owner's code names at most one item in the whole price list, archived items included (M15). Codes are compared exactly, without surrounding spaces. (comparison: inference)
8. Adding an item with a code already used, or changing a code to such a one, is refused, and both items stay as they were. (inference)
9. A price list file in which two rows carry the same code is refused whole and the code is named. (inference from rule 4)
10. A row with a known code updates that item. A row with no code or an unknown code adds an item (OR-45). A row naming an archived item updates it and leaves it archived. Items absent from the file stay unchanged. (last two: inference from OR-36)
11. A code may be cleared; a later row with that code then adds a new item. (inference: M15 allows an item without a code)
12. The instant of change moves only when the price, unit or tax basis changes (OR-51). A row equal to the item does not move it.
13. Items are never deleted (OR-36).
14. A loaded file is data only: formulas, macros and links in it are not executed or followed. A file larger than the configured limit is refused before it is read whole. The name of the file never decides where anything is written. Loaded data stays inside PresuPro's data directory. (inference)
15. PresuPro calls no shop and nothing else on the internet for a price (R0-27).

### Formal invariants

- INV-04: an estimate opens and recalculates to the same result from its applied values after the source catalogue is updated, disconnected or missing. Responsibility: applied price of a line.
- INV-26: at any moment a catalogue offers exactly one complete edition or, before its first successful load, none. Responsibility: catalogue loading.
- INV-27: one owner's code never names two items. Responsibility: owner's price list.

### Required tests

- INV-04: a price of 12.10 including IVA is applied and its catalogue disconnected; two units still total 24.20. A new edition at 13.20 shows 26.40 and a difference of 2.20, and the working sum stays 24.20 until a separate action.
- INV-26: loads that are cut off, malformed, oversized or carry a used designation with other content leave the earlier edition fully searchable. A repeated load adds nothing.
- INV-27: simultaneous additions with one code give one item and one refusal. A code of an archived item cannot be given to another. A file with a repeated code changes no item.

### Consequence

Prices may change around an estimate without changing the estimate. For the owner's price list, which has no editions (M13), INV-26 means that a file is taken whole or not at all.

## Accepted decision A13 — Explanations, borne-by-owner marks and personal data

### Normative rules

1. PresuPro stores no name, address or fiscal data of a client. The object's display name is read for showing and is never stored, logged, copied to a backup or given to Kernel (R0-02, R0-05).
2. At every input of free text the window says to write no names or addresses. The operation offered to the agent states the same condition. PresuPro stores the text as written and does not claim to detect personal data. (inference: the sources require the notice and no detection)
3. Explanations written by the agent follow the same rules as the owner's. The agent edits them as it edits lines, while it is the editor (R0-37).
4. An explanation covers one or several lines of its own estimate. An unknown reason stays open and is not filled in by PresuPro (brief §4). When a line is removed it leaves the explanation; an explanation left with no lines goes with it. (last sentence: inference from OR-52)
5. The borne-by-owner mark is set by the owner on a line, one line at a time or several in one command (M02, OR-12). It requires an explanation of that line with a category or a reason, either written with the mark or already existing. That explanation may cover other lines. (explanation: inference from OR-12 and M05)
6. A marked line keeps the client's earlier price and the internal actual price. The client total uses the earlier price (brief §4).
7. The sum borne on a line = quantity × actual price, rounded, less quantity × earlier price, rounded, both without IVA. The mark is refused unless the actual price is higher. The sum is shown for each estimate and, for the object, over its estimates that are not archived. (inference from brief §4 S1 and OR-41) Correction of the mark and differences of quantity are OQ-19.
8. Clearing removes every comment and reason text from the working estimate and all its fixed versions in one action, archived ones included, also where the text is the reason of a borne-by-owner mark. Categories, marks, lines, prices, versions and sums stay (OR-31). The version note is OQ-25.
9. Proposals hold no reasons (M06), so clearing does not alter their content.
10. Text cleared from the store may remain in backup copies until the last copy containing it expires. The owner is told so when clearing. (inference from brief §4)
11. Only the owner adds and renames reason categories. PresuPro offers no removal or merging (OR-49). A name already used is refused, ignoring letter case and surrounding spaces. (inference)

### Formal invariants

- INV-28: after clearing, no comment or reason text of that estimate can be read from its working state or any version, and every line, price and sum is identical to before. Responsibility: clearing free text.
- INV-29: every borne-by-owner mark set in PresuPro has an explanation, an earlier price and a higher actual price. Responsibility: borne-by-owner marks.
- INV-30: the object's display name never appears in stored data, technical records or results given to Kernel. Responsibility: exchange with Registry.

### Required tests

- INV-28: an estimate with explanations in the working state, an accepted version and an archived version is cleared. No text is returned anywhere, categories remain, and all calculated values are equal. An interruption clears all or nothing. An agent's edit based on the earlier revision is refused and does not bring text back.
- INV-29: a mark without an explanation or without a higher actual price is refused, and so is any agent's command. For a tile line of one unit with earlier price 600 and actual price 640, the client total stays 600 and the sum borne is 40.
- INV-30: with a recognisable display name returned by a test Registry, a search of the store, copies, technical records and all results to Kernel finds no occurrence.

### Consequence

Protection from personal data rests on the design and on the writer's care. PresuPro promises removal on request, not detection.

## Accepted decision A14 — Backup and restore

### Normative rules

1. A copy of the whole store is taken every hour in which something changed, and at closing (R0-19). It includes the owner's price list. Outside catalogues are loaded again after a loss (brief §5).
2. Hourly copies are kept for 24 hours and daily copies for 30 days (brief §5).
3. A copy represents one complete revision of the store. It counts as taken only after it has been read back successfully. (inference)
4. A copy that could not be taken or read back is shown to the owner until a later copy succeeds (R0-19; duration: inference).
5. A trial restore is made monthly on a separate copy and never touches the current store. Its result is shown (brief §5).
6. Only the owner starts a restore. An unreadable copy is refused and the current store stays. A restore replaces the whole store or nothing.
7. Before restoring, the owner sees the date of the copy, that later work will be absent, and that free text cleared after that date will return. (inference)
8. After a restore, no command prepared before it changes anything. (inference from INV-15: restored numbers could otherwise match an old command)
9. After a restore, outside actions newer than the copy are reconciled with «Documents» before anything is sent again (R0-19). A version is not handed over until it is shown that its number was not already used there for other content. (last sentence: inference from INV-01)
10. Copies hold no tokens (A5). Where copies live and how one leaves the workstation is OQ-26.

### Formal invariants

- INV-31: a restore yields the complete state of the chosen copy or leaves the current store unchanged. Responsibility: backup and restore.
- INV-32: after a restore no earlier command takes effect, and no document or version number known to «Documents» is issued again for other content. Responsibility: backup and restore.

### Required tests

- INV-31: a good copy restores estimates, versions, decisions and outside actions as of its date. A damaged copy, and a restore interrupted at each step, leave one whole store.
- INV-32: a version is fixed and published after a copy, and that copy is restored. A delayed old edit is refused, and a new version with the same number is not handed over before reconciliation finds the published one.

### Consequence

A restore is a deliberate return in time. It never quietly sends a client a second meaning of the same version.

## Accepted decision A15 — The one-time move

### Normative rules

1. Only the owner starts the move. An estimate moves whole or not at all, and a repeated run moves nothing twice (OR-35).
2. The working estimate, fixed versions, client decisions and links to issued documents move. Comments and the agent's short names do not (OR-35, OR-40). A state in progress, such as a waiting offer, moves as it stands (OR-40).
3. Sums of moved versions are kept as shown and marked as moved. They are never recalculated, even where the new core would differ (OR-35).
4. A moved estimate gets a new identity and keeps its earlier number, by which a repeated run recognises it. (recognition: inference)
5. A fact the running service did not record stays absent. It is not guessed, taken from the clock or replaced by another mark. In particular, an applied price without a source is not called "entered by hand". (inference from M04, M07, M11)
6. An applied price moves with the facts it had, also when its item, catalogue and edition disagree. The report names the disagreement. (M04; report: inference)
7. A decision with the identity of a record in the decisions service becomes a client answer copy. A decision recorded by the owner becomes a manual mark. A decision whose origin cannot be told is not classified by guess; rule 9 applies. (inference from M09 and M10)
8. One source record gives one record here. Two source records for the same version, kind and document link are one document. Two decision records with the same version, outcome, channel and date are one mark. Any other records are kept apart. (inference)
9. An estimate whose data cannot be represented without loss or contradiction is not moved. An example is several different confirmed publications of one version. It stays untouched in the running service and is named in the report with the reason. (frame, primary actions; example: inference)
10. The report lists every estimate found, either as moved or as not moved with its reason (OR-35).
11. The conversion is written for the data that exist at introduction (OR-40). Its mapping belongs to later states and must keep these guarantees.

### Formal invariants

- INV-33: every sum of a moved version equals the sum in the running service, to the cent. Responsibility: move of existing estimates.
- INV-34: each source estimate yields at most one moved estimate, complete, and appears exactly once in the report. Responsibility: move of existing estimates.

### Required tests

- INV-33: a moved version whose sums differ from what the new core would give keeps its sums, also after opening, comparing and restarting.
- INV-34: a move is interrupted and run again on a copy of the data containing complete, incomplete and contradictory estimates. Each estimate is moved once or reported with a reason, no comment text is present, and the source is unchanged.

### Consequence

The history a client has seen survives the move, and gaps stay visible as gaps.

## Open question OQ-11 — Consumed quantity or full pack

Continues OQ-01 of the frame. Thirty fasteners from a pack of 100 at 7.35 € cost 2.205 € by consumption and 7.35 € as a pack. What does the client's line present?

- **Option A (author's proposal):** the quantity written in the line. The core never rounds up to packs. To charge a whole pack, the editor writes the pack as the quantity.
- **Option B:** the core rounds up to full packs when the pack size is known and presents the full pack.

Both keep exact unit prices and one rounding in the line (A3). Decided by the owner.

## Open question OQ-12 — Form of the line discount

OR-46 gives a separate discount that the client sees but does not say how it is expressed. A3 subtracts it before the single rounding of the line.

- **Option A (author's proposal):** a percentage of quantity × price.
- **Option B:** an amount in euro for the whole line.
- **Option C:** either, chosen on the line.

Control example to confirm for option A: 3 units at 10.05 € with 10 % discount are exactly 27.135 €, so the line total is 27.14 €. Decided by the owner.

## Open question OQ-13 — What applying a price changes on the line

OR-46 says the owner enters the ready client price, with markup inside. Control example K3 has the line total follow the applied catalogue price. Example K2 treats a shop's price as a purchase price. These do not give one result.

- **Option A:** applying any price sets the client price to its value without IVA; the owner may then change it.
- **Option B:** a shop or reference price sets the material part of the internal cost and leaves the client price alone; an item of the owner's price list or a price typed by hand sets the client price.
- **Option C (author's proposal):** the editor chooses at application whether the price becomes the client price or the internal cost.

Every option keeps the applied values on the line (INV-04). If option B is chosen, example K3 needs to be restated. Decided by the owner.

## Open question OQ-14 — Other measures of the cost of materials

The brief makes the measure of the cost of materials a setting and names only its default, the price for the client. OR-55 later has each line count wholly as material or work.

- **Option A (author's proposal):** only the price for the client; no setting exists.
- **Option B:** a setting with a second measure, the owner's internal cost of material lines.

The limit and the warning of A4 stay in both. Under option B the setting is a run setting in `config`. Decided by the owner.

## Open question OQ-15 — Publishing a version the agent fixed

The agent fixes a version "for comparison only" (R0-23). May the owner later publish that same version?

- **Option A (author's proposal):** yes; publishing remains the owner's decision.
- **Option B:** no; the owner fixes a new version and publishes that one.

In both, the version is immutable, has an ordinary number and is published only by the owner. Decided by the owner.

## Open question OQ-16 — Disagreeing decisions on one version

A version may have a client's answer and an owner's manual mark with opposite outcomes, or several records of one kind. Which one gives the offer its status and decides whether the version is accepted?

- **Option A (author's proposal):** the client's answer prevails over a mark in either order of arrival; among records of the same kind the latest recorded prevails; the disagreement is shown to the owner.
- **Option B:** the latest recorded prevails, whatever its kind.
- **Option C:** the first recorded prevails until it is withdrawn.

All records are kept with their source, and a withdrawn mark does not count. The answer also decides when a Holded snapshot may be given. Decided by the owner.

## Open question OQ-17 — Versions that may take a manual mark

- **Option A:** only the version of the current offer.
- **Option B (author's proposal):** any fixed version, including one shown outside the portal and never published, and one whose offer was replaced. A replaced offer stays replaced.
- **Option C:** any version that was published, including a replaced one.

Every option keeps the mark on one whole version, with channel and date, put by the owner only. Decided by the owner.

## Open question OQ-18 — The last accepted version

When several versions of one estimate are accepted, which one is "agreed"?

- **Option A (author's proposal):** the highest version number.
- **Option B:** the latest date of the client's decision. This needs a further rule for equal dates.
- **Option C:** the acceptance recorded last. An answer carried over late could then displace a newer one.

"Agreed" is one version and is absent while none is accepted. Decided by the owner.

## Open question OQ-19 — Correcting a borne-by-owner mark, and differences of quantity

1. May the owner remove or correct the mark?
   - **Option A (author's proposal):** yes; on removal the client price stays at the earlier price until it is edited.
   - **Option B:** yes; on removal the client price becomes the actual price.
   - **Option C:** no; the line is removed and added again.
2. OR-12 names an earlier and an actual price, but a refused difference may be in quantity, such as an area counted short. How is it kept?
   - **Option A (author's proposal):** the extra quantity is a separate line with an earlier price of zero, marked as borne by the owner.
   - **Option B:** the line also keeps an earlier and an actual quantity. This changes model M02.

Fixed versions keep the mark as it stood. Decided by the owner.

## Open question OQ-20 — Estimates the agent may read

- **Option A:** every estimate, through Kernel.
- **Option B:** only estimates the owner has opened to the agent, whoever is the editor. This adds a fact to model M01.
- **Option C:** only estimates where the agent is the current editor. This conflicts with R0-22, by which both may read, and would need that decision changed.

The author makes no proposal. In every option the agent comes only through Kernel, receives no personal data and edits only as the current editor. Decided by the owner.

## Open question OQ-21 — Recognising the owner's window without the platform

- **Option A:** any session on the workstation is the owner.
- **Option B (author's proposal):** one configured account of the operating system, whose keyring holds the window's own token. Other accounts are refused.
- **Option C:** a token PresuPro derives locally and gives to the window at each start.

In every option PresuPro checks the caller itself (R0-05), the login to the workstation is the ground of trust (R0-33), and the agent does not reach PresuPro without the platform. Decided by the owner.

## Open question OQ-22 — Changing the project link

May the link to a Registry project be changed or removed after it is set, for instance after a mistake?

- **Option A:** never.
- **Option B:** by the owner at any time.
- **Option C (author's proposal):** by the owner while no version is fixed.

The identity of the estimate is kept, and an unknown project is refused. A11 currently lists no such transition. Decided by the owner.

## Open question OQ-23 — Archiving a draft without an object

- **Option A:** no; a draft is kept or deleted.
- **Option B (author's proposal):** yes; restoring returns it to draft, and it can be deleted only after that.

A linked estimate returns to linked in both. A11 currently lists no archiving of a draft. Decided by the owner.

## Open question OQ-24 — Uses of an archived version

An archived version can be read and compared. May it also be published or handed over for a PDF or Holded document?

- **Option A (author's proposal):** no; the owner restores the version first.
- **Option B:** yes; the mark only hides it from the usual list.

Its number, content and client decisions stay in force in both. Decided by the owner.

## Open question OQ-25 — The version note as free text

A version note is typed by a person and can contain a name. OR-31 clears only comments and reasons and calls this the one change a fixed version admits. Old comments do not move because they may contain names (OR-40), yet M07 lets old version notes move.

- **Option A (author's proposal):** a note is treated as a comment; clearing removes it, and old notes do not move.
- **Option B:** a note is not free text in this sense; it is neither cleared nor left behind, and the owner checks old notes before the move.

Number, date and sum of the version stay in both. Option A requires M07 to be corrected. Decided by the owner.

## Open question OQ-26 — Place and transport of backup copies

Two obligations need reconciling. A disk failure may lose at most one hour of work (R0-19), which hourly copies on the same disk cannot ensure. The brief sends an encrypted copy to the VPS daily, while the frame lets PresuPro call nothing on the internet and exchange data only with the named platform services.

- **Option A (author's proposal):** PresuPro writes hourly copies to a second disk or device set at installation. A separate tool of the installation encrypts the daily copy and sends it to the VPS.
- **Option B:** PresuPro writes copies to its own disk, and a separate tool carries each one off the workstation every hour.
- **Option C:** PresuPro sends copies itself, as a named exception to the network boundary.

In every option a copy leaving the workstation is encrypted, and a failed copy is shown to the owner. If a separate tool is used, the owner must also decide how its failure becomes visible. Decided by the owner.

## Open question OQ-27 — Contents of the public price list

The owner hands the public estimator a file with the public edition of the price list (R0-28). What does it contain?

- **Items:** all items that are not archived, or only those the owner marks as public.
- **Prices:** the working price with unit and tax basis, or a separate price prepared for the public.

The author's proposal is items the owner marks as public, with name, unit, price and tax basis. This adds a fact to model M15. In every option only the owner makes the file, it is written where the owner chooses, a failed write leaves no partial file, and PresuPro sends nothing itself. Decided by the owner.