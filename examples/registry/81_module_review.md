# Stage 8.1 — module review of Registry (2026-11-25)

The record behind `81_module_review_status.json`. Each of the then 23 modules was
reviewed from its packet
(`python tools/design_module_review.py examples/registry --module <name> --slice --json`)
by the Stage 7.1 adversarial method
(`skills/spec-authoring/STAGE_7_1_SEMANTIC_HANDOFF.md`):

- for every material flow and callable, the strongest materially different
  observable behaviour the packet still admits;
- placeholder resistance.

Every finding was repaired in its owning state, then reviewed again on the
rebuilt packet. No State 0–5 text changed: every repair is a State 7 note,
the State 6 import-file format, or a State 8 import edge.

## Deterministic modules

`models`, `data_provider`, `clock`, `runtime_settings` and
`store_persistence` are emitted by the Factory from closed IR. Their review
ran the Factory's own route on the Factory's own cut of each module:

1. `normalize_spec` and `build_local_spec`;
2. the module's emitter (`generate_models_draft`,
   `generate_data_provider_draft`, `generate_system_clock_draft`,
   `generate_runtime_settings_draft`, `generate_repository_draft`; Factory
   main `161f7c8d`);
3. compilation of every draft.

The first run found that the repository emitter refused `store_persistence`:
`SqliteStoreRepository` implements `StoreRepository`, but the module did not
import it. Its edges come from the State 8 skeleton, because an
emitter-written module lies outside the imports closure. The edge was
added (`2a3dc929`). On the final spec all five emit and compile.

The Workbench admission did not catch this. FA018 cuts every module, but
for an emitter-written module it runs no emitter, and the projection does
not derive the implemented-port edge. This is a tools gap, recorded for a
`tools/*` change.

## Behavioural modules

| Wave | Modules | Findings | Repairs |
|---|---|---|---|
| 1 | `operations`, `owner_interface`, `owner_sessions`, `migration_import` | 13, then 6 more opened by the repairs | `0013dcf8`, `2c2b07a9` |
| 2 | `store`, `audit_log`, `projects`, `customers`, `artifact_pointers`, `agent_sessions`, `service_access`, `service_api`, `configuration`, `instance_lifecycle`, `backups`, `random_values`, `given_values`, `upload_framing` | 26 | `43395d65`, `0a503a2e` |

The material repairs:

- **Audit.** A grant writes `session_project_granted` only when a project
  joined the set (M09).
- **Owner sessions.** The expiry pass decides by the time limits alone, so a
  request admitted before a sign-out still finds its session. The pass takes
  its reading in the same hold as an arrival.
- **Owner interface.** Each page names the links and forms it carries, so
  every owner action is reachable from a page.
- **Refusal paths.** Stated everywhere the State 5 Stages convention and
  A10 rule 3 require them, including agent-call refusals: the input that
  names the target, or the session header.
- **Numbers.** One ASCII grammar for given numbers (`check_value_forms`).
  `create_project` writes a stored number back as the text it was given, so
  an identical retry is a repeat (A01 rule 3).
- **Text forms.** Instants and dates are explicit forms, no longer a
  library reader whose accepted forms vary with its version. This covers the
  import file, owner dates and the backup record.
- **Smaller points.** Time boundaries (`at or past`), the scope of the
  import file's text-or-null check, Bearer scheme case, UTF-8 header
  decoding, exclusive IPv6-only listeners, and an empty filename naming a
  file. A failed snapshot's copy is removed, and the A18 rule 4 temporary
  name is used.

The reviewers' reports, with quotes, interpretations and re-reviews, were
working files of this session. This record keeps their results.

## Verdicts and the ledger

Final verdicts, as the reviewers gave them on the packets the ledger hashes:

- **PASS:** `operations`, `audit_log`, `projects`, `customers`,
  `service_access`, `service_api`, `configuration`, `instance_lifecycle`,
  `upload_framing`.
- **PASS_INTERNAL_VARIATION:**
  - `owner_interface`: page layout and presentation are free; which links
    and forms each page carries is fixed.
  - `owner_sessions`: a signed-out session whose step raised before
    `sign_out_owner` lingers, refused, until a time limit ends it.
  - `store`: the engine's busy wait under WAL is left to the engine.
  - `artifact_pointers`, `backups`, `random_values`: implementation detail
    only.
  - `given_values`: which code points count as unassigned follows the
    runtime's Unicode version.
- **Residual, low, settled after the reviewer's own named repair:**
  - `migration_import`: the instant text form, now explicit.
  - `agent_sessions`: the `read_session_access` path (`0a503a2e`).

  These packets changed only by those lines.

`PASS_INTERNAL_VARIATION` is recorded as `PASS`. The Stage 7.1 method
counts an internal variation as closed: no observable difference remains.
The admission code accepts only `PASS`, a divergence already recorded as
G18 in `docs/INSTRUMENT_INVENTORY_20261108.md`. Each module's summary in
the status file names its reviewer's class.

## Repair after the first Route B run (2026-11-25)

Route B run `registry-route-b-20261125T142104Z` stopped at
`migration_import`. The Factory's generation microscope (static lens)
found notes naming foreign exports that the module's import surface does
not carry:

| Module | Named, not imported | Recorded decision |
|---|---|---|
| `migration_import` | `PathElement`, `ImportCustomerValue` | rejected: never named in code |
| `artifact_pointers` | `PathElement` | rejected: never named in code |
| `projects` | `Customer` | rejected: named only to forbid reading it |
| `projects` | `ALIAS_MAX_CHARACTERS`, `OBJECT_FLOOR_AREA_MIN_EXCLUSIVE`, `OBJECT_ROOMS_MIN` | rejected: named only by a test clause |

The two `PathElement` rows were revised on 2026-11-26 (owner): see
"2026-11-26: a module that builds a path or a header imports its model"
below. The other rows stand.

Every decision stands, so the notes no longer name the symbols. The same
paths, fields and bounds are described in words, and the meaning is
unchanged. The `create_project` test clause now names its bounds through
`check_value_forms`, the function that applies them.

A first repair (`c0a576eb`) instead turned the constants into `uses`
(`reads`). The second Route B run (`registry-generation-20261125T145132Z`)
rejected `projects` at coverage: a `uses` entry obliges the code to import
the symbol, and only the test reads these. The original rejection was
right, and the second repair restores it.

The three packets changed by these lines only. The author re-read them
against the reviewed text and re-hashed them. No reviewer verdict
changed.

The same run hit the generation output limit (16000 tokens) on
`migration_import`, whose generated code was cut off. That is a run
parameter, not a specification defect.

## Repair after the third Route B run (2026-11-25)

Run `registry-generation-20261125T153831Z` rejected `backups` for two
reasons.

