# Normative authoring sequence

This document defines the ordering contract for Spec Workbench authoring.
`authoring_sequence.json` is the machine-readable source of truth for orchestration;
this Markdown explains the same contract for people and agents.

`SPEC_STANDARD.md` remains normative for the serialized `global_spec.json` format.
The semantic meaning of each design state is the `purpose` of its phase in
`authoring_sequence.json`; what judgement the phase needs is its `questions`
(at most five); `SKILL.md` is only the entry page.

## One pipeline for every project

Project identity and project state are separate from orchestration:

```text
PROJECT_INDEX.json
  -> select logical project / canonical ref / path
  -> tools/authoring.py next <project>
  -> generic deterministic authoring gate
  -> project artifacts on the selected canonical ref
  -> tools/authoring.py next <project>
```

Project branches own project data and design artifacts. They must not own a forked
copy of the generic authoring sequence. MCP integrations must wrap the same
pipeline API used by the CLI rather than reimplementing routing.

## No warnings, no waivers

Every phase of the sequence stops on any finding that is not clean: the
fence (`tools/fence.py`) raises warnings and review
findings to stops with a hint, refuses closure-gap waivers, and adds the
`witness` and `flows` assembly checks. A phase that reports a stop is not
"ready with remarks"; it is not ready.

## Every transition closes its own rules

A phase may declare a `layer` block: the decisions it `owns`, the `checks` run
at its own handoff, and the obligations it `carries`, each to a receiving phase
with the check that confirms it there. After a phase's gate passes, the
sequencer runs its checks and every obligation carried to it
(`tools/transition.py --phase <id>`) and stops at that phase unless each is
`closed` or `carried`; `not_checked` — an input the check needs is missing — is
never a pass, and a `workbench_gap` (KNOWN_GAPS.md) stops too. The method is
`TRANSITION_PROTOCOL.md`. A check is added only for a rule of the standard; the
protocol moves existing rule checks to the layer that owns them rather than
adding one per way of going wrong.

## Canonical order

The generic sequence promoted to `main` is:

```text
State 0  Product frame
  -> State 1  Models
  -> State 2  Rules / decisions
  -> State 3  Module responsibilities and capabilities
  -> State 4  Reviewed end-to-end flows
  -> State 5  Public module operations
  -> pre-contract structured data closure
  -> State 6  Exact contracts and internal functions
  -> deterministic record_construction_backend/v1 closure (when used)
  -> deterministic persistence_backend/v2 closure (when used)
  -> deterministic HTTP per-route closure (when used)
  -> deterministic HTTP global context closure
  -> deterministic http_router_backend/v1 assembly
  -> State 7  Notes
  -> behaviour checks closure (every function the Factory can call is decided)
  -> imports closure
  -> final specification assembly / validation (Stage 8)
  -> assembled module review (Stage 8.1)
  -> Factory admission and handoff (Stage 9)
  -> Factory Route B
```

The intermediate structured-data closure is **not State 6**. Existing artifacts
and schemas named `60_data_closure.json` / `spec_workbench_state6_data_*` are
retained for compatibility only; their numeric name does not redefine the
semantic state numbering of this sequence.

The behaviour checks closure (`tools/design_behavior_checks.py`) decides,
for every function the Factory can call from its contract alone, what the
Factory's required properties and determinism gate checks: `determinism` true
or false in `60_data_closure.json` (SPEC_STANDARD §14), or an exclusion in
`72_behavior_checks.json` with a closed reason: the state its answer depends
on, inputs the Factory cannot build, or a result that compares by identity
(an exception, a framework response or application object), which the
Factory's double run cannot compare. It runs after State 7 because a function's notes say what it
reads. Stage 8 assembly (`behavior`) and Stage 9 admission (`FA024`) recompute
it. It exists because Registry reached OTK with that gate checking nothing
(OTK 20261128_223258): the standard allows an empty section, and no link of
this sequence asked for the decision.

Likewise, `70_record_construction_closure.json`, `70_persistence_closure.json`, `70_router_closure.json`, and
`70_router_context.json` are workbench artifact names, not statements that any
of these closures are semantic State 7. State 7 remains Notes.

### The form of States 0 to 5

The tools read a state's items by their headings; a text without them is not
seen by any gate or question round. `authoring.py next` shows the form of the
phase, what is not decided in it (`Not here`), and the command of its round.
`tools/state_forms_examples/stateN.md` holds the forms: one small product that
passes every gate. The headings are written as they stand there, the text in
any language. A document of a state that holds no item, or a heading meant as
an item and not read as one, blocks the phase.

