# State 2 — Registry record rules: creates, corrections, revisions, lists

Draft of 2026-10-31. The owner accepted the proposals behind these decisions on
2026-10-31 (answers 1–5 of the State 2 plan). They make the State 0 and State 1
texts (`00_product.md`, `01_models.md`) exact where those carried the question
here; they add no responsibility. Field names, types and answer shapes are
States 5 and 6. Every "today" in Registry is the current date in UTC, as every
instant is (L16).

## Accepted decision A01 — a create carries a request id; its repeat changes nothing

R0-36 asks that a create repeated after a lost answer never makes a second
project, customer or room; R0-88 makes publishing a pointer a write of the
agent, which R0-78 asks to be replay-safe too. Equal content cannot tell a
repeat from a second create: a second room of the same name is a second room (R0-10), and recording
the same person twice makes two Customers (R0-16). The caller therefore names
each create once.

### Normative rules

1. 'Create a project', 'record a customer', 'add a room' and 'publish an
   artifact pointer' each carry a request id: an opaque value the caller
   makes, unique for every create it means as new — printable text of at most
   128 characters, made from at least 16 random bytes, as a random UUID is; a
   blank one is missing (A02). That it is random is the caller's duty;
   Registry checks its form only, so the 16 bytes reach no Registry code. The
   128 is the data provider's constant `REQUEST_ID_MAX_CHARACTERS`, which the
   checking code imports (SPEC_STANDARD §15.3.1). The owner interface makes
   one when it renders a create form; Cabinet Kernel gives one as an input
   field of 'add a room' and of 'publish an artifact pointer' (R0-78).
2. Registry keeps the request id with the record the create made, written once
   (M01, M03, M04, M05).
3. A repeat passes stages (1) to (4) of A04 rule 6 like any call — rights,
   the session's set, the existence of its project, its values, a publish's
   type among them (A22) — and, for 'add a room' and 'publish an artifact
   pointer', the check that its project is not archived (R0-17, R0-88). No
   other check of stage (6) is made again for a repeat: the customer a
   project named may since be restricted, and the repeat still answers the
   project.
4. A request id is looked up among the records of the same model — for 'add a
   room' and 'publish an artifact pointer', only those of the project the
   call names, so a record of another project is never reached through it.
   A create whose request id such a record carries is
   a repeat when the facts it supplies equal that record's current facts of
   the same kind: Registry answers the record as it stands now and changes
   nothing. A publish's repeat answers the pointer whatever its status now; it
   neither supersedes nor makes a version (R0-17, R0-88).
5. A create whose request id an existing record carries, with facts that
   differ from that record's current ones — a different value, or the record
   corrected since — is refused, and nothing changes; the caller reads the
   record.
6. Facts are compared as A02 reads them: a required value as written, an
   optional value given blank the same as one not given; a fact made of
   several parts — the object's characteristics — by its parts, whatever
   their order. For 'add a room' and 'publish an artifact pointer' the
   project is one of the facts, and for a publish its publisher too: another
   principal or session repeating the request id is refused.
7. A create without a request id is refused. Creates of one model carrying
   one request id, and the anonymisation or erasure that removes a request
   id, are applied one at a time, each on the result of the one before, in
   the order their transactions take the store's one write lock: of
   two concurrent creates, the first makes the record and the second is a
   repeat or refused by rule 4 or 5 — or, when an erasure applied between
   them removed the request id, a new create (rule 8).
8. A request id leaves its record with the values anonymisation or erasure
   removes (M01, M04); a create arriving after that with the same request id
   is a new create, checked as any create — a customer it names that is now
   restricted, ended or erased refuses it — and, when accepted, answered with
   the new record it made, so it is not silent (R0-36, owner, 2026-11-01).
9. A request id is never an identity: it is not answered as one, and no read
   looks a record up by it.

### Formal invariants