- **The `cryptography` package was not declared.** State 6 already
  decided the package ("This needs the `cryptography` package, pinned by
  digest", A18, A20), but no State 8 import table carried it. The
  candidate's four imports failed the Factory's `unknown_top_level_import`
  gate. `imports.third_party` and `imports.third_party_by_module.backups`
  now hold the four import lines. The encryption scheme is unchanged.
- **The no-follow flag was probed with `hasattr`.** Three notes require
  "without following a link", and the generator probed the flag
  defensively. They now say the flag is named directly and never probed.
  The flag is not named in the notes, because the Factory validator reads an
  upper-case name in a note as a data symbol (§15.3).

Only the `backups` packet changed. The author re-read it and re-hashed it.
No reviewer verdict changed.

## Repair after the fourth Route B run (2026-11-25)

Run `registry-generation-20261125T155255Z` rejected `owner_interface`:
its page renderer told an enumeration member by `hasattr(value, "value")`
(`reflective_attribute_access`).

- **`owner_interface`.** `_render_owner_page` now tells each value's kind by
  its declared type, never by probing an attribute, and writes an
  enumeration member as its value. Two `[BEHAVIOR]` notes, added during this
  review, give each answer type its own links and forms, so the code must
  tell those types apart. The earlier rejection of the eleven answer types
  these notes name ("renders every answer as itself") was therefore stale.
  They are now `uses` (`inspects`). Their field types are rejected: they
  are read by attribute.
- **`instance_lifecycle`**, before its generation. `start_instance`
  binds exclusively by setting no address or port reuse option, uses the
  socket module's IPv6-only option, and names every option directly. Its
  notes no longer name `LoadedConfiguration` or `OpenedStore`, which stay
  rejected because they are read by attribute.

A static-lens sweep of every behavioural module on the new spec is clean,
except for `operations` and `service_api`. Both still name types they do
not import, but both already generated and passed coverage, so they are
left unchanged. Only the `owner_interface` and `instance_lifecycle` packets
changed. The author re-read them and re-hashed them, and no reviewer
verdict changed.

## Repair after the fifth Route B run (2026-11-25)

Run `registry-generation-20261125T160218Z` rejected `owner_interface`
again for `reflective_attribute_access`, this time in a field-path walker:
`hasattr(value, "model_dump")`. The note forbade the probe but gave no
replacement. `_read_owner_request`'s path rule now says how to walk a
value:

- tell a model by `isinstance` against the pydantic base model class;
- walk its fields by iterating it, which yields name and value in declared
  order (checked on pydantic 2.12.5);
- tell an enumeration member by `isinstance` against the enum class.

`_render_owner_page` walks by the same rule. `owner_interface` declares
`from pydantic import BaseModel` in `third_party_by_module`.

Verified on the rejected candidate with that one helper replaced: the
Factory's full static gate set reports no blocking finding.

## The host is Linux (A20 rule 6, 2026-11-25)

Three of the rejections above were the generator hedging on the host. A
writer that had to open without following a link, or bind exclusively and
to IPv6 alone, was not told where the code runs, so it probed with
`hasattr`. As in cabinet-kernel (its A20 rule 3, 2026-10-18), the owner
decided that Registry runs on Linux alone with CPython 3.12.

- **State 2.** A20 rule 6 states the decision. Its Required tests 5–7 show
  the base image and Python, a release with external code loading, and an
  installation on a non-Linux kernel. A21 records the re-review. States 2–5
  rounds 131–135, 80–82, 68 and 58 closed. Their release-process topics
  were carried to generation, factory_checks or deploy, and the topics on a
  Linux baseline were accepted, as for cabinet-kernel.
- **State 7.** The no-follow notes of `backups` and the listener note of
  `start_instance` cite A20. The `backups` and `instance_lifecycle`
  packets changed by these words only. The author re-read and re-hashed
  them.

## The imports table against the accepted code (2026-11-25)

Once Route B had built all 23 modules (spec `ceb5f485`), the imports
closure compared the table with the code:

- **Six symbols the code annotates, and the union variants it names, were
  not in `uses`.** They were first taken as `uses` with basis `code`, then
  dropped again. The code evidence comes from the untracked `app/` that the
  deploy leaves on the line, and FA008 refuses that dirty checkout. Before
  OTK, an admission can therefore never see the code. These are
  annotations of locals, not part of the minimal import surface.
- **34 `inspects` uses the code never names are rejected.** These are the
  success variants in `operations` and `StartDiagnostic` in
  `instance_lifecycle`. The code tells an outcome by `isinstance` against
  `Refusal`, or by the union's `result` field, and reads the variant by
  attribute.

The closure is closed. Packets that changed were re-hashed after the
author re-read them, and no verdict changed.

## Every generic model walk states its means (2026-11-25)

Run `registry-generation-20261125T171458Z` rejected `operations`.
`_answer_class` walked the answer tree with `hasattr(value, "__dict__")`,
the same hole as `owner_interface`'s walker, whose rule had been written
only there. The same rule now stands in every note whose callable walks
models generically:

- `_answer_class` (`operations`);
- `_confirmation_binding_digest` (`owner_sessions`);
- `_write_service_answer` (`service_api`), which also tells enumeration
  members by `isinstance`.

The rule: tell a model by `isinstance` against pydantic's base model
class, take its fields by iterating it, and never use `hasattr`, `getattr`,
`setattr`, `vars`, `__dict__` or `model_dump`. Each of these modules
declares `from pydantic import BaseModel`.

`owner_sessions` and `service_api` had passed generation, and only by the
draw. The rejected `operations` candidate, with its walker rewritten to
the rule, passes the Factory's static gates.

## The closing drain is timed by monotonic_reading (2026-11-25)

Run `registry-generation-20261125T172939Z` handed `instance_lifecycle` back
for the spec (`undeclared_elapsed_clock_access`). The staged close drains
for at most `LISTENER_CLOSE_DRAIN_SECONDS` since the shutdown, a total
State 6 decided (owner, 2026-11-24). The note said "measured as the
socket's own timeout", which cannot bound a total, so the candidate read
`time.monotonic()`.

The note now times the drain by `monotonic_reading`, the module's
elapsed-time authority. One reading is taken at the shutdown and one
before each read. Each read waits at most the time left, and the drain ends
when no time is left or a read waits it out. With a clock that does not
move, as a test fixture's, a read that waits out its time still ends the
drain.

Checked on the rejected candidate with the deadline taken from
`monotonic_reading`. The Factory's time-source gate passes it, and the
original reproduces both findings.

## Test seams named (2026-11-25)

The `semantic_runtime` fixture went to an outside implementer. The owner
decided to close the seams it needs in the specification first. State 6
`60_contracts.md` now has a "Test seams" section, and State 6/7 gained three
internal functions:

- **`instance_lifecycle._start_passes`.** The pass notes moved here from
  `start_instance`, which now calls it once.
- **`backups._run_backup`.** The run's step notes moved here from
  `run_daily_backup_if_due`. That function now starts `_run_backup` with
  the look's UTC date as `run_date`.
- **`store._integrity_ok`.** `check_store_file` asks it for the
  `INTEGRITY` check.

Each seam is called through its module's name at call time, so replacing
the module's attribute takes effect. A test release is defined as the same
code beside another `data_provider`.

Behaviour is unchanged: the same steps sit under named functions. The
author re-read the `backups`, `instance_lifecycle` and `store` packets and
re-hashed them. The other twelve re-hashed packets changed only by the
global note indices that the two inserted notes shifted (checked on
`upload_framing` against `1c7486ee`); their texts are unchanged. The imports closure was rebuilt for the moved notes, and
the only change of the import surface is `LoadedConfiguration` in
`instance_lifecycle`, for `_start_passes`'s signature. The `start_instance`
notes also no longer name `StartDiagnostic`, which stays rejected: a step's
stopped answer is told by the union's `result` field.

## 2026-11-25: two A17 witness helpers, from the fixture report

The outside implementer's fixture (Factory line, `agent/registry-semantic-runtime`,
`4551451a`, `tests/FIXTURE_REPORT.md`) ran every witness. Two A17 failures
were the witnesses' own:

- `test_listener_failure_serves_nothing_keeps_store`: over an existing
  store, the loop held each endpoint with the test's own socket and then
  asked whether the owner's endpoint accepts. With the owner's endpoint
  taken, the test's socket accepted. The check now asks the endpoint the
  test did not take.
- `_accepts`: `connect` to port 65536 raises `OverflowError`, not `OSError`,
  so `test_service_address_with_tokens_and_wellformed` failed in its
  helper. The helper now answers false for it, as it already did for
  `getaddrinfo`.

No assertion about Registry changed. `review/A17.md` names the M2 check
anew.

## 2026-11-25: the upload body reaches OwnerActionStep

The fixture report found every upload failing with `transaction_failed`:
the generated `OwnerActionStep.run` read `self.body`, which nothing set.
The defect was the spec's. `OwnerActionStep.run`'s UPLOAD_IMPORT note
named "the body its OwnerRequestStep holds", but the step was built from a
`PreparedOwnerAction` alone, and that model has no body. Now
`OwnerActionStep.__init__` takes `body: UploadBody | None` and keeps it,
`OwnerRequestStep.run` hands its own body on, and the UPLOAD_IMPORT note
reads "the body the step holds". `UploadBody` is imported to annotate the
constructor. The `operations` packet was re-read and re-hashed.

## 2026-11-25: unknown service operation and the session cookie

Two more State 7 notes from the fixture report disagreed with what they
lower:

- `perform_service_operation` refused an operation name that is not a
  `ServiceOperation` member as `invalid_request` (`outside_closed_list`,
  stage 4). A09 rule 1 says "An operation no row names for the service is
  refused (rule 3)", and State 5 `serve_service_request` says it is refused
  at stage (1) as `not_permitted` (`outside_service_rights`). The note now
  says that. A request that cannot be read stays `invalid_request`. One
  phrase in State 5 still disagrees: the owner-action Errors aside (owner,
  2026-11-24) says the service API refuses an operation it does not know as
  `invalid_request`. It is left for the owner, and the owner's own rule
  there is unchanged.
- `_render_owner_page` wrote the cookie attributes "as they stand" right
  after the session id. The generated `Set-Cookie` had no separator before
  `Secure`. The note now spells out the value: name, `=`, session id,
  `; `, then the attributes constant as it stands. A13 and the constant are
  unchanged.

`operations` and `owner_interface` were re-read and re-hashed. The backup
location diagnostic that does not name `backup_dir` is a generation defect
and the spec is not changed for it: `probe_backup_location`'s RETURN_SHAPE
note already requires the diagnostic to name the item.

## 2026-11-25: owner form field names and the equal-ports diagnostic

Route B on `ebf2d6fe` (run `20261125_210728`) showed two more notes that
lower their state ambiguously:

- `_read_owner_request` filled "OwnerRequest's other fields and OwnerValues"
  from "the fields named by their path". The generated code counted the path
  from `OwnerRequest`, so `values.request_id`. The fixture counted it from
  `OwnerValues`, so `request_id`. State 6 (`60_contracts.md`, "an
  `OwnerRequest` or `OwnerValues` field by its name") decides for the
  fixture, and no name is shared by the two models. The SCHEMA_CONSTRAINT
  note now names both models' fields by their own name, with `values` adding
  nothing to the path. This one ambiguity caused about 90 of the 99 failures.
- `load_configuration` named "the failed item", and the code named both
  ports for the equal-ports check. A17 Required test 8 names the service
  API's address. The note now says `service_listen` alone.

Re-read and re-hashed: `configuration` and `owner_interface` for these
notes; `operations` for the State 5 text of `7c0f17b1`; `service_api` and
`instance_lifecycle`, whose packets show the changed neighbouring notes.

## 2026-11-25: every walk of the owner request follows the path rule

On `81f355dd` (run `20261125_212255`) the generated reader read the fields
by the new rule. It then checked what it read against the submitted fields
with a walk of its own from `OwnerRequest`'s root. That walk put `values`
into the path again, so every form was refused as unreadable. No note asks
for such a check; the generator added it. The SCHEMA_CONSTRAINT note now
says that every walk of an `OwnerRequest` by these paths, such a check
included, names its fields by the same rule. The note was prepared while the
neighbour re-ran Route B on the same spec, and it is exported only if the
defect returns. `owner_interface` was re-hashed.

## 2026-11-25: the target is read from the query for every method

On `873a48b5` (run `20261125_214201`) the reader took a POST's target from
its body, while the module's own forms put it in the action's query. About
55 checks failed. The generation microscope's chain-of-custody lens, run on
five generated `owner_interface` candidates from the runs, found no single
source of the target across them: one candidate reads the query, two read a
merged field map, and one reads the body for a POST. The note said "the
query parameter", and then "from the query for a GET and from the body for
a POST" for the other fields, so the generator applied that split to the
target too. The FIELD_ASSIGNMENT note now says the target is read from the
query for every method and never from a body. `owner_interface` was
re-hashed.

## 2026-11-25: target and csrf_value keep their constants' names

On `d2b6d56b` (run `20261125_215551`) the reader named `csrf_value` by its
own name. The fixture's `csrf` field went unread, and the form was refused
as carrying an unrecognised field. The author caused this. The
SCHEMA_CONSTRAINT note said "a field of OwnerRequest … by its own name
alone", which contradicts FIELD_ASSIGNMENT for `target` and `csrf_value`,
whose names come from `OWNER_TARGET_PARAMETER` and `OWNER_CSRF_FIELD`.
The own-name rule now excludes `action` (from the route), `target` and
`csrf_value`. Three samples in a row each broke a different part of the
reader, and each break was a gap or a contradiction in these two notes.
`owner_interface` was re-hashed.

## 2026-11-25: unknown field names and tuples of any length

On `7f4071bb` (run `20261125_220855`) the reader read POST correctly. Two
new failures came from this sample's own additions:

- It refused a request that carried any field it did not expect. A GET's
  `target` was one such field, so every read by target came back empty.
  VALIDATION_ERROR now says its causes are the only causes: a field no path
  names is left unread, and the target's query parameter never makes a
  request unreadable.
- It read `tuple[ImportPick, ...]` with two elements as a fixed pair, so the
  second element's type became `Ellipsis` and every import mapping failed
  (`ValueError` inside the transaction, answered `transaction_failed`;
  reproduced on a scratch copy of the run's code). SCHEMA_CONSTRAINT now
  says that every tuple of these models is of any length and all its
  elements are of the tuple's one item type.

Five samples in a row have each broken this one hand-written form reader in
a new place. State 6's naming rule exists only as prose in `60_contracts.md`,
which the generator does not see; the notes restate it. Making it a
structure the notes can reference is put to the owner.

## 2026-11-25: the import path, from run 20261125_222330

On `7f02a412` 88 checks passed. 14 failures were fixture stubs, and 9 were
on the import path. The author traced each one on a scratch copy of the
run's code, with every swallowed exception logged:

- **Empty tuple.** A form cannot carry an empty tuple: it has no position.
  `import_choices.customers` was therefore absent. "An absent field is
  none" made it `None`, and `OwnerValues` refused it, which emptied every
  import request. SCHEMA_CONSTRAINT: a tuple with no position given is the
  empty tuple, never None.
- **The step page had no form.** `_render_owner_page` listed a form for
  every answer except `ConfirmationStepAnswer`. The step page showed the
  inputs as text only, and a19 found no hostile value in any attribute. The
  page now has one form of the confirmed action that carries its
  confirmation value and inputs. The BEHAVIOR note already said what that
  form carries.
- **A closed import was answered as a missing value.** SHOW_CONFIRMATION
  asked `_confirmation_inputs` before mapping. Once the import closed and
  the kept file was dropped, it answered NoConfirmationInputs, which the
  code refused as a missing `import_choices`. The note now maps the picks
  first, so `import_closed` and `file_not_kept` come from the mapping.
- **Witness a06.** Its v1 pointer carried `version` as a JSON number.
  State 6 "The import file" says that versions are text of decimal digits,
  so the code's FILE_UNREADABLE was right. The witness now writes the
  version as text.
- **Fixture.** `owner_confirm` resent the step's original form without the
  step's `inputs.upload_number` and `file_digest`, which a browser submits
  as the step form's hidden fields (State 6). Every confirmed import was
  therefore bound elsewhere. Correcting this belongs to the implementer.

On the scratch copy, the first and fifth fixes alone brought these files
from 15 failures to 3. The other three are the step page, the order of
the closed import, and witness a06.

## 2026-11-25: a discriminated union is declared as Annotated

On `14c82418` (run `20261125_224840`) the import path reached confirmation.
The reader in this sample then lost `access_answer` (7 checks). The models
module declares a discriminated union as `Annotated[Union[...],
Field(discriminator=…)]`, and the reader recognised a union only by its
`Union` origin. SCHEMA_CONSTRAINT now says that the models module's union
is so declared and is unwrapped before its variant is chosen.
`owner_interface` was re-hashed. The four a16 confirmations still wait on
the fixture's `owner_confirm`.

## 2026-11-25: the owner form's fields become a table (owner's decision)

Six Route B samples of `owner_interface` each broke the form reader in a new
place: `values.` in a name, a check walking with `values.`, the target read
from a POST body, the CSRF field named by its own name, unknown names and
fixed-length tuples, and Annotated unions. State 6's naming rule existed only
as prose in `60_contracts.md`, which the generator never sees, and every note
that restated it was read differently. The owner decided on 2026-11-25 to
make it a structure:

- State 1 M29 `OwnerFormField`; State 6 `OwnerFormField(name, carrier,
  reads_as)` with the enumerations `OwnerFormCarrier` (request, values) and
  `FormValueKind` (text, integer, boolean, member);
- data provider `OWNER_FORM_FIELDS`, 44 rows: the three `OwnerRequest`
  fields a form carries and every leaf path of `OwnerValues`, a tuple's
  position written as `OWNER_FORM_POSITION_MARK` (`#`). The target and the
  CSRF value keep their own constants;
- State 3 (`data_provider` and `owner_interface`), State 5 (constants
  imported; the owner surface) and State 6 (`60_contracts.md`, the form
  paragraph) name the table;
- the reader's three notes and the renderer's addressing note reference the
  table instead of restating a rule. A union's variant is now chosen by
  `OwnerValues.model_validate` on its discriminator, so the Annotated
  sentence is gone.

`owner_interface` was re-hashed. The State 1, 3 and 5 rounds follow.

## 2026-11-26: the six findings left once the fixture was complete

On the deployed app of `e83d653b`, with the fixture complete (Factory
`aff05084`), 147 tests passed and 6 failed:

- **a09, service refusal order.** An owner action's name sent as a service
  operation, with inputs the service wire format does not declare, was
  refused `invalid_request` at stage (4). `_read_service_request` answered
  None for the whole body, so the operation was lost before the rights
  check. State 5 orders stage (1) first. Now `ServiceRequest.inputs` may be
  none: a readable envelope with unreadable inputs keeps its operation,
  and `perform_service_operation` refuses the inputs only after the token
  and the rights (State 6 model and wire-format paragraph; the reader's
  SCHEMA_CONSTRAINT and VALIDATION_ERROR notes; the operation's
  SECURITY_BOUNDARY note).
- **a13, the session on the page.** The sign-in page listed the answer's
  `session_id`. A13 rule 7 carries the identity in the cookie alone. The
  renderer's SECURITY_BOUNDARY note now forbids writing it into the page.
- **a15, witness.** Its control called `validate_project_reference` as
  Cabinet Kernel for a project the agent session did not hold. A10 refuses
  that, so the kernel's control is now `read_session_access`.
- **a18 ×3, SQLite's companion files.** The decrypted copy, opened for the
  check, left `-wal` and `-shm` files in the backup location. The
  `_run_backup` notes now remove both unencrypted copies together with
  their companion files, as `discard_new_store` already does for a new
  store.

Re-hashed: models, backups, operations, service_api, owner_interface.

## 2026-11-26: the CSRF field is read, from run 20261126_091939

Route B on spec 063010fd (Factory `agent/registry@3e7d4f1d`) blocked 98 of
114 checks: every owner POST was refused at stage 1 as `csrf_refused`. The
generated `_read_owner_request` read a form only by the rows of
`OWNER_FORM_FIELDS` and left `csrf_value` None. The prompt allowed it: the
FIELD_ASSIGNMENT note named the CSRF field by `OWNER_CSRF_FIELD`, but the
SCHEMA_CONSTRAINT note said the reader names no field "in any other way" and
the VALIDATION_ERROR note said a field no row names "MUST be left unread" —
and the CSRF field is in no row by the decision of 2026-11-25 above ("The
target and the CSRF value keep their own constants"). `_render_owner_page`
already wrote it as the exception ("but the target and the CSRF value").

- State 7: the three notes of `_read_owner_request` now except the field
  `OWNER_CSRF_FIELD` names, and the reader reads it from the query or the
  body as it reads the rows' fields. State 6 prose (`60_contracts.md`) says
  the same; State 5 already did. A13 and the models are unchanged.
- Imports: the scope's candidates re-read, none new; basis renewed.

`owner_interface` re-read on its new slice: one reading of the CSRF value
remains, no note lets it stay None when the form carries it, A13 rule 5's
refusal is still where it was. PASS. Re-hashed: owner_interface.

## 2026-11-26: the file part is read in delimiter-length pieces, from run 20261126_101151

Route B on spec 1cb1c0f4 (Factory `agent/registry@1a6ba1d8`) timed out its
aggregate check at 900 s on
`test_a19_data_not_code::test_import_file_size_limit_counted_over_received_bytes`:
five uploads of about 50 MiB. The reused `upload_framing` draft (`f78d959d`)
read the file part with `stream.read(1)`, about 53 s per upload before the
socket's own costs; the earlier draft (`8e010271`) asked for the delimiter's
length less the bytes it held, and the whole suite took 302 s. The note bound
only what is held, so both were legal. Owner, 2026-11-26: name the read size.

- State 7: `MultipartFileBody.read` calls `stream.read` only while it holds
  fewer bytes than the delimiter's length, each time asking for that length
  less the bytes held. The second clause came out of this re-read: asking
  for "the length less the bytes held" alone asks for zero bytes when the
  whole length is held, and the VALIDATION_ERROR note takes empty bytes
  before the delimiter for a stream that ended. The hold bound and A13 are
  unchanged; State 6 states only the bound.
- Imports: the scope re-read, `uses` still empty; basis renewed.

`upload_framing` re-read on its new slice: one read size, no zero-byte read,
the end of the stream still told from the delimiter. PASS. Re-hashed:
upload_framing.

## 2026-11-26: the reader's tuples come from the form table, from runs 27-29

Route B on spec 82396eb8: three samples of `owner_interface` in a row
(`a935ec97` twice, `803487a7`) failed the same clause of the
SCHEMA_CONSTRAINT note of `_read_owner_request` — "a tuple none of whose
positions is given being the empty tuple" — on a nested tuple. An import
form sends `import_choices` with `picks` only; `customers` came out `{}`,
`{}`, then left out, and `OwnerValues.model_validate` refused the form, which
reached the owner as `csrf_refused` (a16 x8, a14 x2) or a 500 (a19).
`OwnerValues` has no tuple of its own: the form's only tuples are
`import_choices.picks` and `import_choices.customers`, the parts before the
position mark in rows of `OWNER_FORM_FIELDS`. The last sample filled empty
tuples on the top level, where there are none. Owner, 2026-11-26: tie the
rule to the table.

- State 7: the clause now says the part of a row's name before
  `OWNER_FORM_POSITION_MARK` names a tuple at whatever depth, and when the
  model holding it is built because another of its fields is given, the
  tuple is `()` if none of its positions is given — never None, never left
  out. A model none of whose fields is given is still not built.
- Imports: the scope re-read, none new; basis renewed.

`owner_interface` re-read on its new slice: the VALIDATION_ERROR note still
refuses a gap inside a tuple's positions; the renderer writes tuples by the
same path rule. PASS. Re-hashed: owner_interface.

## 2026-11-26: ImportChoices' tuples default to the empty tuple, from run 20261126_153637

The fourth sample of `owner_interface` in a row (`4f28456f`, Route B on
30b90f96) failed the nested tuple again: its helper marked an existing empty
node but never created `import_choices.customers` when an import form sends
`picks` only, and `OwnerValues.model_validate` refused the form (7 of 114
checks). Samples 3 and 4 left the tuple out; `ImportChoices` declared both
tuples required. State 5 already decides that picks may be empty and that a
Customer value not yet given is no refusal. Owner, 2026-11-26: option 1.

- State 6: `ImportChoices.picks` and `.customers` are
  `tuple[…, ...] = ()` (SPEC_STANDARD §5, a default in the type; the
  models emitter writes it). Projected into `global_spec.json`.
- State 7: the SCHEMA_CONSTRAINT note of `_read_owner_request` lets a tuple
  with no position reach `model_validate` as `()` or not at all, never as
  None or a mapping (samples 1 and 2 passed `{}`, which the default does not
  cure and pydantic still refuses).
- Imports: `ImportChoices`, now named by the note, rejected for the reader
  (it neither constructs nor inspects it).

Re-read: `models` (the emitted class holds both defaults; `{'picks': [...]}`
validates with `customers=()`, `customers={}` is still refused);
`migration_import` (it checks picks and Customer values; empty is valid by
State 5, `no_picks` still refuses an import of nothing); `operations` (it
hands `import_choices` on, a None still refused as a missing value);
`owner_interface` (the new clause). PASS. Re-hashed: models,
migration_import, operations, owner_interface.

## 2026-11-26: one contract reads a model's fields (`model_fields`)

"Every generic model walk states its means (2026-11-25)" wrote the means of a
walk — `isinstance` against pydantic's base model class, the model's own
iteration for its fields, never `hasattr`, `getattr`, `setattr`, `vars`,
`__dict__` or `model_dump` — as prose into the notes of `_answer_class`
(`operations`), `_confirmation_binding_digest` (`owner_sessions`),
`_write_service_answer` (`service_api`) and `owner_interface`'s walker
(`_read_owner_request`, which `_render_owner_page` follows). Question round
State 7 round-01 flagged that prose as a SPEC_STANDARD §2 violation
(`owner_sessions`:T2, `operations`:T3, `service_api`:T3): an exact means that
is part of the contract is declared as a port or a contract of its own, not
hidden as pseudocode in a note. Owner, 2026-11-26: keep the substance of the
25.11 decision and move the means into one contract of a new module.

- **State 3.** `model_fields`, on the line of `clock`, `random_values`,
  `given_values`, `upload_framing`; it knows `models` alone and imports
  pydantic's base model class. It owns reading a model value's declared
  fields in declared order and telling a model from any other value, and
  nothing of what its callers do with them. It consumes A09 (rule 4, the
  answer's fields at any depth), A13 (rule 6, the confirmation's inputs in
  declared order) and A19 (rule 1, the values a page renders); it serves
  `service_api`'s wire format and `owner_interface`'s request reading, State 3
  decisions of 2026-11-17 and 2026-11-25, owning no rule of them. New fact
  "Reading a model's fields"; `30_trace.json` agrees.
- **State 4.** `capability:model_fields.model_items` in the steps that walk:
  `flow:service_reads_project` step 3 (the class),
  `flow:archive_and_erase_project` step 1, `flow:import_from_vps` step 3 and
  `flow:read_and_erase_audit` step 2 (the binding). No flow describes
  `service_api` writing an answer or `owner_interface` rendering a page field
  by field, so none names it there.
- **State 5.** `public_op:model_fields.model_items`, internal-only; callers
  `operations`, `owner_sessions`, `service_api`, `owner_interface`.
- **State 6.** `model_items(value: object) -> tuple[tuple[str, object], ...] | None`.
- **State 7.** `model_items` notes: declared fields in declared order, None
  for a non-model, a nested model answered as a value, never an undeclared
  field, and a `[FORBIDDEN_ACTION]` against the probes. The callers' notes
  now take a model's fields and tell a model only through `model_items` and
  keep the probe ban as `[FORBIDDEN_ACTION]` — except `_answer_class`, where
  the ban stays a clause of its `[BEHAVIOR]` note, since the State 7 gate
  refuses `[BEHAVIOR]` beside `[FORBIDDEN_ACTION]` in one scope
  (`behavior_prohibition_overlap`). `_write_service_answer` and
  `_read_owner_request` still tell an enumeration member by `isinstance`
  against the enum class: that is no model walk and is unchanged.
- **Imports.** `model_items` is a `calls` use of the five walker scopes;
  `model_fields` rejects its `models` edge (it names no model).

`PERSONAL_DATA_FIELDS` and A09 rule 4 are unchanged. Pending: question
rounds for the changed texts, State 8 assembly, the import table's
third-party lines, and a review of the `model_fields` packet.

## 2026-11-26: one contract opens a file without following a link (`_open_without_link`)

State 7's question round 01 found that three `backups` notes —
`probe_backup_location`, `_run_backup` and `_read_backup_record` — prescribed
the means as prose: "Linux's no-follow open flag of the os module, named
directly and never probed for" (backups T8, SPEC_STANDARD §2). That prose
was the repair of 2026-11-25 ("The no-follow flag was probed with
`hasattr`"). Its substance stays; its place moves, as for the model walk
above (owner, 2026-11-26).

- `backups` gains one internal contract,
  `_open_without_link(path: str, create: bool) -> int`: it opens a path for
  reading, or creates a new regular file exclusively, and a symbolic link at
  the path makes the open fail rather than be followed. Its
  `[FORBIDDEN_ACTION]` note forbids testing whether the platform offers such
  an open and falling back to one that follows links (A20 rule 6: Linux
  alone).
- The three callers open their files through `_open_without_link`; the
  flag is no longer described in their notes.

Only `backups` changed: no State 3 to 5 text, no public operation, no import
of another module (the new scope uses nothing; the three callers' scopes
were re-read and re-hashed).

## 2026-11-26: each text form is read in one place (`given_values`)

State 7 round-01 found grammars spelled character by character in notes
(SPEC_STANDARD §2, string micro-syntax): the instant in `_read_backup_record`
(backups T7) and `_build_mapping` (migration_import T14), the calendar date
in `_confirmation_inputs` and `OwnerActionStep.run` (operations T2), the
version's digits (migration_import T13), the floor area and the whole
numbers in `check_value_forms` (given_values T2), the listener's address in
`load_configuration` (configuration T1), and the closed set of Unicode
general categories in `check_request_id_form` (given_values T3). Owner,
2026-11-26: as for the model walk, a grammar is read in one place, by one
function of `given_values`, which already owns the forms of given values;
its note names the published format in words with the exact restrictions
the old prose made, and what it answers for anything else.

- **State 3.** `given_values` owns reading the text forms; four new
  candidate capabilities. `configuration`, `backups` and `operations` know
  `given_values`. Two constants join `data_provider`'s list (below and the
  digest entry).
- **State 4.** Named only where a step already describes the reading:
  `flow:start_instance` step 1 (the address), `flow:import_from_vps` step 2
  (instants and versions of malformed records), `flow:read_and_erase_audit`
  step 3 (the owner's date).
- **State 5.** `public_op:given_values.read_instant_text` (callers
  `migration_import`, `backups`), `read_date_text` (`operations`),
  `read_digits_text` (`migration_import`), `read_listen_address`
  (`configuration`), all internal-only; the Conventions paragraph names each
  caller's `module_internal[<caller>]["given_values"]` symbol; the constants
  table moves `LISTEN_PORT_MIN`/`MAX` from `configuration` to
  `given_values` and adds `REQUEST_ID_UNPRINTABLE_CATEGORIES` there.
- **State 6.** `read_instant_text(text: str) -> datetime | None` (UTC,
  to the microsecond), `read_date_text(text: str) -> date | None`,
  `read_digits_text(text: str) -> int | None`,
  `read_listen_address(text: str) -> ListenAddress | None`; and two internal
  functions, `_read_decimal_text(text: str) -> Decimal | None` and
  `_read_whole_number_text(text: str) -> int | None`, which only
  `check_value_forms` calls. They are internal because made public, eleven
  public functions of eleven trip the State 6 depth check
  (`module_surface_not_deep`), and no other module reads those forms:
  `projects._object_from_given` converts text `check_value_forms` already
  passed and keeps its note. `configuration._parse_listen_address` is gone;
  `read_listen_address` is its one reading. No new model.
- **Data.** `REQUEST_ID_UNPRINTABLE_CATEGORIES` = (`Cc`, `Cf`, `Cs`, `Co`,
  `Cn`): control, format, surrogate, private use and unassigned, as the note
  named them.
- **State 7.** New notes for the six readers; the callers' notes name them
  instead of the grammar. Every accepted and refused input is the one the
  old prose described: the instant is the internet date and time format
  with capital `T` and `Z`, a fraction of at most microseconds, ASCII
  digits and a real date and time; the date the extended calendar date
  form; the floor area the JSON number form with no sign and no exponent;
  the whole numbers that form with no fraction, no exponent and no minus
  before a lone zero; the version ASCII digits alone, leading zeros allowed;
  the address the URI authority's host and port with A17 rule 1's
  narrowing.
- **Imports.** New scopes for the six; `calls` rows in the callers' scopes,
  `reads` rows for the two constants; ten stale bases renewed after their
  uses were re-read; `configuration._parse_listen_address`'s scope removed.

Not moved, for the owner: `owner_interface`:T3, the form-path encoding of
`_read_owner_request` (parts joined by a full stop, a position as its index).
`OWNER_FORM_FIELDS` and `OWNER_FORM_POSITION_MARK` hold the names and the
position mark, but not the joining or the position's digits, and
`_render_owner_page` writes the same names, so a reader alone would not be
one place. Options: (a) a separator constant beside the mark and the
position stated as a whole number by `read_digits_text`; (b) a pair of
functions — read and write a form path — owned by `owner_interface` or
`given_values`; (c) the table's names as tuples of parts, the wire name a
derived value. Left as they were and not moved either: the
`[TEST_EVIDENCE]` and repeat-comparison notes that write a value's text
(`create_project`, `_run_backup`'s kept name, `_encrypt_backup`'s
`made_at`), which are writing forms, not grammars read.

## 2026-11-26: the owner-action audit subject stays in prose, pending a type

Owner, 2026-11-26 (operations T9): the audit subject's form per owner
action becomes a field `subject_kind` of `OwnerAuditAction`, filled per row
of `OWNER_AUDIT_ACTIONS`, typed by the enumeration of `AuditSubject`'s
kinds if `models` has one. It has none: the variants carry their kinds as
`Literal` discriminators (`project`, `customer`, `session_project`,
`import`, `none`). Nothing moved; the type is the owner's to choose: a new
enumeration `AuditSubjectKind` of those five values (State 1 and State 6
model closure), a `str` field closed by the five discriminator values, or a
`Literal` of the five.

## 2026-11-26: the digest algorithm is a constant (`DIGEST_ALGORITHM`)

State 7 round-01 (migration_import T18) found SHA-256 written inline in
`_file_digest`; `backups._key_digest` wrote it too. Owner, 2026-11-26: one
`data_provider` constant, `DIGEST_ALGORITHM` = `sha256` (Python's name for
it), which both read; each note keeps "its lowercase hexadecimal form" as
behaviour. `BACKUP_KEY_DIGEST_PREFIX` (`sha256:`) keeps its value. Not
read from it: `_encrypt_backup`'s HKDF-SHA256, a key derivation and no
digest of this kind, and `_confirmation_binding_digest`, which names no
algorithm. State 3 lists the constant; State 5's constants table adds it to
`migration_import` and `backups`; their two scopes read it.

## 2026-11-26: the form path is written and read in one place (`owner_interface` T3)

Owner, 2026-11-26, option (b) of the entry above: `owner_interface` gains
two internal functions, `_read_form_path` (`(text: str) ->
tuple[PathElement, ...]`) and `_write_form_path` (`(path:
tuple[PathElement, ...]) -> str`). `_read_owner_request` reads both a submitted field's name and a
row's name of `OWNER_FORM_FIELDS` through the reader, and
`_render_owner_page` writes every field name through the writer, so the
encoding has one statement in each direction. The full stop had no home
(`find_value_homes`: none) and becomes the `data_provider` constant
`OWNER_FORM_PATH_SEPARATOR` (`.`), as in `be3da67e`: State 3's
`data_provider` list and State 5's constants table only. The position is
read as ASCII decimal digits in `_read_form_path`'s own note, not through
`given_values.read_digits_text`: `owner_interface` does not know
`given_values` in State 3, and this change adds no State 3 text. A path is
`tuple[PathElement, ...]`, a name or a position in each element, the
existing model of a refusal's path: the Factory's spec check refuses an
untagged union such as `tuple[str | int, ...]` (`forbidden_type_form`), and
no model was added. Behaviour is unchanged: the names on the wire and the
positions from zero are those of before.

## 2026-11-26: `subject_kind` — a `Literal` refused, an enumeration applied (`operations` T9)

Owner, 2026-11-26, option (c) of the entry above: a field `subject_kind`
of `OwnerAuditAction` typed `Literal['project', 'customer',
'session_project', 'import', 'none']`. Applied in the working tree, it was
refused by the Factory's spec check (`deterministic_boundary_ir_invalid`):
a field of a `data_provider` table's row model must be `bool`, `int`,
`str`, a declared enumeration or a declared enumeration or None, so the
emitter cannot write a `Literal` row field. Nothing moved; the prose
mapping in `OwnerActionStep.run` stands. Left for the owner: option (a), a
new enumeration of the five kinds (State 1 and State 6 model closure), or
option (b), a `str` field closed by the five discriminator values.

Owner, 2026-11-26, option (a), applied: `models` gains the enumeration
`AuditSubjectKind` (`project`, `customer`, `session_project`, `import`,
`none`), exactly the `subject_kind` discriminators of `AuditSubject`'s five
variants (M15–M19), declared in State 1 as the audit subject kind
vocabulary and in State 6's domain model closure beside `AuditOutcome`.
`OwnerAuditAction` gains `subject_kind: AuditSubjectKind` (State 1 M28's
facts; State 3's `data_provider` passage names the field and the
enumeration among the table's, as for `OwnerFormCarrier`), and each row of
`OWNER_AUDIT_ACTIONS` carries the kind the prose gave: `project` for the
project actions and both erasure kinds, `customer` for the customer actions
and all four marks, `session_project` for `answer_access_request`,
`grant_project` and `revoke_project`, `import` for `confirm_import`, `none`
for `erase_audit_entries`. `OwnerActionStep.run`'s `[BEHAVIOR]` note takes
the subject's form from the `subject_kind` of the row `_audit_action_of`
matches, naming each member of `= models.AuditSubjectKind`; what each form
carries is unchanged. Its scope reads `OWNER_AUDIT_ACTIONS`, inspects
`AuditSubjectKind`, rejects the weak `MappingSubject` (field name only) and
has its basis renewed. A14 rule 1 (one row per listed action, transition
and erasure kind) engaged: no row added or removed, the key unchanged. No
value or behaviour changed; State 2, 4 and 5 texts unchanged. State 7
round-01 `operations` T9 closed.

## 2026-11-26: a module that builds a path or a header imports its model

State 7 round-01 found six contradictions of one class: `projects` T9,
`artifact_pointers` T1, `migration_import` T7 (`RefusalFailure.path` and
`GivenFormValue.path` are `tuple[PathElement, ...]`, `PathElement` a model
of `name` and `position`), `service_api` T2 and `owner_interface` T6
(`HttpResponse.headers` is `tuple[HeaderField, ...]`), and `operations` T1
(a note named `SERVICE_RIGHTS`, which `operations` does not import).

The decision of 2026-11-25 ("`PathElement` never named in code", and the
`65_imports.json` rejections "literal tuples of field names") is revised by
the owner. It rested on pydantic: a model field typed `tuple[PathElement,
...]` would coerce a tuple of names or a dict into `PathElement` values,
so the code need never name the model. The Factory's generation prompt
says otherwise: its `IMPORTS` are exhaustive, a model is constructed with
values of its declared field types, and a value of another type is not
substituted. A generator held to that prompt cannot build a path or a
header it may not import, so every reviewer of round-01 asked the same
question. The record bent to the coercion; the prompt does not.

Now every scope whose notes build a `RefusalFailure` or a
`GivenFormValue` with a non-empty path uses `PathElement` (`creates`):
`agent_sessions.request_project_access`; the four `artifact_pointers`
operations; `customers`' six operations and `_customer_input_failures`;
`migration_import.read_import_mapping` and `_build_mapping`; `projects`'
ten operations and `_project_input_failures`. The scopes that already
used it (`agent_sessions`, `audit_log`, `operations`) keep it. Scopes whose
paths are empty, or which only copy or read a path (`check_value_forms`,
`_write_service_answer`), keep their rejection, the last now with a reason
true of the model. `owner_interface`'s `_read_form_path` and
`_render_owner_page` build form paths of `PathElement` (entry above) and
use it too. `HeaderField` is
`creates` in `service_api._write_service_answer` and
`owner_interface._render_owner_page`, beside
`instance_lifecycle.start_instance`; `serve_service_request` only reads
header fields and keeps its rejection. `operations` does not read
`SERVICE_RIGHTS`: its one note naming it was a test clause, which now
names `service_may_call`, the function `perform_service_operation`
calls. No State 3 or State 5 text names these imports: State 3's round is
given SPEC_STANDARD §7, and the imports are State 6's to record.

## 2026-11-27: the whole-module probe — ten values get a home, four notes state what they rely on

A State 7 probe of every generated module (`design_questions.py ask --probe`,
which asks closed modules too) raised blocking topics in text no round had
reopened. Values the notes wrote in prose became data_provider constants,
each with the value the notes already wrote: `CUSTOMER_VALUE_FAILURE_KINDS`
(customers' values-stage order, apart from `PROJECT_VALUE_FAILURE_KINDS`,
since the two agree only by chance), `POINTER_VERSION_FIRST`,
`BACKUP_NONCE_BYTES`, `BACKUP_KEY_BYTES`, `BACKUP_KEY_DERIVATION_HASH`,
`PROJECT_STATUS_CONFIRMATIONS` and `OWNER_NAVIGATION_ACTIONS`. Three
correspondences first kept as derivations became constants on State 7
round-05, since the standard counts "one member gives one value, the rest
another" as a table: `FORM_FIELD_REFUSAL_KINDS` (a form field's refusal
kind), `IMPORT_FORM_FIELD_MAPPING_FIELDS` (the mapping field of an import
value's form failure) and `IMPORT_CHOICE_FAILURE_KINDS` (refused import
choices, `outside_closed_list` first, which is not `RefusalKind`'s
declaration order). `perform_service_operation` no longer restates that only
Cabinet Kernel has agent authority: that rule is `service_may_call`'s, and
the operations test checks only that the principal follows the answer. The backup tag length is not a value the code
passes; a rest too short for a tag fails authentication.

Four notes now state what they relied on without saying it: a Customer that
is not erased always holds its name, kind, revision and instants (State 1
M04), so `read_billing_data`, `list_customers` and `_customer_view` copy them
into fields that exclude None; a
backup's record line is readable without its key on purpose (A18 rule 1), so
the test's no-key claim covers the snapshot only; and `confirm_import`
refuses an `ExportRefused` with `MAPPING_NOT_CLEAN`, a branch the kept
content never reaches but the typed answer must handle. The backups prompt
lists `RegistryStore.__init__` under the module's own contracts although
the class is imported; that is the Factory's prompt assembly, not the spec.

## 2026-11-27: five correspondences over a closed list become typed tables (owner)

State 7 rounds 07–09 swung between two objections to the refusal-kind lookup
in `check_value_forms`: naming the two members it can give is an inline
allow-list (§2), and choosing "the member whose value the constant maps ...
to" names a member by its value (§15.3.1). Both were right about a
text-to-text map: the code has to turn a text into a member, and no wording
says that within the standard. The standard's own form is §15.2 ("a
correspondence over a taxonomy") and §6.10 version 2: a `record_tuple` whose
row names the members in enumeration columns, keyed by the member the row is
chosen by and, where every member has a row, `total`. By the owner's
decision of 2026-11-27 all five such maps became tables, the earlier two
included:

| constant | row model (State 1) | key | total |
|---|---|---|---|
| `FORM_FIELD_REFUSAL_KINDS` | `FormFieldRefusalKind` (M30) | `field` | yes |
| `PROJECT_STATUS_CONFIRMATIONS` | `ProjectStatusConfirmation` (M31) | `status` | yes |
| `IMPORT_FORM_FIELD_MAPPING_FIELDS` | `ImportFormFailureField` (M32) | `form_field` | no |
| `CUSTOMER_ELIGIBILITY_REFUSALS` | `CustomerEligibilityRefusal` (M33) | `eligibility` | no |
| `STORE_COMPANION_STEP_SUFFIXES` | `StoreCompanionStepSuffix` (M34) | `step` | no |

The values are unchanged. Notes read a row by its key field ("the kind of
the row ... whose field is that field"), as `REFUSAL_HTTP_STATUSES` is read;
no consumer names a row model, as none names `RefusalHttpStatus`. A member
added to `FormField` or `ProjectStatus` without its row now stops the
emitter instead of passing silently.

## 2026-11-27 — confirmed actions read their owner action from a table

`owner_interface._render_owner_page` (the confirmation step's form) and
`operations.OwnerRequestStep.run` (which owner actions take a confirmation)
matched a `ConfirmedAction` member to the `OwnerAction` member of equal value.
The whole-module probe named it a correspondence written in prose
(SPEC_STANDARD §2, §15.2). It is now `CONFIRMED_OWNER_ACTIONS`, a
`record_tuple` keyed by `confirm_action`, `total: true`, with row model
`ConfirmedOwnerAction` (identity value, in `60_model_closure_values.json`
under `contract_only`, no State 1 record). It was written by
`tools/design_enum_map.py apply` (PR #209) from the form its `preview` showed:
the four pairs `ARCHIVE_PROJECT`, `ERASE_PROJECT`, `CONFIRM_IMPORT`,
`ERASE_AUDIT_ENTRIES`, each to the owner action of the same name. A fifth
confirmed action now stops closure until its row is written. Both notes read
the row by `confirm_action`; `OwnerRequestStep.run` no longer imports
`ConfirmedAction` (it passes the row's value on without naming the type).

### Open: do M30–M34 belong in State 1?

The five tables made earlier today (`FORM_FIELD_REFUSAL_KINDS`,
`PROJECT_STATUS_CONFIRMATIONS`, `IMPORT_FORM_FIELD_MAPPING_FIELDS`,
`CUSTOMER_ELIGIBILITY_REFUSALS`, `STORE_COMPANION_STEP_SUFFIXES`) have their
row models recorded in State 1 as M30–M34 and declared in
`60_model_closure_domain.json`; `ConfirmedOwnerAction` has neither. The
question is to be decided per model by one criterion (owner, 2026-11-27):
which product rule needs this notion on its own? A model that exists only as
the row of a constant table argues for `contract_only`. The cost of the
repeated rounds a State 1 record causes does not by itself justify that
conclusion. Not decided in this change; M30–M34 are untouched.

Later on 2026-11-27 the owner decided the rule for Registry (not for the
standard): State 1's preamble now allows a row of a constant table to be
declared `contract_only` with no record of its own when its fields name facts
State 1 lists and the row has no product meaning of its own, naming where the
rule it serves is fixed. `ConfirmedOwnerAction` is declared so (A13 rule 6,
`ConfirmedAction`); no M35. M30–M34 keep their records until each is reviewed
on its own by the criterion above. This answers State 3 round-108's
contradiction between that preamble and the models module.

## 2026-11-27: Stage 8.1 re-read of all 23 modules after the State 7 work

The ledger's hashes were of the slices of 39ec1691 (2026-11-26). The State 7
work since (protocol literals and policy tables given one home, the
`given_values` readers, the five typed tables and `CONFIRMED_OWNER_ACTIONS`,
A13 Required test 13 and the State 1 clarification) changed every packet but
`store_persistence`'s, the line numbers alone in some. Each changed packet was
re-read against the review protocol on a word-level diff from its last
PASS packet: `clock`, `runtime_settings`, `audit_log`, `random_values` and
`instance_lifecycle` by the author; the other seventeen by four independent
readers, each module's whole packet with its diff.

One AMBIGUITY, `owner_interface`: `_read_form_path` reads a position with
`read_digits_text`, which allows leading zeros, so `picks.1` and `picks.01`
reach one path, while `_read_owner_request` made a request unreadable only
when it repeated a field's name as text: one generation could refuse the
request, another let one value overwrite the other. Repaired in 4a56e12e and
58d6dff4: the CSRF field given twice, or two fields taken as those of one
`OWNER_FORM_FIELDS` row at one path, make the request unreadable; unknown
fields and the target's query parameter still never do (State 7 round-13
found the first wording contradicting that; round-14 clear). The page's own
forms never write such names.

Every other module PASS. Each new constant's value equals the literal the
note held before; the tables marked total cover their key enumeration
(FormField 7, ProjectStatus 2, ConfirmedAction 4); the orders of the failure
kinds equal the State 5 Errors lists; A13 test 13 is located in
`operations` (`take_confirmation` before running a confirmed action),
`owner_sessions` (`presented_value` None refused) and `owner_interface` (an
omitted field read as None). Observations, none admitting two behaviours:
the State 5 Callers of `given_values.read_digits_text` name
`migration_import` alone, though `owner_interface._read_form_path` also calls
it; the `models` packet carries no State 1 source for `ConfirmedOwnerAction`,
since the slice builder takes no preamble text (State 1's clarification of
2026-11-27 is that source); no test note in `operations` names A13 test 13,
which the semantic test carries. Every module re-hashed on 58d6dff4.

## 2026-11-27: the confirmation binding's text is in `TEXT_ENCODING`

Route B on b4b5b9f9 (codex `gpt-5.6-sol`) generated every module; the linker
stopped on four `data_literal_leak` findings in `owner_sessions`: the
serialisation of `_confirmation_binding_digest` wrote `"utf-8"` inline, the
value of `TEXT_ENCODING`. Its note left the encoding open; since feef0c41 it
names the imported constant (State 7 round-15 clear). The `owner_sessions`
packet changed by that clause alone, `TEXT_ENCODING` already among its
dependencies; re-read and re-hashed, PASS.

## 2026-11-27: verification of the codex candidate on 7dc17d7f

Verification run 20261127_204749 blocked on eleven checks. A02 (two): the
test's `_names` read path elements as objects, while the wire writes each as
its name or position since 88e85d60; the helper reads the wire (27f2ccff).
A17 (one): `probe_backup_location` wrote "backup directory" for the item; the
note now names the `backup_dir` field of `= models.RuntimeSettings`, imported
by the scope (9ade56ac; State 7 rounds 16-18 found a value without a home,
then the model named but not imported; round-19 clear). A18 (eight): the
line's fixture read `backups._run_going`, which the spec does not name; it
now waits through the `_run_backup` seam alone (code_factory 0d54864d). The
`backups` packet changed by the note clause and the `RuntimeSettings`
dependency; re-read and re-hashed, PASS.

## 2026-11-27: the backup key's HKDF hash

Route B on c3e9c613 (codex) stopped at the linker: `backups` mapped the
`BACKUP_KEY_DERIVATION_HASH` constant to a hash through a table of names
written in the code, `"sha256"` among them. The note said only "the hash the
constant names"; the generator never sees the constant's value and reflection
is banned, so it had no admissible way to choose. State 7 rounds 20-24 ruled
out a lookup by name, a hand-made HKDF on `hmac` (not a declared import, and
the steps are implementation) and a class the generator must guess. Since
7c9a4d9a the note names the imported `SHA256` constructor
(`from cryptography.hazmat.primitives.hashes import SHA256` replaces the
`hashes` module in the third-party imports), and a wiring-fault clause raises
`ValueError` when its name is not the constant's (round-25 clear). The
derivation is HKDF-SHA256 as in every generation so far. The `backups` packet
changed by those clauses; the other changed packets by note numbering alone;
all re-hashed, PASS.

## 2026-11-27: an answer is written with its body's length

The first runtime smoke (verify 20261127_225829) started Registry as a managed
service: both listeners came up, and every answer was written with no
`Content-Length` while the connection stayed open, so a client that reads a
body to its end (urllib) waited until its own timeout (RFC 9112 section 6.3).
`start_instance` said only that the answer is written back unchanged; since
e4816570 its header fields, unchanged, are followed by the
`CONTENT_LENGTH_HEADER` field the listener alone writes (State 7 round-26
found "unchanged" and "added" contradicting; round-27 clear). The
`instance_lifecycle` packet changed by that clause and the constant;
re-read and re-hashed, PASS.

## 2026-11-28: the owner signs in from the first page

The generated owner page offered sign-in as a link carrying an empty
credential (`_action_control` chose a link for every row that is not a
change, and the sign-in row is a `POST` that carries no CSRF value), so no
browser could sign in, while the server accepted the same credential posted
as a form. The notes of `_render_owner_page` already asked for the sign-in
form; no test evidence checked it. Since e2f95107 and 8904a875 a
`[TEST_EVIDENCE]` note asks a test to submit the sign-in form of the
`UNAUTHENTICATED` page through `serve_owner_request` (State 7 round-29 found
the code read from `RefusedAnswer` itself, not its refusal; round-30 clear).
The `owner_interface` packet changed by that note; re-read, PASS. The
`upload_framing` and `operations` packets changed by note numbering alone;
re-hashed, PASS.

## 2026-11-28: each action's control is a table; the cookie's attributes follow a separator

Route B's candidate on 84aa3c7d left two choices open in the notes, and the
generator took the wrong side of each: it chose a link or a form by
`is_change`, which tells only whether the CSRF value is carried, so sign-in
became a link; and it appended `OWNER_SESSION_COOKIE_ATTRIBUTES`, then one
string with no leading separator, "as it stands" to the session id. Both are
now structure. `OWNER_ACTION_CONTROLS` (row `OwnerActionControl`, total over
`OwnerAction`) names each action's control, of `OwnerControlKind` `link` or
`form`; `OWNER_SESSION_COOKIE_ATTRIBUTES` is a tuple of the same four
attributes and `OWNER_SET_COOKIE_ATTRIBUTE_SEPARATOR` precedes each
(5485d6e3, dd97994c). The question rounds found the States 3, 4 and 5 texts
promising the CSRF value in every form of a signed-in page, which a read's
GET form cannot carry without putting it in a URL (A13 rule 7); narrowed to
a change's form (2d195fc3 and after), as the State 7 note said. State 7
round-31 found the per-answer note still naming each control's kind in
prose; it now names the control alone (52b1e054; round-32 clear).

Every packet but `runtime_settings`' changed; re-read on a diff from its
packet of 5f16ef46. Fifteen changed by line numbers alone. `clock`,
`configuration`, `operations`, `owner_sessions` and `random_values` carry the
owner session flow, whose boundary and steps now say a read's GET form
carries no CSRF value: PASS. `models` adds `OwnerControlKind` and
`OwnerActionControl`; `data_provider` the table, the separator and the
attributes tuple: PASS, the table total over all 32 actions, a form for
every `POST` action and for `show_import_mapping`, a link for every other
read. `owner_interface` changes in four notes, its State 3 and 4 texts and
its imports: PASS; every kind the per-answer note named before equals its
row in the table, and State 7 round-32's three readers raised no topic.
Every module re-hashed on d72f2d53.

## 2026-11-28: migration_import keeps each instant as read_instant_text answers it

Route B on accepted spec `aec8ceb8` rejected two `migration_import`
candidates on `model_field_type_mismatch`, each where the candidate converted
an instant to UTC again in branches the linker could not follow (the first
closed in the Factory by code-factory #280). `_build_mapping`'s
DETERMINISM_OR_ORDERING note ended "MUST convert every instant it answers to
a timezone-aware UTC datetime", although `read_instant_text` already answers
one; every candidate did that note literally. The clause is gone and a
FIELD_PROJECTION note keeps each instant as `read_instant_text` answers it,
with its reason; `confirm_import`'s FIELD_PROJECTION gives the same reason
(84b8c1a9, d3458310; State 7 round-33 found the clause, round-34 clear). The
standard closes L16 only for the clock's representation (spec-workbench
KG-004, #215).

The `migration_import` packet changed in three notes: re-read, PASS; each
instant reaches the mapping and the written records as `read_instant_text`
answers it, and no other note of the module converts one. Eight packets
(`upload_framing`, `customers`, `projects`, `agent_sessions`, `operations`,
`service_api`, `owner_interface`, `instance_lifecycle`) changed by the
assembled notes' global index alone, equal with it set aside: re-hashed,
PASS. Every module re-hashed on 52b51978.

## 2026-11-28: drop_uploaded_files runs inside the import lock its caller holds

Route B on accepted spec `97cdb1c2` generated, built and deployed; at verify
every accepted import timed out (A14, A16 and A19 checks): the host's stack
showed `admit_owner_request` holding the import lock for the `confirm_import`
request and `drop_uploaded_files`, called from `OwnerRequestStep.run` inside
that hold, taking the same lock again. State 5 already gives the lock to the
caller (`drop_uploaded_files` Inputs: "The import lock, held by the accepted
import's request"), and `OwnerRequestStep.run`'s note owns the call under
it; `drop_uploaded_files`' own notes said nothing of locks, and beside
`end_expired_sessions`, which takes the import lock, the new candidate took
it too (the accepted code of 27.11 did not). Its ORCHESTRATION note now says
it makes its change under the session-table lock alone, with the reason
(e031cd7a, 6c28c527; State 7 round-35 found the first wording putting the
caller's obligation on the callee, round-36 clear).

The `owner_sessions` packet changed by that note: re-read, PASS; the note
names only the callee's own lock and agrees with State 5's Inputs and the
caller's note. Eleven packets changed by the assembled notes' global index
alone, equal with it set aside: re-hashed, PASS. Every module re-hashed on
e2a65248.

## 2026-11-28: the sign-in page shows no secret; every form reads back into its values

Route B on accepted spec `aa8c5a9b` left two owner checks failing, both in
`owner_interface`. The generation microscope sampled the module five times
with repair off: all five passed the gate, one passed the 36 owner tests of
A11, A13, A16 and A19 run against each candidate. Four rendered a
`SignedInAnswer` with its `session_id` and `csrf_value` among its fields,
RETURN_SHAPE saying "the answer rendered as itself"; the candidates built each
action's form in three ways (every `OWNER_FORM_FIELDS` row with guessed values,
a literal table of their own, a match by field name), two losing the
positions of `import_choices` on the way out or back in.

RETURN_SHAPE now says a `SignedInAnswer` is rendered without those two
fields, the session id written in the cookie alone and the CSRF value only
as the value of the CSRF field of the page's forms; the BEHAVIOR note of
forms says every form holds the field of each field of the values it
carries, every tuple position and nested field included, and no other, so
that `_read_owner_request` reads it back into those values (9d1a6a39,
ec0d549f; State 7 round-37 found the first wording denying the CSRF field,
round-38 clear).

The `owner_interface` packet changed by these notes: re-read, PASS; the
secret clause agrees with A13 rule 7 and with the cookie clause of the same
note, and the round-trip clause with `_read_owner_request`'s reading of
paths and positions. No other packet changed.

## 2026-11-28: a confirmation step's inputs name their fields as the owner's form does

Route B on accepted spec `5f459d50` passed A13 and failed A19 alone: the
import confirmation step's form lacked `import_choices.picks.N.*`, the
candidate writing the step's inputs under `inputs.*`, a path no
`OWNER_FORM_FIELDS` row names. `ImportInputs.choices` and
`AuditErasureInputs.erased_before` were named in the State 6 draft of
2026-11-16 independently of `OwnerValues`, with no decision behind either
name; the correspondence lived only in the prose of
`operations._confirmation_inputs`, which `owner_interface` does not see, and
every sampled candidate guessed its inverse. The two fields are now
`import_choices` and `erase_before` (type `date` kept); the form's names and
`AuditEntry.erased_before` are unchanged. `_render_owner_page`'s note says
each field of the step's inputs but `input_kind` is the same-named field of
`OwnerValues`, a date in the ISO extended calendar date form (c7c29f3c;
State 7 round-39 clear on five units). Record construction (§6.13) was
weighed: `owner_interface` builds `OwnerValues` itself, which §6.13 forbids
to a consumer of a builder of that target, and its closed conversions have
no date to text.

Packets changed: `models` and `operations` by the two field names alone,
re-read, PASS (`_confirmation_inputs` already reads `import_choices` and
`erase_before` from the values); `owner_interface` by the names and the
note, re-read, PASS. No other packet changed.

## 2026-11-29: an owner action's form holds the fields OWNER_ACTION_FIELDS names

The release of 9cb7ef1d (OTK 20261129_104335 PASS) offered the owner no field
to give but the sign-in credential and a room's name: `_render_owner_page`'s
notes said which controls a page offers and that a form carries what it
renders, and nothing said which fields of `OwnerValues` an action's form holds
or who gives each, so the candidate carried every value it wrote and offered
none. M35 `OwnerActionField` and the data provider's `OWNER_ACTION_FIELDS`
(68 rows keyed by action and field, equal to the pairs the owner operations'
orchestration notes read, plus the sign-in credential) now say it, with
`OwnerFormSource` (owner, page) (b35162a9, 14da0bd8, 8b0a9916, e6429457);
`_render_owner_page` writes each control's fields by the table, an owner's
field as one the owner types or picks and a page's as one it does not change,
takes a shown value by a FIELD_PROJECTION note (the ProjectCard and its
object_facts, the CustomerDetail, the mapping's project or customer at the
field's position), offers the import's take-all, take-one and drop-a-pick
controls so a tuple never has a gap, and a TEST_EVIDENCE note walks Customer,
project, correction and a two-project import through the pages (975aa157).
Rounds closed: State 1 r77, 2 r153, 3 r114, 4 r87, 5 r88, 7 r41 (no topic).

Packets changed: `models` by OwnerFormSource and OwnerActionField, emitted by
the models producer, re-read, PASS; `data_provider` by OWNER_ACTION_FIELDS,
emitted, re-read, PASS; `owner_interface` by the table, the enum and the
notes, re-read, PASS: every name the notes use is in its packet
(OWNER_ACTION_FIELDS, OwnerFormSource, FormValueKind, CONFIRMED_OWNER_ACTIONS,
ProjectCard.object_facts, Object.floor_area_m2, CustomerDetail,
ImportMappingAnswer), the row model reaching it through data_provider's
dependency as OwnerActionControl's does. Twelve packets — upload_framing,
store_persistence, store, audit_log, owner_sessions, customers, projects,
artifact_pointers, agent_sessions, migration_import, operations,
instance_lifecycle — differ from their slices of 404ad825 by State 1 line
numbers and assembled note indices alone, compared field by field; re-hashed.

## 2026-11-29: owner_interface's walk-through test names a customer

Route B on accepted spec 28935381 rejected the owner_interface candidate
(`answer` annotated `object`), and the Factory's generation microscope found
the module's prompt naming `models.Customer`, which its import surface does
not carry: the TEST_EVIDENCE note of 975aa157 said "records a Customer". The
note now says "a customer" (d0973095; State 7 round-42 clear). Packet changed:
`owner_interface` by those three words, re-read, PASS. No other packet changed.

## 2026-11-29: a whole number may be negative; a confirmation step's form carries its inputs

Verification 20261129_144852 of Route B on accepted spec 5a84caff failed two
witnesses. A02: the regenerated `given_values` read "no minus sign before a
lone zero" as no minus sign at all and refused floor -1; the note now states
the integer form once, a negative integer included. A19: the import's
confirmation step form held no pick, empty upload number and file digest and
no confirmation value; `_render_owner_page`'s field note now names a step's
page field as the step's inputs at its path through model_items and writes the
request's own fields (CSRF value, stated revision or access version,
confirmation value) beside the rows' (917dba60, 00b63ec9; State 7 round-43
clear on given_values, round-44 clear on owner_interface).

Packets changed: `given_values` by that note, re-read, PASS;
`owner_interface` by its field note, re-read, PASS. No other packet changed.

## 2026-11-29: owner_form_fields, emitted; owner_interface takes its forms' fields from it

Ten samples of owner_interface walked the owner form's field paths right three
times (experiments/registry/owner_forms_microscope_20261129); notes that
described the walk moved the guessing to its neighbours (a step's date, the
request id). The walk is now emitted: Code Factory's field_projection emitter
(code-factory #286) lowers 70_field_projection_closure.json into the module
owner_form_fields, one function from an action and the values and request a
form carries to the form's fields, each with its text and who gives it
(OWNER_ACTION_FIELDS over OWNER_FORM_FIELDS' paths, positions written in).
The Workbench places it after model_fields (spec-workbench #219, #220).
owner_interface's field note now writes the fields owner_form_fields answers
and its FIELD_PROJECTION note names the values a control carries.

Packets: `owner_form_fields` new, emitted, read, PASS (one contract, no note;
its imports are the IR's: data_provider's two tables and two path constants,
model_fields' model_items); `models` by OwnerFormFieldValue, re-read, PASS;
`owner_interface` by its two field notes and its dependency, re-read, PASS.
Eleven packets — data_provider, given_values, upload_framing, audit_log,
owner_sessions, customers, projects, artifact_pointers, agent_sessions,
migration_import, operations — differ by the two flows that now name
owner_form_fields, their obligations unchanged; the rest by State 3 line
numbers alone; re-hashed.

## 2026-11-29: after the rounds on owner_form_fields

State 3 round-115/116, State 5 round-89/90/91 and State 7 round-45/46/47 made
owner_form_fields' State 3 and State 5 texts precise (it owns the walk; absent
values, combinations of positions, a whole-call fault), took
OWNER_ACTION_FIELDS out of owner_interface's knowledge, added the row
(show_confirmation, confirm_action, page) and had a confirmation step's
control write its own action's fields, then its confirmed action's. Packets
re-read: owner_interface (two clauses of its field and test notes), PASS;
owner_form_fields and data_provider (one row), PASS; the others by evidence
text alone, re-hashed.

## 2026-11-29: a confirmation step's inputs as they are

Route B 20261129_185706 failed A14/A15/A18: owner_interface built an
OwnerValues from a ConfirmationStepAnswer's inputs, which refused the
erase_before date. The FIELD_PROJECTION note of _render_owner_page now says the
inputs reach owner_form_fields as they are, never built into or checked as an
OwnerValues nor turned into text first. State 7 round-48 clear. Packet
re-read: owner_interface, one clause, PASS.

## 2026-11-29: the grant control's values

Route B 20261129_212036 failed A11/A12/A14: the access page of a session with a
pending request built GrantAnswer(project_id=None) and crashed. The
FIELD_PROJECTION note of _render_owner_page now names the grant control's
values: a GrantAnswer with empty project_id and make_active false, for the
owner to give; owner_interface creates GrantAnswer (65_imports). Rounds 49
(imports) and 50 clear. Packet re-read: owner_interface, one clause, PASS.

## 2026-11-29: owner_form_values reads the owner's forms

Route B 20261129_214309 failed 105 checks: the generated _read_owner_request
took every given request field as a repeat and refused every sign-in. The
form's reading moved to owner_form_values, emitted by the Factory's
form_reading emitter (code-factory #287, spec-workbench #228) from
70_form_reading_closure.json; _read_owner_request decodes the body or query
and hands the fields to it. Rounds: State 3 117–121, State 4 89–91, State 5
92–93, State 7 51. Packets re-read: owner_interface (request notes, Knows),
given_values (read_digits_text callers), models (FormPair, OwnerFormRequest,
OwnerFormReading), PASS; the others re-hashed, their own text unchanged
(the module order line and two flows changed). owner_form_values is emitted
and has no packet, as owner_form_fields.

## 2026-11-30: the page states versions and confirmation values; a field holds its choices

The owner's browser walk of release 590b245c found every correction refused
as stale, archive and erasure stuck at their confirmation, and the erasure
pick offering the letters of "values" (HANDOFF_20261130.md). spec-workbench
#229 (c47ad3f0, d34d3985) and code-factory #289. Rounds: State 5 94–95
(T1 fixed by 5af37db2), State 7 54 (clear). Packets compared with the slices
of 80ebcde7, the last ledger state:

- models: OwnerFormFieldValue gains `choices: tuple[str, ...]`, the members
  of the enumeration a member field's path reaches, fixed at emission. PASS.
- data_provider: OWNER_ACTION_FIELDS gains 17 rows, all given by the page:
  `stated_version` for 13 actions and `confirmation_value` for the 4 of
  CONFIRMED_OWNER_ACTIONS; no row removed. PASS.
- owner_interface: the field note picks among true and false or among the
  field's choices, which owner_form_fields gives in their order, no longer
  among "the members of the field's enumeration". PASS.
- given_values, upload_framing, runtime_settings, configuration, store,
  audit_log, service_access: only the source line numbers of their slices
  moved; re-hashed, their own text unchanged.

## 2026-11-30: a page's forms state the version of what they act on

The browser walk of release f80dfa4d (OTK 20261130_123025) still found
every correction refused as stale and every confirmation refused as another
value: the field note handed owner_form_fields the page's own request, whose
stated_version and confirmation_value are empty on a GET of a card or a
step, so the page rows of #229 wrote empty text. 22790462 gives it the
version of what the control acts on (a ProjectCard's or CustomerDetail's
revision, a SessionAccess's access_version, a step's shown_version) and a
step's confirmation_value, None otherwise; this carries out A04, A12 and
the addressing note. State 7 round-55 clear. owner_interface re-read: PASS.

## 2026-11-30: the owner page from declared templates

The owner page is rendered by `owner_pages`, emitted from the templates of
`70_html_pages_closure.json` (python_html_pages_v1 v2, which also holds
every form and link against OWNER_ACTIONS, OWNER_ACTION_FIELDS,
OWNER_ACTION_CONTROLS, CONFIRMED_OWNER_ACTIONS and
OWNER_NAVIGATION_ACTIONS at emission); `owner_form_fields`,
`_read_form_path`, `_write_form_path`, M31 and PROJECT_STATUS_CONFIRMATIONS
left the design (HANDOFF_20261130_PAGES.md). Packets compared with the
slices of 6238b9ff:

- owner_interface: its notes now give the page's body to render_owner_page
  and keep the policy header, the cookie and the status; re-read, PASS.
- models: M36 PageLabel added, M31 ProjectStatusConfirmation and
  OwnerFormFieldValue gone; re-read, PASS.
- data_provider: the sixteen label tables added, PROJECT_STATUS_CONFIRMATIONS
  gone; re-read, PASS.
- every other module: the decision texts it is shown (A13 rule 6 names its
  actions by address; A19 shows labelled values by their labels) and the
  flows naming owner_pages changed, or only line numbers; its own text
  unchanged; re-hashed.
- owner_pages is emitted and has no packet, as owner_form_values.

## Known tooling limits met in the review

- **Union variants.** The review packet does not expand union variants
  (`OperationAnswer`, `ConfirmationInputs`, `CustomerView`, …) or show
  data-provider constant values. The Factory's own local spec does carry
  them: for `owner_interface` it holds 136 models, every answer variant
  included. Reviewers read them from `global_spec.json` and
  `70_data_provider_closure.json`.
- **Emitter edges.** As above: FA018 runs no emitter on emitter-written
  modules.
- **Factory checks the Workbench does not run.** Neither the State 7 gate
  nor `check_note_draft` runs the Factory validator's §15.3 check of
  upper-case names. No Workbench check compares a contract's stated
  dependency with `imports.third_party`.
- **Code evidence before OTK.** The imports closure reads the deploy's
  untracked `projects/<p>/app/`, and FA008 refuses the checkout while that
  directory is there. Before promotion, the two cannot both pass.
- **Microscope constants.** The chain-of-custody lens reports every
  imported data-provider constant (`OWNER_ACTIONS`, `OWNER_TARGET_PARAMETER`,
  …) as absent in 0/5 candidates. Every candidate imports and uses them, so
  the lens does not see constants read inside a function.

## 2026-11-30: security headers and the listener's own responses

Packets (`design_module_review.py --slice`) compared with the slices of
706d5fdf:

- data_provider: RESPONSE_SECURITY_HEADERS (four HeaderField rows) added;
  OWNER_CONTENT_SECURITY_POLICY is `script-src 'none'; frame-ancestors
  'none'`. Re-read from its packet, PASS; its emission is checked by Route B.
- service_api: a SECURITY_BOUNDARY note of _write_service_answer gives
  every answer and refusal the four header fields in order; the surface
  answers only what that function gives. Re-read, PASS.
- owner_interface: _render_owner_page, the one writer of every owner
  response, adds the four header fields in order beside the policy.
  Re-read, PASS.
- instance_lifecycle: the listener writes no response of its own; a raise
  of a surface (a wiring fault) closes the connection staged, with one line
  naming the surface and the exception's class. The line's words may vary;
  nothing reads them. Re-read, PASS.
- every other module: only the decision texts it is shown (A16, A19) or
  line and note indices changed; re-hashed.

## Owner-page HTTP representation, 2026-12-01

- `data_provider`: The release emits the single fixed HTML media type as a string constant.
- `owner_interface`: Every accepted or refused owner response declares its HTML media type exactly once. The unauthenticated page is covered before any session fixture sign-in.
- `store`: The packet carries the revised A19 text. Its store contract still binds data as query parameters.
- `migration_import`: The packet carries the revised A19 text. Uploaded data is parsed under the existing import contract.
- `instance_lifecycle`: The public API section moved by two lines. The listener writes the surface response headers.

## Single occurrence of security headers on both HTTP surfaces

- `data_provider`: The four configured security field names are distinct ignoring case and each has a fixed value.
- `store`: The revised A19 text changes HTTP output only. The store handles no response fields.
- `migration_import`: The revised A19 text changes HTTP output only. Imported values have no route to response field names.
- `service_api`: The response note covers both answers and refusals and guarantees one occurrence per case-insensitive field name. The witness rejects a conflicting second occurrence on the wire.
- `owner_interface`: The owner-page response uses exactly one of each security field and declares the UTF-8 HTML media type. Its wire-level witness rejects an identical repeated field.

## 2026-12-27: the fiscal-address release, all 26 modules

The ledger held 23 modules; `owner_form_values`, `model_fields` and
`owner_pages` are recorded for the first time. An independent reader, who
wrote none of the texts, read these three whole and every other module's
changes since 30619675, then re-read what the corrections changed
(aee071a7 to 20baddc8). No module is AMBIGUITY. State 7 round-61 covered the
17 modules whose notes changed or whose packets did; it closed with no
blocking topic.

- `owner_pages`, `owner_form_values`: emitted. The reader rendered 300 random
  answers of each of the 21 owner answer kinds and read every form back
  through the emitted reading; the one form that did not read back, a grant
  with no project id, is no longer sent by a browser (`required`). In these
  runs `model_items`, `read_digits_text` and `mint_identity` were stand-ins.
- `model_fields`: only the way the fields are found varies; recorded as PASS.
- The reader's findings on the texts and pages were taken into OR-09 and
  corrected in States 0, 1, 3, 5 and 6 before this record.

Left as they are, known:

- The import's accept step binds the file kept now, not the one the mapping in
  that browser tab showed; a mapping of no pick shows an empty list of errors;
  the upload page shows a project's status as the file writes it. The import
  is done (OR-09).
- `flow:import_from_vps` lists a missing tax-id answer, which the page cannot
  leave missing.
- State 0's OR-09 speaks of one grant form with a required project id; both
  forms of the page have it, and only the answer to a pending request was
  unreadable when empty.
- `60_contracts.md` explains a page without a CSRF value by the sign-in page
  alone; a session ended during its request is the other case (State 5).
- The packets of `owner_pages` and `owner_form_values` do not hold the models
  and tables their emitters read from the whole specification.

A duplicate, damaged copy of the section of 2026-11-30 on security headers was
removed; its whole text stands above.