### State 0 — Product frame

```bash
python tools/design_state0.py examples/<case> --json
python tools/design_kernel_shadow.py <project> --graph state0
```

State 0 has a form gate and a manual acceptance. `design_state0.py` checks that
the frame is written as one: `00_product.md` under the heading
`# State 0 — <title>`; the sections `Product statement`, `Actors and trust
boundaries`, `Primary actions`, `Decisions` and `Open questions`; a table of
actions whose every row states an action, its observable output and its
failure; each decision under `### <ID> — …`; each open question under an
`OQ-nn` id, or `None`; and no code structure (Python, signatures, module
paths). A finding blocks the phase: a frame the gate refuses is one the
question rounds cannot see.

The gate does not judge what the frame says. That is the question round of
State 0 and then the owner: starting a State 1 source remains the explicit
transition out of State 0. The `state0` graph names the first open step:
`author_product_frame`, `questions.ask`, `dispose_topics`, or none.

It exists because PresuPro's frame stayed prose under another heading from
2026-12-09 to 2026-12-22: the index held no item, the round answered "no
State 0 document", and the boundary was argued operation by operation.

### State 1 — Models

Use:

```bash
python tools/design_index.py examples/<case> --list --state 1
python tools/design_lint.py examples/<case> --state 1
```

Structural edits should use `design_editor.py`, whose addresses come from the
same deterministic index.

### State 2 — Rules and accepted decisions

Use:

```bash
python tools/design_index.py examples/<case> --list --state 2
python tools/design_lint.py examples/<case> --state 2
```

Preview an instruction without running a model or changing a case:
`python tools/design_prompt.py render CASE --state 2 --role author`.
Roles: author, repair, reviewer, judge. Use `--json` for the writing inputs
(which include private sources). The repair preview requires an existing draft.
Reviewer and judge show the initial inline base instruction. Round-specific
units, topics, reopened history and provider file selections are bound at runtime.
The common scope comes from the phase. The ticket's top-level instruction
specializes the role and is covered by the ticket digest. Reissue outstanding
tickets on upgrade. Existing submitted receipts retain their input digest.

### A repair that reaches an earlier state

When a State 2 finding or an owner decision changes States 0 or 1, follow
[REPAIR_SCENARIO.md](REPAIR_SCENARIO.md): one kernel graph over States 0 to 2 and a
host that runs the isolated revisions and stops for the owner.

### The tests of State 2

What the tests of the accepted decisions have to show is planned beside this sequence, in a room with
a graph of its own: [TESTS_ROOM.md](TESTS_ROOM.md). It can start once State 2 is written in its form, and
returns what it finds in a decision to the author of State 2.

### Questions of a delegated State 2

`next` and the `state2` kernel graph name the same steps in the same order
([KERNEL_SHADOW_WORKBENCH.md](../../tools/KERNEL_SHADOW_WORKBENCH.md)):

| Action | What to do |
|---|---|
| `decision.route` | `python tools/decision_route.py CASE`: Haiku names the state that owns each pending question. `--preview` shows the input offline. |
| `decision.review` | `python tools/decision_route.py CASE --review`: Haiku judges, on States 0–2 and the declared sources, the questions routed to an earlier state or to none. `--review --preview` shows them. |
| `decision.hold` | The judge could not settle a question. Resolve its evidence in States 0–1 or a source, or bind the owner's decision. Nothing is reopened by it. |
| `owner.answer` | `python tools/decision_route.py CASE --owner` lists the questions. Write the owner's decisions in a source with the authority `owner`, then bind each question: `python tools/decision_answer.py CASE research-01:3 OR-79`. |

The first two ask a model through the Claude CLI: agree on each with the owner.
Neither `next` nor `advance` runs them. The questions are the indexed State 2
open questions, the owner questions of the latest research and those the judge
of the latest round gave to the owner. A round's other topics are the author's
and are closed by `design_questions.py dispose`.

Every step keeps its result for each question, beside the case:

- a classification holds while the question's own text does;
- a `current` or `defer` verdict holds as long; an `answered` one also needs
  its quotation to stand in an owner source; one that holds the chain is judged
  again when States 0–1 or a source change;
- an answer holds while neither the question nor the decision's text changed.
  An answered question is not classified or judged, so binding one before
  `decision.route` saves the call.

