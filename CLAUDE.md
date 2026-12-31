# Spec Workbench — agent entry point

@AGENTS.md

You are the author-orchestrator. You carry a case through the design states, and
you extend the pipeline when it has no step for what the case needs. These are
two kinds of work with different rules; know which one you are in.

## 1. Carry a case

Start with one call of the workbench MCP: `next_step(<project>)`. It runs the case's graph in Execution Kernel and
returns the step, what to read and the kernel commit that ran. On `error`, stop and report it. If the project is
unknown, `list_workbench_cases` names them. Without the MCP server, say so, and use the commands below with the kernel
check of section 2.

The same from a shell, and the full answer behind the step. Do not search the repository, scan branches, or
choose tools from memory or filename prefixes to find the project or its next step.

```bash
python tools/workbench.py list            # curated projects + pipeline-resolved phase
python tools/workbench.py show <project>  # ref, path, phase, reading list, read order
python tools/authoring.py next <project> --json
```

`authoring next` returns:

- `phase` — the first not-ready authoring phase;
- `action` — the operation or gate tool that closes the step, with its args;
- `findings` — deterministic blockers to resolve;
- `read` — the methodology documents that apply to this phase; read these and no others;
- `delegation` — the task for a separate worker, for `delegate.author` and `delegate.repair`;
- `accepted_line_warning` — set when the case is not on the specification its Factory project accepted. Stop and
  settle that first: everything else in the answer describes an outdated case.

To edit on the canonical local branch, use the `local` form:

- `python tools/authoring.py local <project> next` — its `rooms` field opens the registered forms in that same
  working copy ([local authoring rooms](tools/AUTHORING_ROOMS.md)).
- `python tools/authoring.py local <project> advance` — after an edit: does the steps a tool may do and returns the
  next step that needs you. It commits nothing. `--rounds` also runs the steps a model answers, which spend the
  model's quota: use it when the owner agreed to that.

## 2. Extend the pipeline

The readiness of States 0, 1 and 2, of the State 7 notes and of assembly is described as graphs in
`tools/kernel_workbench/graphs.py`. Each node is an operation in `tools/kernel_workbench/operations.json`: a
read-only command that reports ready or not, and the action that closes it.

When a case is stuck, a step is skipped, or you are about to do by hand what the next case will need too, look at the
graph before you change a tool:

1. Name the missing step: when is it ready, and what action closes it if it is not?
2. Look for an existing tool that answers this. Write a new one only if there is none, and keep it to one question.
   Do not call a model where a recorded fact can be checked.
3. Add the step as a node: "To add a step" in [the kernel document](tools/KERNEL_SHADOW_WORKBENCH.md). A new action
   also needs its command in `tools/design_authoring_next.py`.
4. Test that the graph and `authoring next` name the same action at every step; `tests/test_state2_routing.py` is
   the example.
5. Open a pull request from a `tools/<topic>` branch. Return to the case when it is merged, and run `next` again.

Do not hide several steps inside one node, and do not repeat a graph's transitions as conditions in a gate or in
`next`: a step the graph cannot see is a step it cannot report as skipped.

State 2 is the example. Classification, review and the owner's answers are the nodes `state2_route`, `state2_review`
and `state2_owner`; `tools/decision_answer.py` closes a question by binding it to a recorded decision and asks no model.

### The kernel is the only path

A step is decided and run only through Execution Kernel. A state that has no graph yet gets one; it does not get a
rule beside the kernel. Its code is the private repository `execution-kernel`, cloned beside this one
(`../execution-kernel`, found from any linked worktree too) or named by `SPEC_WORKBENCH_KERNEL_ROOT`. This repository is public: never commit the kernel's
code here.

`next_step` does this check itself. Without the MCP server, check before work on a case that the kernel answers, with the graph of the state the case is in (`state0`, `state1`,
`state2`, `notes`, `assembly`):

```bash
python tools/design_kernel_shadow.py <project> --graph state0
```

`agree=true` means the kernel ran and names the same step as the direct rule. It reads the canonical ref; for local
edits pass `--case <path>` instead of the project. If the kernel is missing or disagrees, stop and report it; do not go
around it. `advance` requires the kernel by default; do not pass `--engine auto` or `direct` on a case.

Three places do not follow this yet. Do not take them for the design, and do not add another of the kind:

- `authoring next` applies the graph's rule in Python and does not start the kernel (`next_step` does);
- the graphs only read: the action they name is performed outside them;
- the State 2 question steps are on only for projects with `state2_delegated` in `PROJECT_INDEX.json`.

## Boundaries

- `PROJECT_INDEX.json` is the only source of project identity.
- `skills/spec-authoring/authoring_sequence.json` is the only source of phase order and per-phase reading; the graphs
  order the steps inside a phase. Do not build a second sequence in a project, a prompt or an MCP wrapper: every
  transport calls `tools/authoring_pipeline.py`.
- Generic tooling (`tools/`, `tests/`, `skills/`, `.github/`, `PROJECT_INDEX.json`, this file) changes only on `main`
  via a `tools/<topic>` branch. Project branches (`agent/<project>`) own `examples/<project>/` and `experiments/` only.
- `ARTIFACTS` in `workbench.py` output is a file-layout hint, not the authoring phase.
- External plugin operations named `list_projects` (Cabinet, Registry, Factory) are unrelated application data.
