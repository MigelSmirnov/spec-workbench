# Kernel Shadow Workbench

Runs Workbench checks twice on one snapshot, directly and as a graph of
[Execution Kernel](https://github.com/MigelSmirnov/execution-kernel),
and compares the results. The direct result decides, and nothing is written into
the case. `authoring.py local <project> advance` requires the `notes` graph to
name the step it is about to take.

A session starts at `next_step` of the workbench MCP (`authoring_pipeline.project_step`): the graph of the case's
phase and the direct rule on one checkout of the canonical ref. `kernel.status` is `confirmed` when both name one
step: the same operation, or the same state when a person writes the step. `no_graph`, `graph_closed` and
`not_compared` say why the step is the direct rule's alone. A missing kernel or another step is an error without a step.

```bash
python tools/design_kernel_shadow.py <project>            # the canonical ref
python tools/design_kernel_shadow.py <project> --graph notes   # State 7 readiness
python tools/design_kernel_shadow.py <project> --graph state0  # the product frame
python tools/design_kernel_shadow.py <project> --graph state1  # research and rounds of State 1 (state2 likewise)
python tools/design_kernel_shadow.py <project> --graph repair  # States 0 to 2 as one route
python tools/design_kernel_shadow.py <project> --graph design  # States 0 to 6 as one route
python tools/design_kernel_shadow.py <project> --graph tests   # what the tests of State 2 have to show
python tools/design_kernel_shadow.py <project> --graph claims  # gaps the Factory proved
python tools/design_kernel_shadow.py --case examples/<case> --check identity --json
```

Exit code 0 means both sides agree, 1 that they differ, 2 that the comparison
did not run. Readiness of the case is the `ready` field, not the exit code.

## Graphs

`assembly` takes the registered assembly checks, which need an assembled case. `notes` takes the three steps
before a State 7 question round and a decision node, whose answer is the `next`
field: the first step that is not ready and the action that closes it.

| Step | Not ready, no findings | Findings |
|---|---|---|
| `projection_verify` | `projection.apply` | `close_blocking_phases` |
| `notes_gate` | — | the scenario's, below |
| `notes_propagated` | `notes.propagate` | `resolve_propagation_findings` |

`notes_gate` also reports the scenario its findings call for. `notes_workbench/scenarios.py` chooses it by
recorded facts, the finding's code and the judgement kept for it, never by a model:

| Scenario | When | Action |
|---|---|---|
| `input_form` | The judge found that a callable's inputs are a form (lint L8, `data`) | the scenario's own graph |
| `table` | A note writes out a correspondence: certain by its form, or the judge named `home_kind` `table` | the scenario's own graph |
| `constant` | The judge named `home_kind` `constant`: a value or a list the code reads | the scenario's own graph |
| `author` | Something else is certain, or judged to be data | `author_notes` |
| `judge` | Only suspicions, some not judged | `notes.judge` |

A scenario with steps of its own is a graph of its own, entered on that branch and skipped on any other. All so
far bring what State 6 lacks for a note. `notes_input_form`:

| Step | Open when | Action |
|---|---|---|
| `input_form_requested` | No open structure request `input_form` names the callable | `request_input_form` |
| `input_form_made` | The request is open: models, rules and config are as they were | `make_input_form`, in State 6 |

`notes_table`:

| Step | Open when | Action |
|---|---|---|
| `table_requested` | No request `mapping` or `allow_list` names the callable | `request_table`; the finding lists the tables already keyed by the enumeration |
| `table_made` | The request is open | `make_table`, in the data room |
| `table_named` | Models, rules or config changed since, and the note still writes the data out | `name_table` |

`notes_constant` has the same three steps for a constant (`request_constant`, `make_constant` by `set_constant`
in the data room, `name_constant`); its requests are `threshold`, `path`, `rate`, `coefficient`, `allow_list` and
`other`.

When notes lack several of these, the order is form, table, constant, but a scenario whose request is open goes
first: State 6 can answer it at once, and a module with an open request may not hand its notes in.

A form needs no third step: it changes the signature, and the finding goes with it. That State 6 changed does not
prove the change was this table: the author who finds it was not asks again.

The phases name their graph in `authoring_sequence.json` (`graph`), and State 7 its `scenarios`: that is the
index, and `authoring next` and `advance` take the graph from it.

`tests` is the tests' own room ([TESTS_ROOM.md](../skills/spec-authoring/TESTS_ROOM.md)). It stops nothing on the
main route:

| Step | Not ready, no findings | Findings |
|---|---|---|
| `state2_form` | as in `state2` | as in `state2` |
| `tests_plan` | `tests.check` | `settle_tests` |
| `tests_surface` | `author_tests_surface`: no list yet | `settle_tests_surface` |
| `tests_author` | `tests.write`: an author's or a judge's answer is waited for | `settle_tests_findings` |
| `run_diagnosis` | `tests.run`: nothing was run yet | `diagnose_run` |

`claims` holds the gaps the Factory proved by generating again (`tools/factory_claims.py`, `docs/SPEC_CLAIMS.md` in the
Factory). It stops nothing on the main route either, and is ready for a case with no claims. The correction itself is an
ordinary edit of its state, whose form and rounds the main graphs ask about:

| Step | Open when | Action |
|---|---|---|
| `claims_placed` | A proven claim names no state that owns the missing fact | `place_claim` |
| `claims_corrected` | Its state does not carry, or lost, the passage that says it | `correct_claim` |

`state0` takes the form gate of the product frame, the place of what the owner gave, its research and the state of
its question rounds, in that order, and names the first open one:

| Step | Not ready, no findings | Findings |
|---|---|---|
| `state0_frame` | — | `author_product_frame` |
| `state0_sources` | `sources.check` | `settle_sources` |
| `state0_research` | `research.run` | `repair_research_sources` |
| `state0_round` | `questions.ask` | `dispose_topics` |

When all are ready the frame waits for the owner's acceptance, which no graph gives.

`state1` and `state2` take the form of the state (`stateN_form`, action
`author_state`), the place of what the owner gave, its research and the state
of its question rounds (`stateN_sources`, `stateN_research`, `stateN_round`,
with the same actions). `stateN_sources` is `tools/source_ledger.py`: every
decision and requirement of the declared sources has a fate. The form is
`tools/state_gate.py`: the text is read, `design_lint` has no error, and what
closes at the transition holds; for State 2 that every formal invariant has a
Required tests item. A
research is owed only by a case that declares its sources
([RESEARCH.md](../skills/spec-authoring/RESEARCH.md)); for any other case the
node is ready. `advance --rounds` requires the graph of the state to name
`research.run` before it runs one.

For a case in the State 2 delegation pilot (`state2_delegated` in
`PROJECT_INDEX.json`) the `state2` graph begins with six more steps
(`DELEGATED_STEPS`); for any other case they are ready:

| Step | Not ready, no findings | Findings |
|---|---|---|
| `state2_receipt` | — | `delegate.verify` |
| `state2_draft` | `delegate.author` | `delegate.repair` |
| `state2_route` | `decision.route` | — |
| `state2_review` | `decision.review` | `decision.hold` |
| `state2_owner` | `owner.answer` | — |
| `state2_delegation` | `delegate.author` | `delegate.repair` |

`state2_draft` asks whether the draft is sound enough for its questions to be
asked, `state2_delegation` whether it was written on the current inputs, the
recorded answers included. Here "no findings" means none of severity `error` or
`block`: the steps list what waits as `info`. `authoring.py next` takes the first
open step from the graph itself (`graphs.delegated_step`).

`repair` puts the steps of `state0`, `state1` and `state2` in one order, for a
repair that begins in an earlier state. A later state is
named only once every state before it is closed. The scenario over it is
[REPAIR_SCENARIO.md](../skills/spec-authoring/REPAIR_SCENARIO.md).

`design` carries `repair` on through the modules, the flows and the public
operations: `stateN_form`, then `stateN_round`, for States 3, 4 and 5. The form
is `tools/state_gate.py`: the lint, the State 2 trace or the explicit plan, and
the checks that close at the state's transition. A form that does not hold
answers `author_state`.
The last step, `state6_form`, is every closure between the public operations and
the notes, as `authoring.py next` orders them. State 6 has no question round.
From there the `notes` graph leads.

`authoring.py next` applies the same rule. A step whose command failed answers `repair_tool_run`. The order matters: the
notes gate skips its data lint while the sources do not project. The graph names
the action and performs none.

`notes_propagated` compares with `80_notes.md` at the last commit that changed
the assembled notes, so it sees an edit, or a removed note, that was committed
without its propagation. Close it with `--propagate --base-ref last-sync`.

## Read operations as data

`kernel_workbench/operations.json` describes a command: its arguments, the
schema of its report, which exit codes mean ready and not ready, and the report
fields that say the same. `kernel_workbench/adapter.py` runs it. "Not ready" is a
delivered result; a crash, a timeout, a report of another shape or a code that
contradicts the report is `outcome: error`, never a verdict.

`branch` is optional: the report field that names a scenario, and the action of each. A scenario that is not
listed is a report of another shape.

To add a scenario: a value in `scenarios.py` and its action here; if it has steps, a row of `WITH_STEPS` there
(its graph follows from it), its steps here, their actions in `SCENARIO_ACTIONS` of `design_authoring_next.py`,
and the index.

To add a step: describe it there, add it to its graph in
`kernel_workbench/graphs.py`, and give the direct function it is compared with.

## Requirements

Linux, Python 3.12, `pydantic` 2.12.5, git, loopback, and a checkout of the
private `execution-kernel` repository: `--kernel-root`,
`SPEC_WORKBENCH_KERNEL_ROOT`, or beside this repository (for a linked worktree, beside
its main repository). None of its code is
copied here. Without it the kernel tests are skipped, CI included.

## Boundaries

- `assembly_workbench` owns the checks and `CHECK_ORDER`. A check added there
  becomes a graph node with no change here.
- `kernel_workbench/worker.py` is the only place that imports `cabinet_kernel`,
  in a process of its own, on a disposable data directory, manifest and key.
- `kernel_workbench/model.py` owns the comparison. A finished run is not a
  result: it must have succeeded on the composed flow version, with every
  output produced and bound to the digests of the case and of `tools/**/*.py`. The
  `notes` graph also binds `HEAD`, the authoring sequence and the descriptions.
- The graph carries the verdict, the counts and the SHA-256 of the report, not
  the findings. Read those with `design_assembly.py --check <name>`.

## Limits

A scenario's steps are placed in the flow of the graph that enters it, each behind a guarded edge, not in a
nested flow: the kernel at `b7cc8cf` does not carry an edge closed by its guard into a nested flow, and the run
ends `failed` instead of skipping it (its rule A13-4).

The kernel bounds one service call by 60 s; a slower check fails the run and
shows as a difference. Checks run one after another inside the graph. Both
sides read one Factory checkout (`--factory-root`, `SPEC_WORKBENCH_FACTORY_ROOT`
or the sibling); its commit is reported, but it is not part of the snapshot.