```text
for each model m in {Project, Customer}, and per project for m in
{Room, ArtifactPointer}: records r1 != r2 of m with request ids present have
r1.request_id != r2.request_id   -- A01-1
create(m, request_id = k, facts = f), an existing r of m holding k, and a
check of stages (1) to (4) of A04 rule 6 fails => refused, store unchanged   -- A01-2
create(m, request_id = k, facts = f) with m in {Room, ArtifactPointer}, an
existing r of m holding k, stages (1) to (4) passed, and its project
archived => refused, store unchanged   -- A01-5
create(m, request_id = k, facts = f), an existing r of m holding k, stages
(1) to (4) passed, for m in {Room, ArtifactPointer} its project not
archived, and f = current_facts(r) => answer r, store unchanged   -- A01-3
create(m, request_id = k, facts = f), an existing r of m holding k, stages
(1) to (4) passed, for m in {Room, ArtifactPointer} its project not
archived, and f != current_facts(r) => refused, store unchanged   -- A01-4
```
### Required tests

1. Two 'create a project' calls with the same request id and equal facts make
   one project; the second answers it. That request ids are unique for
   every model is shown by test 12.
   Shows A01-3. [witness: verification:registry_a01_equal_repeat_answers_existing_project]
2. The same request id with a different display name is refused and nothing
   changes.
   Shows A01-4. [witness: verification:registry_a01_same_request_id_other_name_refused]
3. Two 'add a room' calls with different request ids and the same name make
   two rooms (R0-10).
4. A repeat of a project's create after the project was archived answers the
   archived project and does not reactivate it.
   Shows A01-3. [witness: verification:registry_a01_repeat_after_archive_not_reactivated]
5. A create without a request id is refused.
6. After anonymising a project, a create with that project's former request id
   makes a new project with a new id.
7. Kernel retrying a publish with the same request id gets the same pointer
   and version; the pointer it made is not superseded. That request ids are
   unique for every model is shown by test 12.
   Shows A01-3. [witness: verification:registry_a01_publish_retry_returns_same_pointer]
8. A repeat of a project's create after the project was corrected is refused.
   Shows A01-4. [witness: verification:registry_a01_repeat_after_correction_refused]
9. A repeat of 'record a customer' giving an empty e-mail equals one that gave
   none.
   Shows A01-3. [witness: verification:registry_a01_blank_optional_equals_absent_on_repeat]
10. Kernel repeating 'add a room' after the project left its session's set is
    answered as not found (A10).
   Shows A01-2. [witness: verification:registry_a01_repeat_outside_session_set_not_found]
11. Repeating a publish after its type was removed is refused as an unknown
    type (A22).
   Shows A01-2. [witness: verification:registry_a01_repeat_publish_removed_type_refused]
12. Two concurrent creates with one request id and equal facts — of a
    project, a Customer, a room of one project, a pointer of one project by
    one publisher (for Kernel, naming one session) — make one record; the
    other answers it. With different facts, or another publisher, the second
    is refused as a conflict. The same request id for rooms of two different
    projects makes two rooms.
   Shows A01-1, A01-3, A01-4. [witness: verification:registry_a01_concurrent_creates_make_one_record]
13. A repeat with equal facts of 'add a room' or of a publish, after its
    project was archived, is refused and nothing changes.
   Shows A01-5. [witness: verification:registry_a01_repeat_on_archived_project_refused]
14. A repeat failing any check of stages (1) to (4) of A04 rule 6 is refused,
    is never answered as a repeat, and nothing changes: one from a service
    without the right (1); Kernel's after the project left its session's set
    (2); a room's on a project deleted whole since (3); one whose required
    value is now given blank, or a publish of a removed type (4).
   Shows A01-2. [witness: verification:registry_a01_repeat_failing_early_stage_refused]

### Consequence

Kernel's retried 'add a room' or publish and a resubmitted owner form are
safe, and Registry keeps nothing but the request id to tell a repeat. A
request id is not a deduplication of look-alike records: Registry still never
merges records because they look alike (R0-34).

