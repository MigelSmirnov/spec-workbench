# Factory Admission Workbench — Stage 9

Stage 9 proves that one exact, committed Workbench specification can become the
accepted canonical specification of one Factory project. It does not generate
or deploy product code.

## Boundaries

- `factory_admission_workbench` owns read-only checks and the versioned report.
- `design_factory_admission.py` is the normative operator-facing gate.
- `export_to_factory.py` owns the explicit mutation and reuses the same gate.
- Factory Route B starts only after the handoff and is outside Stage 9.

The Factory bootstrap may normalize JSON whitespace. Admission therefore binds
semantic equality with the Factory canonical JSON hash and records both source
and target file hashes. Declared semantic test files remain byte-exact.

## Commands

```bash
python tools/design_factory_admission.py examples/<case> \
  --project <factory-project> --update-existing --json

python tools/export_to_factory.py --case <case> \
  --project <factory-project> --update-existing --check

python tools/export_to_factory.py --case <case> \
  --project <factory-project> --update-existing
```

`--check` and `design_factory_admission.py` never write to Factory.

`--fresh-worktree` (with `--factory-root` naming the main Factory checkout)
fetches `--factory-base` (default `origin/main`) and adds a worktree of it on a
new branch `agent/<project>-export-<source commit>` under
`code_factory_worktrees/` beside the checkout (`tools/factory_worktree.py`); the
export runs there, so FA008 sees a clean Factory whatever the main checkout
holds. After `--check`, or when the export fails, the worktree and its branch
are removed. A successful export keeps them and prints the commands to commit,
push and, after the merge, remove them. An existing worktree path or branch is
never reused: it is an error naming it. Until 2026-12-03 this worktree was made
and removed by hand for every export.
`--allow-dirty-source` admits nothing: under the fence a dirty checkout blocks
even when the flag is given; the flag only labels a run as diagnostic. A
`closure_gap_waivers.json` blocks admission outright — a waiver is a decision
nobody made.

## Checks

- `FA001` — committed, clean Workbench source;
- `FA002` — closed Stage 8.1 ledger with current slice hashes, when present;
- `FA003` — aggregate Workbench assembly readiness;
- `FA004` — byte-identical Workbench and Factory `SPEC_STANDARD.md` and
  `SPEC_STANDARD_INDEX.md`;
- `FA005` — PASS from the real Factory canonical validator, bound to the source;
- `FA006` — closed, byte-addressable semantic-test handoff, when declared;
- `FA007` — target create/no-op or explicit replacement authorization;
- `FA008` — Factory admission-tool fingerprints and checkout state.
- `FA017` — runtime carriers: no model whose every field is `object` crosses a
  function signature, and every repository lowered from
  `rules.persistence_backend` is reachable — named as the `local`
  implementation of an interface, mentioned by another contract, or constructed
  by the declared unit of work (`rules.sqlite_unit_of_work_backend`, an accessor
  or a bootstrap write, SPEC_STANDARD §6.12).

- `FA018` — the Factory's own local specifications: `normalize_spec.py` and
  `build_local_spec.py` cut every module in a temporary directory, the
  data/code seam is asked about every cut, and the Factory's reachability
  resolver is asked about the changed data addresses Route B will resolve. See
  `FACTORY_SLICE_WORKBENCH.md`.

