# Local authoring rooms

The first common author-facing entry uses the existing `authoring.py` CLI. No server, remote write or new gate is needed. This is a local CLI for authors (human or agent), not a web application or a replacement for the existing canonical-ref MCP view.

## Open the actual project

From a checkout containing the current main tools:

```bash
python tools/authoring.py local --worktree /path/to/registry-worktree registry rooms
python tools/authoring.py local --worktree /path/to/registry-worktree registry next
```

If the current checkout already contains the tools and is the project's canonical branch, omit `--worktree`. The local entry resolves the indexed project (including aliases) using the existing project navigation service, verifies the local branch is the canonical branch, and reads the actual case directory, including uncommitted files. The branch name must exactly match the indexed canonical ref: side branches descended from it and detached HEAD are refused, even if they contain identical files. It does not fetch, switch branches, materialize a temporary case, commit or push. It reports the path, branch, HEAD and case dirty state. The original `authoring.py next PROJECT` still uses its canonical committed view; it does not report uncommitted local edits.

All options for the local workspace (`--worktree`, `--from`) go before the project name. Room-specific options follow the operation. To discover commands, use `rooms` (also exposed as a command in `local ... next`), then `data` or `state2` without an operation.

## After an edit: advance

```bash
python tools/authoring.py local --worktree /path/to/registry-worktree --factory-root /path/to/factory registry advance
```

`advance` asks `next`, does the step if a tool may do it, and asks again. It does two steps, both deterministic: project the closed design into `global_spec.json`, and propagate the changed notes. At any other step it stops and returns that step as `authoring`: a gate to satisfy, a question round to ask, a disposition, an export. Without `--rounds` it writes only `global_spec.json`, commits nothing, asks no model and exports nothing. The `advance` field lists what was done.

Before each step the notes graph of [Execution Kernel](KERNEL_SHADOW_WORKBENCH.md) must name the same action; if it does not, nothing is written. Without a kernel checkout the direct rule decides alone and `performed` says `engine: direct` with the reason. `--engine kernel` requires the kernel, `--engine direct` skips it.

When the case holds an earlier specification than the one its Factory project accepted (`accepted_line`, status `behind`), nothing is done: the message names the branch that holds the accepted one.

### Rounds and judges

```bash
python tools/authoring.py local --worktree /path/to/registry-worktree --factory-root /path/to/factory registry advance --rounds
```

`--rounds` also does the steps a model answers, through the Codex CLI login (`--provider openai` for the API). They take minutes and spend the model's quota:

| `next` names | What is asked |
|---|---|
| `questions.ask` | A question round over the units that need one |
| `questions.judge_checks` | Whether a bound check asserts its decision |
| `notes.judge` | The suspicions of the notes lint, when nothing certain blocks the notes |

Each is asked at most once for a state in one run. It never disposes of a topic, fixes a contradiction or confirms a judgement (`notes.confirm` is the owner's): there it stops, and `stopped` says why. The rounds and judgements are written into the case, uncommitted.

Exit code: 0 the returned step is not blocked, 1 it is, 2 a step could not be done. An operation that is named again after it was done stops the command.

## Data room

```bash
python tools/authoring.py local registry data list
python tools/authoring.py local registry data open OWNER_ACTION_FIELDS
python tools/authoring.py local registry data reconcile
python tools/authoring.py local registry data create MY_TABLE --row-model ExistingRow --key action field > /tmp/table-form.json
# Fill the form's rows, source_refs and basis. Use actual model/field names.
python tools/authoring.py local registry data preview /tmp/table-form.json
python tools/authoring.py local registry data apply /tmp/table-form.json --preview-digest DIGEST
```

The same commands accept `--worktree` before the project name when the tools and case are in different local worktrees. Replace DIGEST with the digest of the exact preview. See [Data Room](DATA_ROOM_WORKBENCH.md) for limitations. `add_rows SYMBOL` emits an append form for an existing keyed table; `add_column SYMBOL --column FIELD --type TYPE` a form that adds a field to its row model and a cell to every row. The legacy enum mapping form is available as `data enum-template`, `enum-preview`, `enum-apply`, with the original enum form's contract and flags; the general table form has its own stricter preview-digest workflow.

## Decision room

```bash
python tools/authoring.py local registry state2 list
python tools/authoring.py local registry state2 template A01 > /tmp/decision-form.json
# Complete the proposal or the owner-question disposition.
python tools/authoring.py local registry state2 preview /tmp/decision-form.json
python tools/authoring.py local registry state2 apply /tmp/decision-form.json
python tools/authoring.py local registry state2 review
```

The State 2 room delegates to the existing author/reviewer form. A proposal is only a draft, not an accepted requirement. An owner question is written as an open question. Reviewer acceptance/rejection remains a separate explicit action using the existing `design_state2_form.py`; the author room does not expose these actions. Its preview/apply retains the existing State 2 stale-source checks, not the data-room digest protocol.

## Return to the original task

When opening a form from a note, pass the source location:

```bash
python tools/authoring.py local --from 80_notes.md:470 registry data add_rows OWNER_ACTION_FIELDS > /tmp/rows.json
```

Use the actual line in the local case. The form contains its original schema and adds `authoring_context` (workspace binding, origin and resume command). Subsequent preview/apply checks the form's working copy and binding, remembers the origin and prints the resume command to stderr. The low-level JSON/text output stays on stdout; a JSON form can be redirected directly to a file. Keep the metadata in the form. Existing low-level forms with matching working-copy addresses can also be opened.

`context PATH:LINE` reads the current excerpt using the existing design index. This is a line address, not a claim that a line retains its meaning after someone edits the note; reopen the form if the origin changes. Returning to a task or opening another room does not close a phase.

## Scope and acceptance

- `authoring_rooms.py` owns local workspace binding and a registry of operations; the existing room modules still own their validation and writes.
- The local entry dispatches only registered operations, not arbitrary shell commands. It introduces no new automatic repair authority. The preview digest is integrity, not independent authorization.
- State 2 and data forms use their existing stale-source and write semantics. The local workflow is intended for one author at a time; it does not add transactions or a concurrency lock.
- No remote MCP writes, browser UI, automatic finding-driven edits or full W2/W3 consumer graph in this iteration.
- Test on an actual canonical project worktree: open from a note, create or append a table, see the exact diff, apply, return to the note, and reopen the changed table before committing. Open State 2 from the same entry; save a proposal or a question. A proposal must not change accepted rules.
- The integration tests exercise this workflow on disposable git repositories and the existing room tests retain the real pinned Registry fixtures.

```bash
python -m pytest -q tests/test_authoring_rooms.py tests/test_design_data_room.py tests/test_record_tuple_authoring.py tests/test_design_enum_map.py tests/test_design_state2_form.py
```

This is the first usable local integration, not completion of all W0–W7 or proof of a successful product Route B. Record author feedback from actual use before adding more interfaces.
