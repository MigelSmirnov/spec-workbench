# Handoff 2026-12-12 — five Factory returns, decisions 74 to 79

`agent/cabinet-kernel` holds decisions 74–79 (PRs #270, #271, #272, #274,
#275, all merged with green CI). The Factory holds the same spec on
code-factory `main` (`4205dba6`, spec sha `0d253e3e…`). OTK is not reached:
the last Route B stopped at `verify`. The earlier handoff
`HANDOFF_20261211_THREE_MODEL_READING.md` is superseded for the run line.

## Closed

- Decision 74: `plan_run` says where a flow node's ports come from;
  `prove_version` copies an inner proof failure's fields.
- Decision 75: a closed guard schema is one with `enum` or `const`, named by
  the rows of `SCHEMA_KEYWORD_FORMS`.
- Decision 76: the unequal-lists draft is derived once; a mapped flow node's
  element outputs are found by the flow output they feed; three
  correspondences left `plan_run` prose for data room tables
  (`GROUP_CONCLUSION_RULES`, `WAIT_REASON_RANKS`, `MISSING_OUTPUT_REASONS`).
- Decision 77: `SANDBOX_CODE_FILE_NAME` names the code file an execution
  loads.
- Decision 78: an answer is written as JSON by `canonical_value_bytes`
  (decision 71's operation, now used by `surface` too).
- Decision 79: `ProducedOutput` and `EqualsFilter` are declared uses of
  `surface`; a variant a note tells apart is a direct import
  (SPEC_STANDARD 7).
- Factory: code-factory#371 took the hash of the whole `models.py` out of the
  draft reuse key. Checked on the last product run: only `surface` was
  generated, fourteen modules were reused.

## Where the last run stands

Route B `cabinet_kernel-route-b-20261212T132729Z`, verify run
`20261212_143325`: 168 command checks pass, 19 fail. `run_graph`, `effects`
and `sandbox_runner` are the drafts of the morning's full regeneration
(decision 76 changed `models` before #371).

Four causes explain 17 of the 19; each was read in the generated code, none
is repaired:

| cause | checks | module | where |
|---|---|---|---|
| A. The run's status tests every NodeExecution of the trace, not every node's conclusion, so a retried operation ends the run `failed` | 10 (`a09`, `a10` ×2, `a11` ×5, `a13_resolved_unknown_conclusion`, `a14_resume_resends_unreachable`) | `run_graph` | the status expression at the end of `plan_run` |
| B. An edge from a node concluded `skipped_by_guard` is `undecided` and is taken as not closing its port, so the flow output is `not_produced` | 4 (`a13`) | `run_graph` | `incoming` |
| C. The helper that gives a source another port knows `RecordedSource` and `MappedListSource` and treats a `ListElementSource` as the second | 2 (`a26`) | `run_graph` | `repoint` |
| D. The runner closes descriptors 1 and 2, so a function that prints is `crashed` | 1 (`a15_failure_detail_bounded_no_secret`) | `sandbox_runner` | before the code is loaded |

- A is partly decision 76's doing: after `GROUP_CONCLUSION_RULES` the notes
  give two rules for a run's success (the group conclusion of the nodes and
  `lets_run_succeed`). One home is owed (SPEC_STANDARD 15.4).
- B is a subset of `NodeConclusion` members written as prose, which
  SPEC_STANDARD 2 calls an allow-list: a table. With #371 a new row model no
  longer regenerates every module.
- C and D are behaviours no note states: a source keeps its variant when its
  port is replaced; what a function writes to standard output and error is
  accepted and discarded (A03 rule 6).

Not explained:

- `kernel_a15_spool_run_ceiling` failed in the last run and passed in the
  scratch replay before it. The disk was 90 % full during the run; not
  examined.
- The blocking `properties` gate: the determinism check of
  `canonical_values.array_schema` is skipped with `NonCanonicalValueError:
  Expecting value`, counted as an evidence gap. Probably the check's input is
  not JSON text; not examined.
- `focused_…` fails with the tests above.

## Open, the owner's

1. `plan_run`: split it, or repair causes A–C in its notes. Four sets of
   defects in two days, each in a new place; the paid microscope lens gave
   three generations with three shapes (`evaluate_graph` 535–744 lines).
2. The imports table holds 161 rejected note mentions of models, 37 in
   `surface`, on the ground "the code does not name it". The gate
   `imports_code_unused` asks every use to be named by the committed code and
   pushes authors that way; each rejection is true of one generation only
   (decision 79 records the class).
3. Factory: `python -m tools.slicer report --spec … --code-dir …` names
   undeclared imports the generated code uses and is run by no route. It
   named both symbols of decision 79.
4. `tools/owned_ops_scan.py` is on `main` (spec-workbench#273) and in this
   branch (#277). Whether the scan becomes a gate is undecided.
5. Still prose, named in decision 78: `handle_get_repair_view`'s
   continuation token has no model for its content; `plan_run` builds the
   JSON object of its unequal-lists `failure_detail` as text.
6. One `answer_request` note keeps the older wording on base64 and
   `model_dump_json`; changing it reopens the lint judgement on its list of
   handlers, which the owner confirms.
7. Release to the home server after OTK.

## How to work here

The order is the workbench MCP's, and it pays: decision 79 was written by
it and closed State 7 in one round; decisions 74, 75, 76 and 78 were not
and took two or three rounds each.

1. `factory_state`, then `workbench_state`.
2. `spec_standard` (index, §2, §7; §15 for data) before a note.
3. `design_provenance` for every name touched.
4. `find_value_homes` before a value, `resolve_data_address` before an
   address or a model name, `check_note_draft` before a note is written.
5. A table or a constant is written by `tools/design_data_room.py`
   (`create` / `set_constant`, `preview`, `apply --preview-digest`); a row
   model is declared in `60_model_closure_values.json` first.
6. `65_imports.json` is the author's table: `design_imports.py --draft`
   lists the candidates, `--coverage --json` names what to decide and gives
   the `current` hash of a stale scope. A use the committed code does not
   name needs `code_outdated`.
7. `design_notes.py --propagate`, `design_spec_projection.py --apply`,
   then the rounds `design_authoring_next.py` names, in its order.
8. `design_module_review.py refresh`, then
   `export_to_factory.py --fresh-worktree --check`, the PR, the export.

Tools worth knowing:

- `tools/owned_ops_scan.py` with `tools/owned_ops_scan.cabinet-kernel.json`
  (guide `tools/OWNED_OPS_SCAN.md`): prose that asks for a step an operation
  owns. Run it after any note on JSON.
- Factory `generation_microscope`: the static lens is free; the sampling
  lens is paid, writes into the real draft directory and is run before a
  route. Its chain-of-custody lens reports every `data_provider` table as
  absent although the candidates use them, and the static lens listed
  symbols of an older spec: two faults to report to its author.
- Factory `tools/gate_corpus.py check --output
  artifacts/gate_qualification.json`: Route B refuses to start after a
  change to a gate's inputs until it is run.

Reading a failed verify: copy `projects/cabinet_kernel/{cabinet_kernel,tests}`
to a scratch directory, make the copy's `surface.py` print the traceback
where it translates a failure, run pytest there with `--basetemp` and read
`kernel-*.stderr`. The product tree is never edited.

Things that cost time today:

- GitHub Actions do not start on code-factory (account billing): its PRs
  were merged without CI on the owner's word. spec-workbench CI works.
- A kernel verify leaves about 1.4 GB under
  `code_factory/verification_runs/cabinet_kernel`; the disk filled once and
  a run died at `verify` without a report. Two runs are kept
  (`20261212_121917`, `20261212_143325`).
- The Factory checkout is dirty with the generated kernel of the last run,
  by design; admission is checked in a fresh worktree, never by cleaning it.
- Kept outside git in the Factory checkout: `handoffs/function_evidence_366/`
  (the bytes of `canonical_values.json_depth`, `flows.prove_version` and
  `run_graph.plan_run` with their provenance, posted to code-factory#366)
  and `handoffs/route_manifests/` (a Route B manifest is overwritten by the
  next run).

Start with `python3 tools/design_authoring_next.py examples/cabinet-kernel`:
on 2026-12-12 it answers `stage9_factory_admission` with only FA008.

## Closed the same day: OTK 20261212_222450

Every cause above is closed and the kernel is promoted. Terminal OTK on
accepted spec `fbe77ed3` (workbench `2812cace`): verification
`20261212_222450`, 186/186 command checks, 200 gates PASS, properties pass
(14 determinism checks), control audit PASS, lineage equivalence proven.
The 19 generated files are in code-factory `main` (#379); the Factory
checkout is clean for `cabinet_kernel` again.

| cause | closed by |
|---|---|
| D, the runner closes descriptors 1 and 2 | decision 80 (spec-workbench#279, code-factory#373) |
| the audit hook given a descriptor number, a regression of 80 | decision 81 (#280, #374) |
| A, B and C in `run_graph` | decision 82 (#281, #376): one conclusion per node; `PORT_CLOSING_CONCLUSIONS` (row `PortClosingConclusion`) says which conclusion closes a port; a source keeps its variant |
| two A26 checks, hidden behind C | decision 83 (#282, #377): `advance_run` finds the next node's ports by node ids, as decision 74 says for `plan_run` |
| `a15_spool_run_ceiling` | code-factory#375: 600 s. The run takes about 230 s, about 160 of them in two canonicalisations of 89 MB of base64 per answer (decision 78, `canonical_values._reject_surrogates` loops per character) |
| `properties` | code-factory#378: a behaviour fixture gives `array_schema` a schema text, as `f345fe02` did for `parse_json_text` |

Open:

- The spool ceiling run is slow because of `canonical_values`, not the
  runner; speeding it up is a spec question.
- Splitting `plan_run` (open question 1 above) was not taken up; the four
  defects were repaired in its notes.
- The release to the home server is the owner's step
  (`platform/home_server/release.py build`, then `install.py` as
  `cabinet`).

Verify runs kept: `20261212_214632` and `20261212_222450`.
