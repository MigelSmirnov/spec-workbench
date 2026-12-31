# Notes Propagation Workbench

State 7 Markdown is the authoring source. `global_spec.json` is the assembled
Factory input and must be updated last.

`design_notes.py --propagate` deterministically carries changes from canonical
inline notes in `80_notes.md` into `global_spec.json["notes"]`. It does not
rebuild the complete notes array from every `80_notes_*.md` file because modular
files may use context-dependent shorthand whose assembled scope is not
reversible from the Markdown alone.

## Commands

While `80_notes.md` has uncommitted changes relative to `HEAD`:

```bash
python tools/design_notes.py examples/<case> \
  --propagate --base-ref HEAD --check

python tools/design_notes.py examples/<case> \
  --propagate --base-ref HEAD
```

When the State 7 source change is already committed:

```bash
python tools/design_notes.py examples/<case> \
  --propagate --base-ref last-sync --check

python tools/design_notes.py examples/<case> \
  --propagate --base-ref last-sync
```

`last-sync` is the last commit that changed the assembled notes. Against `HEAD` a
committed removal is reported as `in_sync` while the note stays in
`global_spec.json`. Any other Git revision may be named instead.

Several changed notes of one scope and class cannot be paired one by one. With
`last-sync` the whole list is then replaced, if the State 7 gate is ready and the
replacement deletes only notes `80_notes.md` held at that commit; otherwise the
run blocks with `ambiguous_scope_class_match`.

Propagating twice before a commit is safe. The second run finds the notes the first one wrote
and that are no longer in `80_notes.md` (a rewritten or removed note) and blocks on them with
`stale_propagated_note`. To delete them in the same run, add `--prune-stale`:

```bash
python tools/design_notes.py examples/<case> \
  --propagate --base-ref HEAD --prune-stale
```

## Safety model

The propagator:

- parses only canonical `scope: [CLASS] text` lines from `80_notes.md`;
- derives exact additions, removals, and replacements from the selected Git
  base revision;
- preserves assembled notes not owned by that canonical source;
- matches modal-only rewrites by normalized text;
- may replace assembly-only dependency bindings only when every conflicting
  candidate is already proven invalid by the notes dependency checker and the
  replacement is valid;
- fails closed on ambiguous same-scope/class matches;
- blocks on a stale propagated note: one that is in the assembled notes but not in the
  assembled notes at the base revision, is in neither the base nor the current canonical
  source, and has a scope/class the canonical source owns. `--prune-stale` deletes such notes
  instead. An assembled note added since the base under a scope/class the canonical source
  does not own is left alone;
- verifies that every current canonical note occurs exactly once after the
  proposed propagation;
- refuses a change that would increase Factory callable-coverage or dependency
  binding blockers.

`--check` never writes. It exits nonzero when propagation drift exists so it can
be used in CI. A blocked propagation is an operator/design issue and must not be
forced through by editing `global_spec.json` manually.

## Boundary

This tool updates only `global_spec.json["notes"]`. It does not:

- invent or rewrite note semantics;
- lower modular shorthand into qualified notes;
- change contracts, models, rules, router data, or module ownership;
- refresh Stage 8.1 slice hashes or review status;
- run assembly verification or Factory admission.

After propagation, run the notes language diagnostic, aggregate assembly gate,
and the required Stage 8.1 re-review/lineage refresh before Factory admission.