- `FA019` — question rounds closed on the current texts: every state whose
  phase declares a `question_scope` (States 0–7) and that has a document is
  closed by `design_questions.py status` — every unit's latest round on the text
  it has now raised no open contradiction, and every other judged topic of it
  has the author's disposition (one round per change, owner decision
  2026-11-08; units closed by two clear rounds before then stay closed); State
  7 on the prompts this Factory
  builds for the generated modules. A state with no round blocks ("no question
  round yet"). The evidence lists, per state, the reason, the open units and
  the ref it was last closed at (`ask --since`). Explicit `--spec` admission
  has no design texts and reports not applicable. See
  `skills/spec-authoring/QUESTIONS.md`.

- `FA020` — the target Factory supports the source's `standard_version`.
  Version 2 is not applicable: every Factory accepts it. For a later version
  (3 is version 2 plus `ordered: true` on `kind: enum` and notes that address
  data only as `= models.X`, SPEC_STANDARD §15.3.1) the literal
  `SUPPORTED_STANDARD_VERSIONS` of the Factory's `tools/spec_version.py`, read
  without running Factory code, must name it, and the literal
  `NOTE_ADDRESSES_CLOSED_MIN_VERSION` must be an integer at or below it; a
  missing module or constant blocks. An older Factory would refuse the
  specification at validation; one that ignored the flag would drop the enum
  order silently, and one without the note constant would accept the
  `= rules.*` / `= config.*` notes v3 refuses.
- `FA021` — every standard backend the source declares in `rules` that owns a
  fixed set of module functions (`ModuleContracts` in
  `tools/standard_backends.py`, today `keyed_file_spool_backend`) owns exactly
  the functions the target Factory emitter writes: the keys of its
  `REQUIRED_CONTRACTS` and `OPTIONAL_CONTRACTS` literals, read without running
  Factory code, equal the Workbench mirror the notes gate exempts from notes.
  A missing emitter or a different table blocks; no such backend is not
  applicable.
  `sqlite_unit_of_work_backend` (§6.12) is not in its scope: it owns classes,
  not a function table. The notes gate exempts every declared contract of the
  classes its IR wires, and the emitter writes each of them or refuses the IR
  (exact module ownership, every transaction method delegated or listed
  unbacked); the Factory validator runs that emitter at `FA005`.
- `FA023` — a source that declares `rules.record_construction_backend`
  (SPEC_STANDARD §6.13): the builders module `wiring.module` owns exactly the
  `constructions` keys (no other module owns one of them), and the target
  Factory has `tools/generate_record_construction_draft.py` whose literals
  `RULE_KEY` and `EMITTER` name this backend and the source's emitter, read
  without running Factory code. The closed form itself is judged by the
  Factory validator at `FA005`. No such backend is not applicable.
- `FA024` — every function the Factory can call from its contract alone is
  decided: `determinism` true or false in `60_data_closure.json`, or excluded
  in `72_behavior_checks.json` with a closed reason (state its answer depends
  on, inputs the Factory cannot build, or a result that compares by identity);
  no `true` on a function
  the Factory cannot call; and at least one check remains for the Factory's
  required properties and determinism gate (`tools/design_behavior_checks.py`,
  recomputed as `FA022` is). Explicit `--spec` admission is not applicable.
- `FA025` — no note of the case carries data the notes lint blocks
  (`tools/notes_authoring/lint.py`, L2–L6; report `tools/design_notes_lint.py`),
  recomputed strictly: sources that do not project or a lint that cannot run
  block. The State 7 notes gate carries the same findings. Owner's decision
  2026-12-08: the lint was a report, rounds wrote `80_notes.md` around it, and
  cabinet-kernel was exported with 209 blocking findings. Explicit `--spec`
  admission is not applicable.

`FA019` exists because a late decision passed every other check. On
2026-10-10 Cabinet Kernel decision 25 added a note allowing pydantic to a
module whose IMPORTS list held none, and decision 26 rewrote States 3–5; no
round was asked about either, assembly and admission passed, and Route B
stopped twice (`unknown_top_level_import`, then nothing had re-closed States
3–5).

`FA017` is unconditional on purpose. `FA010` and the port gates before it react
to an interface the author chose to write; a case with no interface at all makes
each of them report "not applicable", and the first Cabinet Flow runs were
admitted that way with the store, the secrets and the channel credential hidden
behind `payload: object`. The generator then kept records in module-level dicts
and never reached the emitted repository. The check reads only the projected
spec and names the carrier and the functions that use it.

Only `READY_TO_EXPORT` authorizes export. A successful export writes
`spec_workbench_factory_admission.json`, `spec_workbench_validation.json`,
`spec_workbench_handoff.json`, and the Factory-compatible accepted
`spec_editor_manifest.json` under the project's `specs/working/`. The historical
manifest name represents accepted deterministic spec lineage; its producer and
route identify the external Stage 9 handoff rather than `spec_ops`.

For an existing target, export derives removed modules from the previous
canonical spec's `module_functions` and the new source. It calls the target
Factory's `spec_ops_apply.remove_module_artifacts` for those modules, preserving
that owner's artifact paths and file hashes in `change_summary.artifact_cleanup`
beside `change_summary.removed_modules`. A missing helper, malformed receipt or
incomplete cleanup blocks accepted lineage. Only generated/spec-derived
artifacts covered by the Factory helper are removed; deployed product files
remain the responsibility of the Factory deploy route.

`--check` previews the same cleanup with `apply=False` and does not delete files.
Uncarried removals remain owed across exports; a reintroduced module is excluded
from cleanup. Both working and tracked acceptance receipts carry the result.

## Verification impact (advice)

`export_to_factory.py` compares the Factory's accepted spec with the one being
exported (`tools/verification_impact.py`) and lists the project's verification
files that name what changed: removed functions and changed signatures (a
method by its name), removed and changed models, the dropped or retyped fields
of a changed model (only in a file that also names the model: `status` alone is
everybody's), removed and changed backend constants, added, removed and changed
runtime environment variables, and whatever a module stopped exporting.

The files read are those `verification/configs/<project>.yaml` names, every
verification module or JSON file those name in turn (by path, import or bare
stem, as `importlib.import_module("…")` and witness matrices do), and the JSON
files beside the canonical spec but the spec itself (`behavior_fixtures.json`).
Without a verify config only the latter are read, and the report says so.

`--check` puts the report under `verification_impact` in its JSON and prints
the file list to stderr; an export prints it after the receipts. It is never a
gate: the files belong to the Factory and are updated there before verify. A
first export has nothing to compare (`not_applicable`).

On 2026-12-02 Q32 (client-portal, Registry v2) changed `ProjectValidationResult`
and removed `list_active_projects`; the fixtures and the Registry stubs were
found stale only by a full verify after generation (code-factory `80b0ef02`,
`efd43978`: 13 files). Run on the Factory as it stood before those repairs, the
report names 10 of the 13, and 3 more that name the changed `RuntimeSettings`
but needed no repair. It misses the witness cases and their matrix, which speak
the Registry protocol in string literals (`"/projects/{id}/context"`) that no
spec name carries, and `client_portal_derived_views_uow_check.py`, repaired in
the same commit for another reason.

## Completion

Stage 9 is complete when the Factory canonical JSON is semantically identical
to the validated source, semantic tests were copied byte-exact, receipts bind
the source commit and both repositories' hashes, and Factory state reports that
exact accepted specification as the input to Route B. Terminal OTK is not a
Stage 9 requirement.