Restated on 2026-11-24, under the owner's direction of that day
(data-protection matrix, `sources/privacy_requirements_20261123.md`: every
measure names the test that confirms it), after the witness review
(`tests/semantic/review/SUMMARY.md`) and the independent judge of the
witnesses found that the formulas did not say which test shows which part:
the refusal of a repeat on an archived project, a branch of A01-2 before,
is its own invariant A01-5 (rule 3), so a test of one refusal no longer
answers for the other; each formula is written whole, its identifier on its
last line, the conditions it rests on in it; tests 1 and 7 show A01-3, and
A01-1 for every model is test 12's. No normative rule changed. The
concurrent creates of rule 7 are witnessed only when the calls overlap
(test 12): a deterministic witness would need a point to hold a
transaction, which the specification does not name; that remains carried
to Factory verification.

## Accepted decision A02 — a required value is present and not blank

### Normative rules

1. A required value given as an empty string or as white space only is missing,
   and the action is refused as for a missing value: a project's display name
   and its object's address (R0-45), a Customer's name and kind (Primary
   actions), a room's name (R0-10), a session's access request text.
   White space, here and wherever this specification reads a given value's
   white space, is exactly the 25 code points of Unicode's `White_Space`
   property: U+0009 to U+000D, U+0020, U+0085, U+00A0, U+1680, U+2000 to
   U+200A, U+2028, U+2029, U+202F, U+205F and U+3000; no other character is
   white space, whatever a language's own operation counts, and `strip(v)`
   below removes these from both ends of `v`. Decided on 2026-11-25, after
   the State 2 round-120 (T16) found that the set was left to the
   implementation's language; the property's list is named whole so that it
   does not move with a Unicode version. The set is one value of the
   release, the imported `WHITE_SPACE_CODE_POINTS` constant, which the code
   that reads a given value imports (SPEC_STANDARD §15.3.1); no other place
   holds it.
2. A value that is present is kept exactly as written; Registry trims and
   rewrites nothing (R0-68).
3. An optional value given as an empty string or white space only is absent.
4. A present value is refused when it is outside the form State 1 declares,
   at stage (4) of A04 rule 6, every such value named: an alias longer than
   40 characters, counted as Unicode code points (R0-90, M01) — its length
   only, its content being the owner's rule (R0-82); an object kind
   outside `apartment`, `house`, `commercial`, `other` (M02); a floor area not
   greater than zero, a number of rooms that is not a whole number of at
   least 1, or a floor that is not a whole number (M02); a customer language outside `es`, `ru`, `en` (M04). An
   absent object kind, characteristic, customer language, fiscal address,
   postal code, city, province or country (OR-01) is never refused
   (rule 3); a Customer's kind stays required (rule 1). The bounds are
   values of the release, each the data provider's constant the checking
   code imports (SPEC_STANDARD §15.3.1): the floor area's exclusive lower
   bound, 0, as `OBJECT_FLOOR_AREA_MIN_EXCLUSIVE`, and the number of rooms'
   lower bound, 1, as `OBJECT_ROOMS_MIN`; that a number of rooms and a floor
   are whole numbers is their fields' type (SPEC_STANDARD §15.2 check 0). The same checks hold
   for every action that gives the value — a create and a correction, which
   are refused at stage (4); and the names and aliases the import's mapping
   gives, which A16 rule 1 handles and A04 rule 6 excepts: such a value is
   shown in the mapping,
   keeps the confirmation step from being shown, and refuses a confirmation,
   while the mapping request itself is answered. The import file
   holds none of the other values: the v1 Registry has no object kind,
   characteristic or customer language (State 1 M02, M04), and the import
   gives none. The 40 is one value of the release, the data provider's
   constant `ALIAS_MAX_CHARACTERS` = 40, which the checking code imports
   (SPEC_STANDARD §15.3.1); the vocabularies reach the code as the model
   enumerations State 6 declares.

### Formal invariants

```text
v given and strip(v) = "" => v is read as not given: missing when it is
required, absent when it is optional   -- A02-1
a required value not given => the action refused as for a missing value,
store unchanged   -- A02-6
for every stored required value v: v present and strip(v) != ""   -- A02-2
stored(v) = given(v) whenever v is given and strip(v) != ""   -- A02-3
for every stored object: rooms absent or (rooms is a whole number and rooms >= OBJECT_ROOMS_MIN)   -- A02-4
for every stored object: area absent or area > OBJECT_FLOOR_AREA_MIN_EXCLUSIVE   -- A02-7
for every stored object: floor absent or floor is a whole number   -- A02-8
for every stored alias a: a absent or code_points(a) <= ALIAS_MAX_CHARACTERS   -- A02-5
```
### Required tests