The tools check that a quotation or a decision exists, not that it settles the
question. `decision_answer.py` prints the passage and its section: read them. A
research recommendation is not a decision, and neither is a route. When a model's
answer is refused, the error names a private file with the raw response; remove
it after reading. Commit the three `decision-*-state2.json` files with the case.

The answers become an input of State 2, so the next step is `delegate.repair`,
and the ticket names the decisions of each question.

For projects with `state2_delegated` in `PROJECT_INDEX.json`, `next` and `advance`
return a delegation task before the first draft or a repair. Save the exact
`authoring.delegation` object as `ticket.json` outside the case. Give only that
object to a fresh worker without conversation history or repository access.
Save its full reply as `candidate.md` unchanged, then run

```bash
python tools/state2_delegation.py submit "$CASE" ticket.json candidate.md --worker "$WORKER_ID"
python tools/state2_delegation.py verify "$CASE"
```

Run `next` again. A revision is issued with
`python tools/state2_delegation.py issue "$CASE" --repair` once no question waits.
Restore any unrecorded edits before retrying. Receipts detect drift and record
worker IDs. The orchestrator is responsible for worker isolation.

For other projects, to develop one outcome from an existing accepted decision, open the form in
the author's current case checkout (replace A12 with its actual decision ID):

```bash
python tools/design_state2_form.py template "$CASE" A12 > /tmp/state2-form.json
python tools/design_state2_form.py preview "$CASE" /tmp/state2-form.json
python tools/design_state2_form.py apply "$CASE" /tmp/state2-form.json
```

Read the prefilled passage. Between template and preview choose a
`disposition`:

- `proposal` when the passage supports the outcome. Give a short `title`, quote
  the passage on one line (where the source wraps, join the lines with a
  space) and fill the outcome, the guarantee, the observation that demonstrates
  it, and its consequence. `apply` saves a draft in
  `proposals/state2/P-NNN.json`. **No specification file changes**: a draft is
  not a requirement, the index, the lint and the trace do not see it.
- `question` when the owner must choose between outcomes. `apply` records an
  indexed open question beside the decision.

After saving a proposal the form repeats the check in your own words: in the
situation you described, which result must each participant see? Describe what
can be checked, not how it is achieved. An answer that names a mechanism (a
lock, a queue, a retry) is saved all the same and is marked for the reviewer.

The reviewer reads and decides:

```bash
python tools/design_state2_form.py review "$CASE"            # every proposal and its status
python tools/design_state2_form.py review "$CASE" P-001      # the draft and what accepting would write
python tools/design_state2_form.py accept "$CASE" P-001 --reviewer NAME --reviewed TOKEN
python tools/design_state2_form.py reject "$CASE" P-001 --reviewer NAME --reason "what to change"
```

`review P-001` prints the exact `accept` command with its token. Only `accept`
puts the text into the specification, as the next accepted decision beside its
source, with the proposal and the reviewer named. The author sees a rejection
and its reason in `review "$CASE"`. Accepting is the reviewer's action: an
author does not run it on their own draft. When the case already has
`30_trace.json`, an accepted decision is unclaimed until State 3 gives it a
primary owner or a disposition, and the form says so.

The form checks the quote and the structure; whether the source supports the
outcome is the reviewer's judgement. The order of template, preview, apply and
return is the common one in `tools/AUTHORING_FORMS.md`.
Saving a card leaves the phase gates to the ordinary authoring sequence.

The State 2 lint includes the explicit security-review gate. Unresolved security
categories block State 3.

### State 3 — Module responsibilities

Use `design_stage3.py --lint`. State 3 produces stable `module:*` and
`capability:*` identities.

Before State 4, `design_trace.py --check` validates the explicit `30_trace.json`
transition: each accepted State 2 decision has exactly one primary State 3 owner
or an explicit non-runtime disposition. Ownership is never inferred from prose.

### State 4 — Reviewed flows

Use `design_stage4.py --lint`. When `40_flow_plan.json` exists, coverage and
`--next` are part of readiness so planned flows cannot disappear silently.

### State 5 — Public module operations

Use `design_stage5.py --lint`. When `50_api_plan.json` exists, coverage and
`--next` are part of readiness. State 5 freezes cross-boundary public operations
proven by reviewed State 4 flows.

## Required dependency chain for deterministic persistence assembly

For projects using `rules.persistence_backend` the dependency chain is:

