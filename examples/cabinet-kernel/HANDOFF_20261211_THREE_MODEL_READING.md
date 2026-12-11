# Handoff 2026-12-11 — three-model reading of runs, run_graph and effects

Branch `agent/cabinet-kernel-process-catalogue`, draft PR #261 into
`agent/cabinet-kernel` (CI green). The earlier handoff
`HANDOFF_20261209_PROCESS_CATALOGUE.md` is done through its step 7 up to
Route B; this file says where the line stands now.

## Closed

- Decision 68 (`60_contracts.md`): `execute_function_element` takes its
  `ElementRef`; `canonical_values.array_schema` is the one writer of an
  array's schema (constant `ARRAY_SCHEMA_TYPE_NAME`); the owner's readings
  of `runs` (spec-workbench#265, points 6, 7, 8, 11).
- Decision 69: notes of `run_graph` and `effects` state what earlier states
  or the owner had decided (#265, additions of 2026-12-11). No rule, model
  or contract change. `failure_detail` of a node over lists of unequal
  length is the canonical JSON of each port's length: the owner's
  `a=2, b=3` in the one form a note may give (round-208).
- Rounds: State 7 204-207 and 208-211 clear; States 3-5 reopened by
  decision 68 and closed (State 3 203, State 4 175-176, State 5 217-218).
  Stage 8.1 21/21 PASS; Stage 9 EXPORTED, 0 blocks.
- Factory: the spec with decisions 68 and 69 is on code-factory main by
  PR #358 (`d3267455`, source `0c700e2a`); #357 (68 alone) was closed.
- Workbench tool: `design_provenance` sees the numbered State 6 decisions
  and the model fields they name (spec-workbench#264, merged). The workbench
  MCP server serves it after a reconnect (`/mcp`).

## Open

1. Route B for the seven regenerated modules (`canonical_values`,
   `run_values`, `flows`, `functions`, `effects`, `run_graph`, `runs`) is
   run by the Factory side (session "Witness-тесты cabinet-kernel"). A spec
   return comes back here: identify the owner first
   (`design_questions.py guide --factory-return --json`).
2. Left to the Factory by #265: exception constructor signatures in the
   prompts; types of helper annotations missing from a module's import list;
   "operation node f has no binding" (code-factory#356), by #265's reading
   a fault of the deployed `run_graph`, not of the spec.
3. #265 section 2, point 2 (`derive_run_answer`) was never checked.
4. The address of an element lives in two shapes: run records key by JSON
   key columns (`ElementKey`, `AttemptKey`, `SpooledFileKey`), standing
   grants by flat `enclosing_nodes` / `node_id` (decision 67). Folding them
   into two models was deferred, not decided.
5. State 6 question rounds for decisions 1-59 were never run (see the
   earlier handoff).
6. Release to the home server after OTK (`platform/home_server/release.py`).

On 2026-12-11 `design_authoring_next.py` answers `stage9_factory_admission`
with only FA008: the Factory checkout is dirty with Route B files. The spec
is already on main; check admission again in a fresh worktree
(`export_to_factory.py ... --fresh-worktree --check`), never by cleaning
that checkout. Diagnosis leaves only State 2 `witness_material` unchecked.

Start with `python3 tools/design_authoring_next.py examples/cabinet-kernel`
and `python3 tools/design_diagnose.py --case examples/cabinet-kernel`. Before
touching a name, ask `design_provenance`; decisions 60-69 are its numbered
decisions. A note edit is made in `80_notes.md`, propagated to
`global_spec.json`, and closed by a clean State 7 round on the change.