1. A project with a display name of three spaces is refused.
   Shows A02-1, A02-2. [witness: verification:registry_a02_blank_display_name_refused]
2. A room name `"  Cocina "` is stored with its spaces.
   Shows A02-3. [witness: verification:registry_a02_room_name_spaces_kept_as_written]
3. A Customer correction giving an e-mail of `""` clears the e-mail.
   Shows A02-1. [witness: verification:registry_a02_empty_optional_email_clears_it]
4. An alias of 40 characters is stored; one of 41 is refused and nothing
   changes.
   Shows A02-5. [witness: verification:registry_a02_alias_over_forty_code_points_refused]
5. A project created with kind `villa`, or with a floor area of 0, is
   refused naming both values; one created with no kind and no
   characteristic is accepted. The bounds of the number of rooms and of the
   floor are test 6's.
   Shows A02-7. [witness: verification:registry_a02_out_of_form_values_all_named]
6. A number of rooms of 0 and one of 2.5 are each refused as out of form;
   1 and 7 are stored. A floor of -1 is stored; 1.5 is refused. A floor area
   of 0.01 is stored as given; one of 0 or -3 is refused; a project with no
   characteristic at all is stored without one.
   Shows A02-3, A02-4, A02-7, A02-8. [witness: verification:registry_a02_object_characteristic_bounds_checked]

7. A Customer's name and an access request text with spaces around them are
   stored as written; a room name, a Customer's name and an access request
   text of spaces only are each refused and nothing changes.
   Shows A02-1, A02-2, A02-3. [witness: verification:registry_a02_required_texts_blank_refused_padded_kept]
8. A project created without a display name, a room added without a name, a
   Customer recorded without a kind and an access request without a text
   are each refused as a missing value, and nothing changes.
   Shows A02-6. [witness: verification:registry_a02_required_value_not_given_refused]

9. A Customer, a person or a company, recorded with its fiscal address,
   postal code, city, province and country all empty is accepted, each of
   the five stored as absent (rules 3, 4; OR-01).

### Consequence

L17's empty strings are closed: a blank required value never reaches the
store.

Restated on 2026-11-24, under the owner's direction of that day
(data-protection matrix, `sources/privacy_requirements_20261123.md`: every
measure names the test that confirms it), after the witness review
(`tests/semantic/review/SUMMARY.md`) and the independent judge of the
witnesses found that one identifier held several conditions no one test
shows: A02-1 was the definition `missing(v) <=> v is absent or strip(v) =
""`; its blank half stays A02-1 (rules 1, 3) and its absent half, a required
value not given refused, is A02-6 with its own test 8; A02-4 held the
number of rooms, the floor area and the floor, now A02-4, A02-7 and A02-8,
test 5 showing the floor area and test 6 all three; each formula is written
whole, its identifier on its last line. No normative rule changed.

## Accepted decision A03 — a correction replaces the editable facts as a whole

### Normative rules

1. 'Correct a project' gives every editable fact of the project: display name,
   alias, customer link and the object — address, kind, characteristics
   (R0-45). 'Correct a customer' gives every editable fact of the Customer:
   kind, contact data, fiscal data — tax id, legal name (R0-80), fiscal
   address, postal code, city, province, country (OR-01).
2. An optional fact the correction does not give is cleared; there is no
   partial correction.
3. The facts a correction does not edit — identity, status, marks, the
   created instant, request id — are not part of it and do not change by it;
   its revision and last-changed instant follow A04 (owner, 2026-11-24).
4. A correction that gives exactly the stored facts is accepted and changes
   nothing: revision and last-changed instant stay, and no audit entry is
   written (A05).
5. A correction newly naming a customer is checked as State 0 says: unknown,
   erased, restricted or ended refused (R0-16, R0-51, R0-57). Keeping the
   customer already named is not newly naming it.

### Formal invariants

```text
after correct(p, facts f) accepted:
  editable(p) = f   -- A03-1
  non_editable(p) = non_editable(p before)   -- A03-2
  f = editable(p before) => p = p before   -- A03-3
```