```text
reviewed State 4 flow and accepted structured persistence facts
  -> State 5 owning public operations
  -> State 6 canonical repository/schema-function contracts and module ownership
  -> post-contract Persistence Closure
  -> deterministic persistence_backend/v2 handoff
  -> State 7 notes for only the remaining LLM-owned callables
  -> official deterministic Route B persistence emitter
```

The complete `persistence_backend/v2` is **not** a pre-contract data value.
Tables and accepted storage facts may originate from earlier structured design
evidence, but repository classes, schema functions, and methods must bind to
canonical State 6 contracts. Therefore the full backend IR is authored only
after State 6 and is carried by `70_persistence_closure.json` until final spec
assembly projects its exact `backend_ir` into `rules.persistence_backend`.

Absence of `70_persistence_closure.json` means deterministic SQLite persistence
was not selected and the ordinary generation path remains valid. Once the file
exists, it is an explicit opt-in: an open or invalid closure blocks progress and
must never be repaired by deleting the backend or silently falling back to LLM
generation. `persistence_backend/v2` is currently SQLite-only; a PostgreSQL
repository design does not opt into it merely because the project has persisted
models.

### Persistence invariants

1. Canonical Python signatures come only from State 6 contracts.
2. Persistence Closure never creates, infers, duplicates, or overrides a Python signature.
3. A deterministic repository class, its schema function, and its declared backend-owned methods must resolve to the same canonical State 6 module ownership.
4. `begin`, `commit`, `rollback`, and `close` remain outside deterministic persistence backend ownership.
5. One persistence module owns one repository class plus its schema function; partial class emission and companion delegation are forbidden.
6. An irregular repository remains wholly on the ordinary generation path; an enabled invalid backend never silently falls back.
7. Final persistence IR is the exact deterministic handoff from the closed authoring artifact; final assembly does not invent repository semantics.

## Required dependency chain for deterministic record construction

