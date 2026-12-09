# Cabinet Kernel Open Questions

Operational questions found while the generated Kernel was used or tested.
Each names what was observed, where the design stands, and what has to be
decided. Nothing here changes the design by itself.

### Q1 — Cancelling a waiting run stops the Kernel — fixed

**Fixed.** Notes `7fcb237c` (2026-12-07): `plan_run [BEHAVIOR]` gives a
MissingOutput to every flow output not produced, whatever the status, and
`derive_run_answer [FIELD_PROJECTION]` names every flow output port exactly
once for a run that has ended, `cancelled` included. Witness `30a34322`:
`verification:kernel_a14_cancel_with_unproduced_output` cancels a run whose
output comes from the waiting node or from a node after it, at approval and at
`outcome_unknown`, and reads and lists it again after a restart. Accepted in
code-factory `5e22622c`, built and promoted as `2be9233a` (OTK
20261208_234257). On that build the parity scenarios CON5 and TMP7 pass and
are no longer marked `xfail` (code-factory PR #343).

Answers to the questions below: 1 — `plan_run` derives the reasons, whatever
the status; 2 — yes, `not_produced`, or `skipped_by_guard` when a guard
disabled the output's edges; 4 — yes, the witness above. Question 3 (should an
answer that cannot be derived for a stored run stop the Kernel at all) was not
decided: the fix removes this cause, the rule of A16 rule 7 is unchanged.

The text below is the record as found on 2026-12-06.


Found 2026-12-06 by the engine parity scenarios (code-factory
`projects/cabinet_kernel/operator_tests/test_engine_parity.py`, CON5 and TMP7;
report `operator_tests/ENGINE_PARITY.md`, commit `3c96cbc` on branch
`claude/cabinet-kernel-testing-ixw6ho`). Build: code-factory `bcb68f6`, the
promote of OTK `20261205_141022` on accepted spec `29827786…`.

**What happens.** A run rests `awaiting_approval` or `pending` at an operation
node, and one of its flow's outputs has not been produced yet — typically an
output fed by the waiting node or by a node after it. The
owner calls `cancel_run`:

1. the Kernel answers `internal_error` and exits (A16 rule 7);
2. the run is already stored `cancelled`;
3. after a restart every `get_run` of that run, and every
   `list_records(record_type: run)` page that holds it, answers
   `internal_error` and stops the Kernel again.

A cancel works when every declared output was produced before the pause.
That is the flow of both cancel witnesses,
`verification:kernel_a14_cancel_empties_spool_keeps_trace` and
`verification:kernel_a14_cancel_owner_only_unended_only`
(`tests/semantic/test_a14_waiting.py`, `_photo_wait_flow`: its one output
`size` comes from `b_check`, the waiting `c_post` feeds none), and of
`test_a10_approvals.py`, whose flow declares no output. So the witnesses pass.

**How often.** In a useful flow the result usually comes from the step that
waits for approval or from a step after it, and a waiting run is what an
owner cancels. The workplace offers it as a button
(code-factory `tools/kernel_scenarios/gateway.py`, `cancel_run`), and its run
list reads `list_records` of runs, so one cancel leaves the run list unusable
until the record is repaired by hand.

**Upgrade.** Build `69db945` (the previous promote) cancels such a run without
fault and lists no output in its answer. A run cancelled by it makes the
current build stop when it shows that run (TMP7). An installation that holds a
cancelled run of a flow with outputs cannot take build `bcb68f6` as it is.

**Cause in the code.** `runs.py` `derive_run_answer` takes, for an ended run,
`next(item for item in plan.missing_outputs if item.port == port.name)`; for a
cancelled run `plan_run` gives no missing output for the port of a node that
still waits, and `next` raises `StopIteration`. Build `69db945` used a
dictionary `.get` and skipped the port.

**Where the design disagrees with itself.**

- `02_rules_runs.md` A13 rule 7: once a run has ended, its answer names every
  flow output port with its value or a reason, `skipped_by_guard` or
  `not_produced`. A14 rule 3: cancel ends the run.
- `80_notes.md` `derive_run_answer [FIELD_PROJECTION]`: "for a run that has
  ended, plan_run's MissingOutput for every other output".
- `80_notes.md` `plan_run [BEHAVIOR]`: missing outputs are derived "once the
  status has ended (= models.RunStatus: succeeded, failed or refused here)".
  `plan_run` derives the status from the trace, which never says `cancelled`:
  cancel is a fact of the Run record (`cancel_run [BEHAVIOR]`), so for a
  cancelled run the plan's status is the resting one and no output is missing.

The rules say what the answer is; the notes give no path to it for
`cancelled`.

**Questions.**

1. Where is the reason of an output of a cancelled run derived: `plan_run`
   taking the run's recorded ended status as ended, or `derive_run_answer`
   applying the A13 rule 7 reasons itself for `cancelled`?
2. Is the reason of an output whose producer was still waiting at the cancel
   `not_produced`? (A13 rule 7 gives it today: no guard disabled every edge.)
3. Should an answer that cannot be derived for a stored run stop the Kernel at
   all? Today one record makes `get_run` and the run list unusable until it is
   repaired by hand; the rule that `internal_error` stops the Kernel (A16
   rule 7) turns one bad record into a stop on every read.
4. Does the fix need a witness for a cancelled run with an output not yet produced,
   waiting at approval and at `outcome_unknown`? The parity scenario CON5 is
   one; it is pinned `xfail(strict=True)` and turns red when the Kernel is
   fixed.

**Until it is fixed** (on the server: until a release with `2be9233a` is
installed). Do not cancel, on the owner's server, a waiting run
whose outputs are not all produced yet. Before installing `bcb68f6`, check the store
for cancelled runs that miss an output.

Kernel code, its specification and the deployment were not changed.

### Q2 — The Kernel does not check its own dependency pin (technical debt)

Recorded 2026-12-08 by the owner's decision while the notes lint was
repaired (spec-workbench PR #255, code-factory PR #335).

**Where it stands.** A20 rule 3 makes the release pin the exact versions of
the Kernel's Python dependencies; the pin is the data-provider constant
`RELEASE_PYTHON_DEPENDENCIES` (pydantic `2.12.5`). Only the release reads it,
when it installs the Kernel (code-factory
`projects/cabinet_kernel/tests/kernel_runtime/release.py`), and the witness
`verification:kernel_a20_dependencies_pinned_by_release` checks the release.
No Kernel module reads it, so a dependency changed on the server after the
install — a manual `pip install`, an upgraded system package — is not
noticed by the running Kernel.

**What was decided now.** A wired provider constant no note names is
reachable data and no finding of the Factory's validator (§15.3, code-factory
PRs #335 and #338), and no note of the Kernel names the pin.

**What remains to decide.** Should the Kernel check the installed versions
against the pin at start and refuse to start on a mismatch? That is new
behaviour: A20 (State 2) gains a start-time obligation, a start step in
`surface.run_start_sequence` or `installation.load_installation` (States 3–7)
reads the constant, and it needs its refusal and a witness.

Kernel code, its specification and the deployment were not changed by this
entry.