### Required tests

1. A project correction without an alias clears the alias.
   Shows A03-1. [witness: verification:registry_a03_correction_without_alias_clears_it]
2. A correction equal to the stored card leaves the revision where it was.
   Shows A03-3. [witness: verification:registry_a03_equal_correction_keeps_revision]
3. A correction keeping a customer that has since been restricted is accepted;
   one newly naming a restricted customer is refused.

4. A Customer correction replaces every editable fact, clearing an optional
   one it does not give; its identity, created instant, request id and marks
   stay; one giving exactly the stored facts leaves the revision.
   Shows A03-1, A03-2, A03-3. [witness: verification:registry_a03_customer_correction_replaces_editable_facts]

### Consequence

L04 is kept as the rule and made explicit: the owner interface sends the whole
card it showed, and what the owner emptied is cleared.

## Accepted decision A04 — every change that moves a revision states it

### Normative rules

1. Every action that moves a Project's or a Customer's revision ("Revisions and
   times") states the revision it was made against: correcting, archiving and
   erasing a project; correcting a customer, erasing its contact data,
   restricting and lifting, ending and resuming the relationship. Erasing a
   project or a Customer's contact data states the revision it was made
   against and leaves no revision behind (M01, M04): the record is anonymised,
   erased or deleted, not given a next revision.
2. A stated revision that is not the record's current one is refused as stale,
   and nothing changes (R0-35); so is an action that states none for a record
   that has one.
3. An action that would change nothing (A03 rule 4, A05) still states the
   revision and is refused when it is stale. An anonymised project and an
   erased Customer have no revision (M01, M04): an action on them states
   none. A revision stated for one is not its current one, and the action is
   refused as stale (rule 2): stage (5) of rule 6 applies to it, and comes
   before stage (6) and the refusals of A05 rule 4 — a resubmitted erasure that
   states the revision the record was erased from included; read again, the
   record shows no revision, and the action stating none is answered as
   State 0 and A05 say.
4. Every action is atomic: it applies all its changes or none.
5. Actions on records without a revision — adding a room, publishing or
   withdrawing a pointer, session actions — state none; the session's owner
   actions state its access version instead (A12).
6. Every operation — read or change, of a service, Kernel or the owner —
   checks in one order, and the first failure is its answer; a stage that
   does not apply to it is skipped, and each check an operation states belongs
   to the stage of its kind: (1) the caller's authentication and its right to
   the operation (A09) — for the owner, a valid owner session (sign-in
   excepted, A13 rule 4), then for a change its CSRF value (R0-29), then a confirmation value where one is
   asked (A13);
   (2) for agent authority, the session and its set (A10), whose refusal
   hides every later failure; (3) that every record the action names exists —
   its target and any it newly names, such as a customer; (4) the
   values given (A02, A08, A22); (5) the stated revision or access version
   (A12); (6) the record's lifecycle — archived, erased, anonymised, not in the
   set, a customer's eligibility, a conflict. A transition that passes all six
   may be a repeat that changes nothing (A05). A create's repeat is the one
   exception: it is recognised after stages (1) to (4) and its project's
   archive check (A01 rule 3), and the rest of stage (6) does not apply to
   it. When several checks of one stage fail, the answer names every one of
   them. The import's mapping request is the one operation whose stage (4)
   answers instead of refusing for the values the owner gives in it: a
   missing or out-of-form name, alias or Customer value is shown in the
   mapping, which is its answer (A16 rule 1, A02 rule 4), as are malformed
   records, conflicts and missing values (A16 rule 1); only the file's own
   checks (A16 rule 3) and a pick that is not a project of the file or is
   given twice refuse the request.

### Formal invariants

```text
answer(a) = first failing check of a in the order (1)..(6), else its effect   -- A04-1
action a that may move the revision of r in {Project, Customer}, with
a.stated_revision != r.revision => refused, r unchanged   -- A04-2
action a that may move the revision of r in {Project, Customer}, accepted,
changed(r), r keeping a revision => r.revision' = r.revision + 1 and
r.last_changed' = now   -- A04-3
accepted erasure, anonymisation or deletion of r in {Project, Customer} =>
r has no revision after   -- A04-4
action a on r in {Project, Customer} with no revision, a.stated_revision
present => refused as stale, r unchanged   -- A04-5
action a that may move the revision of r in {Project, Customer}, accepted,
not changed(r) => r.revision' = r.revision   -- A04-6
```

### Required tests

1. Two owner tabs correct one project from revision 3; the first is accepted,
   the second is refused as stale.
   Shows A04-2, A04-3. [witness: verification:registry_a04_second_tab_stale_revision_refused]
2. Restricting a customer with an old revision is refused.
   Shows A04-2. [witness: verification:registry_a04_restrict_with_old_revision_refused]
3. Archiving moves the revision once; archiving again with the new revision
   answers the project unchanged.
   Shows A04-3, A04-6. [witness: verification:registry_a04_archive_moves_revision_once]
4. Correcting an archived project with a stale revision is refused as stale,
   not as archived.
   Shows A04-1, A04-2. [witness: verification:registry_a04_stale_before_archived_refusal]
5. Kernel naming a project outside its set with a blank room name receives the
   not-found answer, not the missing-name refusal.
   Shows A04-1. [witness: verification:registry_a04_session_set_hides_missing_name]
6. Erasing a Customer's contact data again from the form that erased it,
   stating that revision, is refused as stale and changes nothing; erasing it
   stating no revision answers it unchanged.
   Shows A04-4, A04-5. [witness: verification:registry_a04_erasure_resubmit_with_revision_stale]
7. Restricting an erased Customer from a card read before its erasure is
   refused as stale, not as erased.
   Shows A04-1, A04-5. [witness: verification:registry_a04_erased_customer_stale_before_erased]
8. Restricting a Customer that has a revision, stating none, is refused as
   stale, not as a missing value.
   Shows A04-2. [witness: verification:registry_a04_missing_revision_refused_as_stale]

9. An owner correction without the session's CSRF value and stating a stale
   revision is refused for the CSRF value, not as stale.
   Shows A04-1. [witness: verification:registry_a04_csrf_refusal_before_stale]
10. After anonymising a project it has no revision: correcting or erasing it
    stating its former revision is refused as stale and changes nothing; a
    project deleted whole is not found.
   Shows A04-4, A04-5. [witness: verification:registry_a04_anonymised_project_former_revision_stale]
11. A correction that changes a project moves its revision by exactly one and
   sets its last-changed instant to the current instant; one that changes
   nothing leaves both. Shows A04-3, A04-6.
   [witness: verification:registry_a04_change_moves_revision_and_last_changed]

### Consequence

One rule for every record change; the owner interface always shows and sends
the revision of the card it rendered, and none for a card that shows none
(rule 3).

Restated on 2026-11-24, after the independent judge of the witnesses read
the continuation of A04-3 as part of A04-4 and the shared heading line as
part of A04-2 alone: each formula is written whole, its identifier on its
last line, with the action and record it speaks of. No formula's meaning and
no normative rule changed. A04-1 is shown by the stage pairs the Required
tests name — (1) before (5), (2) before (4), (5) before (6) — and not by
every pair of stages; the other pairs remain carried to Factory
verification.

## Accepted decision A05 — a repeated transition returns the record unchanged

### Normative rules

1. A transition to the state a record is already in, that passes every check
   of A04 rule 6, is accepted and changes nothing: archiving an archived project (R0-12), anonymising an anonymised
   one (R0-71), erasing an erased Customer (Primary actions), restricting a
   restricted Customer, lifting an unrestricted one, ending an ended
   relationship, resuming one that is not ended (R0-84), granting a project
   already in a session's set, making the active project active again,
   clearing an active project that is already clear, registering a registered
   session (R0-53).
2. Such a transition answers the record as it stands; its revision, its
   last-changed instant and a session's access version stay; no audit entry
   is written and no confirmation id is minted.
3. Ending an ended relationship with another date does not move the date: the
   owner resumes and ends again to change it.
4. The refusals State 0 states stay refusals and come first: withdrawing a
   withdrawn or superseded pointer (Primary actions), revoking a project not
   in the set (answered as not granted), deleting an anonymised project whole
   (R0-71), granting or making active an archived project — already granted
   or active included (R0-70).

### Formal invariants

```text
transition t to state s on record r with state(r) = s, passing every check
of A04 rule 6 => accepted, r unchanged, no AuditEntry, no confirmation id   -- A05-1
```

### Required tests

1. Restricting a restricted Customer answers it, with the same revision and no
   new audit entry.
   Shows A05-1. [witness: verification:registry_a05_restrict_restricted_customer_unchanged]
2. Ending an ended relationship with a new date keeps the old date.
   Shows A05-1. [witness: verification:registry_a05_end_ended_relationship_keeps_date]
3. Granting a project already granted leaves the access version.
   Shows A05-1. [witness: verification:registry_a05_regrant_keeps_access_version]
4. Withdrawing a withdrawn pointer is refused.
5. Granting again a granted project that has since been archived is refused,
   and the project stays in the set (R0-46, R0-70).

6. Archiving an archived project, anonymising an anonymised one, erasing an
   erased Customer, lifting an unrestricted Customer, resuming a relationship
   that is not ended, making the active project active again, clearing an
   active project already clear and registering a registered session each
   answer the record unchanged: its revision, last-changed instant and access
   version stay, no audit entry is written and no confirmation id minted.
   Shows A05-1. [witness: verification:registry_a05_every_repeated_transition_answers_unchanged]

### Consequence

The audit log holds changes only (R0-58), and a retried transition is safe.

Restated on 2026-11-24: the formula is written whole with its identifier on
its last line, as the independent judge of the witnesses reads one
formula per identified line; its meaning did not change.

## Accepted decision A06 — every list has one declared order

### Normative rules

1. 'List projects': by last-changed instant, latest first, then by
   `project_id` (L10).
2. 'List rooms': by name, then by `room_id` (L10).
3. 'List artifacts': by type, then by version, highest first, then by pointer
   id (L10).
4. 'List customers': Customers that are not erased by name, then by
   `customer_ref`; erased ones after them by `customer_ref`.
5. 'List agent sessions': by registration instant, earliest first, then by
   session identity.
6. 'Read the audit log': by sequence number, ascending (M09).
7. Every key is ascending unless named "latest first" or "highest first".
   Names, artifact types and identities compare by Unicode code point of the
   stored text; instants and numbers by value.
8. A collection inside an answer follows the order of the list that answers it
   alone: a project card's rooms as 'list rooms'; the agent projection's
   pointers as 'list artifacts'; a session's granted ids by `project_id`; the
   import mapping's projects by `project_id`, each one's rooms and pointers as
   their lists, and the Customers it makes by their v1 value.

### Formal invariants

```text
every list answer is totally ordered by its key; equal keys never occur,
because each key ends in an identity or a sequence number   -- A06-1
```

### Required tests

1. Two projects changed at the same instant list by id.
   Shows A06-1. [witness: verification:registry_a06_same_instant_projects_list_by_id]
2. An erased Customer lists after every Customer that is not erased.
   Shows A06-1. [witness: verification:registry_a06_erased_customers_list_last]
3. Artifacts of one type list version 3, 2, 1.
   Shows A06-1. [witness: verification:registry_a06_artifact_versions_list_highest_first]
4. A project card lists its rooms in the order of 'list rooms'.
   Shows A06-1. [witness: verification:registry_a06_project_card_rooms_follow_list_rooms]

5. Two agent sessions registered at the same instant list by session identity;
   the audit log lists by sequence number, ascending; the agent projection's
   pointers follow 'list artifacts'; a session's granted ids list by
   `project_id`; the import mapping lists its projects by `project_id`, each
   one's rooms and pointers as their lists, and the Customers it makes by their
   v1 value.
   Shows A06-1. [witness: verification:registry_a06_nested_collections_follow_declared_order]

### Consequence

Answers are deterministic; no list pages (L09 is States 5 and 6).

Restated on 2026-11-24: the formula is written whole with its identifier on
its last line, as the independent judge of the witnesses reads one
formula per identified line; its meaning did not change.