For projects using `rules.record_construction_backend`
([SPEC_STANDARD §6.13](SPEC_STANDARD.md#613-record_construction_backendv1))
the dependency chain is:

```text
State 1 models (targets and inputs)
  -> State 6 builder contracts, owned by the one builders module, determinism
  -> 70_record_construction_closure.json (backend_ir)
  -> tools/design_record_construction.py --coverage (RC001–RC015)
  -> State 7 notes name each builder as an imported symbol, no field prose
  -> Factory emitter python_record_builders_v1
```

The closure is checked at the State 6 handoff because everything it reads
belongs to State 1 and State 6; notes are not read. A construction defect — a
field the model does not declare, a field without a source, an input field
neither read nor dropped — stops the layer that made it, not Route B
(`model_constructor_unknown_field`, #147). `imports.module_internal` is
authored later by the imports closure: until `65_imports.json` exists the
import-edge findings (RC014) are carried, not blocking; from then on they
block, and admission (`FA023`, Factory validation at `FA005`) judges the
assembled specification.

Absence of the closure file means the case declares no builder. Once it
exists, an open or invalid closure blocks progress.

### Record construction invariants

1. A builder's signature comes only from `contracts`; the IR does not repeat it.
2. The builders module owns exactly the `constructions` keys; one module per project.
3. Every target field has one source from the closed ref set; every field of a
   model-typed input is read by a ref or dropped with a reason code.
4. There is no clock source: an instant is a builder parameter; the one wall
   reading of an operation stays with the calling operation (§6.8, §6.9).
5. A value behaviour computes (a sum, a branch, a lookup) is a parameter; its
   computation stays behaviour of the caller, in the caller's notes.
6. `determinism` of a builder is `false` exactly when it, or a builder it
   calls, has a `fresh_id`.

Notes for migrating an existing case (client-portal first): the prose policy
`rules.audit_entity_id_policy` ("canonical string form of the audited entity
identifier") is replaced by the `uuid_canonical_string` conversion on each
field it governed — one home; and a pure deterministic private helper used as
a source (`_normalize_staff_email`) becomes a public function of the policy
module that owns it, referenced by `call`.

## Required dependency chain for deterministic HTTP assembly

For projects using `rules.http_router_backend` the dependency chain is:

```text
reviewed State 4 flow
  -> State 5 owning public operation and exposure decision
  -> accepted structured data placement
  -> State 6 canonical operation + handler/wiring contracts
  -> contract-aware per-route Router Closure
  -> global wiring / principal / auth / error-policy closure
  -> deterministic http_router_backend/v1 assembly
  -> State 7 notes
  -> official deterministic Route B Factory emitter
```

### Invariants

1. Canonical Python signatures come only from `contracts` / State 6.
2. Router rows never create, infer, duplicate, or override canonical signatures.
3. Every externally exposed operation has exactly one canonical handler contract
   before its route row can be closed.
4. Legacy router code is evidence only; it cannot be the source of a new
   signature or a normative route by itself.
5. Pre-contract data closure may place already accepted config, persistence,
   project-policy rules, properties, or determinism facts, but it cannot consume
   the State 6 number, fabricate contract-dependent values, or contain the full
   contract-dependent `persistence_backend` IR.
6. Persistence Closure and per-route Router Closure are post-contract. Their rows
   may be designed only when the owning canonical contracts are stable enough to
   validate ownership, method/call identity, arity, and parameter paths.
7. Global Router context closure must declare every route auth policy, app-state
   binding, credential extractor, principal resolver and canonical exception
   mapping before final IR assembly.
8. Final `rules.http_router_backend` is assembled deterministically from closed
   authoring artifacts; the assembler does not make semantic decisions.
9. A deterministic backend present but invalid is a defect. Do not remove it or
   silently fall back to an LLM path.
10. Artifact filename prefixes are storage conventions, not semantic state
    authority. When a filename conflicts with this sequence, this sequence wins.
11. A case whose State 5 exposure names no external operation and that has no
    router artifact does not use `rules.http_router_backend`: the sequencer
    skips per-route Router Closure and router context. Do not add an empty
    `70_router_closure.json` to close them; once either router artifact exists,
    both phases apply as usual.

## Deterministic authoring entrypoint

Post-State-5 agents should ask the sequencer what comes next instead of choosing
between State 6 and deterministic backend closures from filenames:

```bash
python tools/design_authoring_next.py examples/<case> --json
```

The sequencer is the ordering gate. It routes to:

- `design_stage6_data.py` when pre-contract structured data has deterministic
  errors;
- `design_stage6_contracts.py` until the explicit State 6 function plan is
  closed and every planned function has an exact signature;
- `design_persistence_authoring.py` when optional post-contract
  `persistence_backend/v2` closure has been selected but is open or invalid;
- `design_router_authoring.py` for contract-aware per-route closure after the
  State 6 handoff and any enabled persistence closure are ready;
- `design_router_context.py` after per-route closure to finish backend wiring,
  principals/auth policies and error policy;
- State 7 notes only after all enabled deterministic backend closures are ready.

`design_router_closure.py`, `router_workbench.service`, and the structural
`persistence_workbench.validator` remain low-level DSL/unit-test surfaces. They
intentionally do **not** prove the complete cross-state authoring readiness by
themselves. Use the official authoring facades and sequencer for transitions.

## State 6 contract workbench

State 6 uses an explicit plan and catalog:

- `60_contract_plan.json` inventories public operations, internal functions,
  deterministic handler symbols, app-factory/auth symbols and stable ports;
- `60_contracts.json` stores canonical exact Python signatures;
- `60_exception_taxonomy.json` freezes canonical exception symbols and module
  ownership when deterministic transport needs them;
- `design_stage6_contracts.py --next` selects one unresolved function;
- `--coverage` / `--lint` validate plan ownership and signatures;
- `--handoff` is ready only when the function inventory is explicitly closed,
  every planned function is resolved, and every external operation has one
  canonical handler contract.

Public function seeds may be projected from accepted State 5 public operations
because their operation names and owners are already explicit. Internal/private
functions must never be invented by the tool: the author adds them explicitly
to the State 6 plan before setting its status to `closed`.

When the State 6 handoff is ready, deterministic backend semantic slices may
bind only to these canonical symbols. Neither persistence nor router closure may
duplicate Python signatures.

## Deterministic Persistence Closure artifact

The optional persistence authoring split is explicit:

- `70_persistence_closure.json` — a small authoring wrapper with
  `schema_version`, `status`, and exact `backend_ir`;
- `backend_ir` — the normative `persistence_backend/v2` value that will be
  copied into `rules.persistence_backend` only after structural and State 6
  ownership validation succeeds;
- `design_persistence_authoring.py --coverage` — validates the closed v2 shape,
  repository/module ownership, schema-function contracts, method contracts, and
  backend-owned transaction restrictions;
- `--handoff` — emits `backend_ir` only when the closure is `closed` and has zero
  deterministic errors.

The closure does not invent SQLite applicability. Projects using PostgreSQL or
another unsupported storage backend remain on the ordinary generation path and
normally have no `70_persistence_closure.json`.

## Deterministic Router closure artifacts

The current authoring split is explicit:

- `70_router_closure.json` — one resolved `table`/`irregular` decision per
  externally exposed operation, including method/path/auth/status and typed-ref
  orchestration for table routes;
- `70_router_context.json` — backend/emitter selection, app wiring, state
  bindings, credential extractors, principals, auth policies, projections and
  global exception→HTTP policy;
- `design_router_authoring.py` — validates route rows against State 6 contracts;
- `design_router_context.py` — fail-closed global context readiness;
- `design_router_ir.py` — deterministic final IR assembler.

An `irregular` handler remains a canonical State 6 symbol in its explicit
companion module. It is not free Python hidden in the route artifact.

## Compatibility note

The current Cabinet workbench introduced structured-data and Router Closure
artifacts while the tooling was evolving. Their filenames (`60_*`, `70_*`) must
not be used to infer the authoring order. Until they are migrated, tools and
agents must interpret them by purpose:

- `60_data_closure.json`: pre-contract structured-data preparation;
- State 6 authoring: exact contracts, canonical exceptions and internal
  functions;
- `70_persistence_closure.json`: optional post-contract deterministic SQLite
  persistence closure; absence means the ordinary persistence generation path;
- `70_router_closure.json`: post-contract per-route deterministic HTTP closure;
- `70_router_context.json`: post-route global deterministic HTTP closure;
- State 7 authoring: notes.

Any future orchestration tool must read the machine-readable companion
`authoring_sequence.json` rather than reconstructing order from filenames.

## Stage 9 — Factory admission and handoff

Stage 9 is an operational boundary, not a new semantic State and not an
extension of `global_spec.json`. It proves that the exact assembled artifact
accepted by Workbench is admissible to the current Factory checkout.

The read-only gate is mandatory:

```bash
python tools/design_factory_admission.py examples/<case> \
  --project <factory-project> --update-existing
```

It verifies the committed Workbench source, current Stage 8.1 slice hashes,
aggregate assembly, byte-identical `SPEC_STANDARD.md`, the real Factory
canonical validator, semantic test handoff, explicit target replacement intent,
and fingerprints of the Factory admission toolchain. It never writes to either
project.

Only a `READY_TO_EXPORT` report authorizes the mutation step:

```bash
python tools/export_to_factory.py --case <case> \
  --project <factory-project> --update-existing
```

The exporter executes the same admission service again, copies the canonical
specification and declared semantic tests, and writes both admission and handoff
receipts under the Factory project's `specs/working/` directory. Generated code,
deploy, verification and terminal OTK remain inside Factory Route B and are not
Stage 9 completion criteria.

### Returning from Factory

Apply the repair discipline in `AGENTS.md` only after identifying the defect's
owner. Preserve the exact diagnostic, tool and artifact revisions and a minimal
reproducer. Retrieve the current instructions with
`python tools/design_questions.py guide --factory-return --json`; this needs
no remembered case or phase. Blocked Factory admission reports also carry
these instructions as `author_guidance`. Then
compare the accepted obligation with its structured data/contracts,
notes and generated implementation. Repair the earliest layer that actually
loses the obligation, or Factory when its tool misreads valid input. A failure
in generation does not by itself reopen State 2. The signal-name and dictionary
field examples in `AGENTS.md` distinguish a missing technical contract from an
analyser defect. Repeat the failing check and follow the current Factory's
documented continuation procedure; generation success alone does not prove
verification or deployment.

## Agent entry point

After resolving a logical project with `tools/workbench.py`, use:

```bash
python tools/authoring.py next <project>
```

Use `--json` for agents and future MCP wrappers.

Do not reconstruct the authoring order from filenames and do not search for a
project-local sequencer. The machine sequence is
`skills/spec-authoring/authoring_sequence.json` in `main`.

## Phase-scoped reading

Each phase in `authoring_sequence.json` declares `docs`: the one to three
methodology documents (with an optional section heading) that apply to that
phase and why. `authoring next` returns them as `read`, and
`workbench.py show` prints them as "Read for this phase".

The reading contract is:

- `AGENTS.md` is always in force (semantic rules, repair discipline, ownership);
- read the documents returned for the current phase;
- do not read the rest of `skills/spec-authoring/` "to be safe" — a phase whose
  gate needs another document is a sequence bug and is fixed in
  `authoring_sequence.json`, not by a longer reading list.

Methodology text that is not referenced from any phase is a candidate for
being folded into a gate or deleted.
