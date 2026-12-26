# Repair scenario for States 0 to 2

Use it when a finding of State 2, or a new owner decision, makes the text of
State 0 or State 1 false. An edit of an earlier state reopens the units of the
later ones that read it, so the states are closed in order: 0, then 1, then 2.

The `repair` graph of the Execution Kernel names the first open step.
`tools/repair_scenario.py` performs that step, or stops and says who acts.

## Through States 3 to 6

With `--through 6` the same scenario goes on through the modules, the flows and
the public operations, by the `design` graph. States 0 to 2 stay its first
steps, so a rule that opens again is closed before any module is touched.

```bash
python tools/repair_scenario.py status "$CASE" --through 6
python tools/repair_scenario.py run "$CASE" --session "$DIR" --through 6 --state 3 --decision OR-96
python tools/repair_scenario.py run "$CASE" --session "$DIR" --through 6 --consent round:3
```

Take one state at a time: give it the decision, read, accept, commit, ask its
round, commit; then the next. A decision enters State N only once every state
before it is closed. One exception: when all a round leaves open are standard
violations in the text of a later state, no disposition closes them and the
state cannot close first. The decision then goes into the states up to the one
that owns the text, and the open round is asked again after the repair. The worker gets the documents of the state, its trace or
plan files, and the two states below; a text further down that it needs is
named in its report. A worker that finds nothing to change stops at `unchanged`.

State 6 (contracts, models, tables, pages) has no round, and its step may be
ready while a fact State 5 names is in no model: no gate compares them. Give it
the decision with `--state 6` all the same.

## Roles

- **Orchestrator**: runs the commands, reads every preview against the owner's
  decisions, commits, and brings questions to the owner. Writes no text of a state.
- **Worker**: a fresh model without tools, history or repository. Gets only the
  ticket and returns the revision.
- **Reviewer**: the provider of the question rounds, never the worker.
- **Owner**: decides the product's questions and agrees to every paid round.

## Run

```bash
python tools/repair_scenario.py status "$CASE"                       # the open step, nothing is run
python tools/repair_scenario.py run "$CASE" --session "$DIR"         # one step, or a stop
python tools/repair_scenario.py run "$CASE" --session "$DIR" --decision OR-96   # a new owner decision
python tools/repair_scenario.py run "$CASE" --session "$DIR" --consent round:0  # a round the owner agreed to
python tools/repair_scenario.py accept "$CASE" --session "$DIR"      # the revision that was read, unchanged
python tools/repair_scenario.py reject "$CASE" --session "$DIR" --why "..."
```

`$DIR` is a directory outside the case. It keeps the tickets, the answers as
returned, the consents and the log. It holds product text; do not commit it.

1. Write the owner's decision in a source with the authority `owner` and commit it.
2. `run --decision NUMBER` gives States 0 and 1 to a worker with that decision. When the decision changes a
   rule and the case does not delegate State 2, `run --decision NUMBER --state 2` then gives it the rules.
3. Read the preview, then `accept` or `reject`. Commit an accepted revision.
4. `run` again. At `consent`, ask the owner; one `--consent round:N` pays for one round of State N.
5. Commit the round as written and `run` again, until it answers `done`.

## Stops

| `stopped` | Who | What to do |
|---|---|---|
| `read_revision` | orchestrator | Read the preview; `accept` or `reject`. |
| `unchanged` | orchestrator | Read the report; when it holds, run again without `--decision`. |
| `commit` | orchestrator | Commit; a revision and a round read only committed text. |
| `dispose` | orchestrator | `design_questions.py dispose` each topic. For topics the text must answer: `run --revise`, commit, then `--fixed COMMIT`. |
| `write_state`, `repair_tool_run`, `repair_research_sources` | orchestrator | Follow `authoring.py local PROJECT next`. |
| `consent` | owner | Agree to one paid round, or not. |
| `owner.answer`, `decision.hold` | owner | Decide; bind the answer with `decision_answer.py`. |
| `decision.route`, `decision.review`, `research.run` | owner | A model is asked: agree on it, then run its own command. |
| `done` | owner | Show the owner what changed in State 0. |

## Rules

- A guarantee and the exception that takes it back never stand side by side. Rewrite the guarantee as what the product itself does.
- A contradiction is revised while its quoted passages stand. Once one is gone, only a round can close it.
- A round is asked for one state at a time, after the states before it are closed.
- A consent is spent when the round starts, also when the round fails.
- A worker returns exact replacements for States 0 and 1, for the State 2 documents of a case without `state2_delegated`, for States 3 to 5 with their trace and plan files, and for the files of State 6 (`state01_revision.py`), and the whole document for a delegated State 2 (`state2_delegation.py`). A revision whose gates fail leaves the files as they were.
- What the worker reports as left open goes to the owner; it is never filled in.

## Limits

- The scenario ends at State 6. The notes have their own graph and their own worker per module: `authoring.py local PROJECT advance --engine kernel`.
- The question steps of State 2 (`decision.*`, `owner.answer`) need a case with `state2_delegated` in `PROJECT_INDEX.json`.
- The kernel confirms the step before a paid round when its checkout is at hand; it performs nothing and stores no session. The kernel bounds one call by 60 s, a revision lasts minutes.
- Receipts record what a worker was given and returned. They do not prove that it was isolated.
- The gates see form. That a revision says what the owner decided is read, not checked.
