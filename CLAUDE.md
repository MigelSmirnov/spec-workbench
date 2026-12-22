# Spec Workbench — agent entry point

Three commands, in this order. Do not search the repository, scan branches, or
choose tools from memory or filename prefixes.

```bash
python tools/workbench.py list            # curated projects + pipeline-resolved phase
python tools/workbench.py show <project>  # ref, path, phase, reading list, read order
python tools/authoring.py next <project> --json
```

`authoring next` returns:

- `phase` — the first not-ready authoring phase;
- `action` — the gate tool and args the pipeline will run;
- `findings` — deterministic blockers to resolve;
- `read` — the methodology documents that apply to this phase;
- `accepted_line_warning` — set when the case is not on the specification its Factory project accepted. Stop and
  settle that first: everything else in the answer describes an outdated case.

After an edit on the canonical local branch, run `python tools/authoring.py local <project> advance`: it does the
steps a tool may do (projection, propagation of notes) and returns the next step that needs you. It commits nothing.
`--rounds` also asks the question rounds and judges, which spend the model's quota: use it when the owner agreed to that.

For actual author edits on the canonical local branch, use `python tools/authoring.py local <project> next`; its `rooms` field opens the registered forms in that same working copy. See [local authoring rooms](tools/AUTHORING_ROOMS.md).

Read `AGENTS.md` and the documents in `read`. Nothing else is required before
acting on a phase. `PROJECT_INDEX.json` is the only source of project identity;
`skills/spec-authoring/authoring_sequence.json` is the only source of ordering
and per-phase reading. Future MCP wrappers call `tools/authoring_pipeline.py`
and must not implement a second sequence.

`ARTIFACTS` / `Artifacts:` in `workbench.py` output is a file-layout hint
(highest numbered design file, `global_spec.json` present). It is not the
authoring phase; an assembled project can still be blocked at State 7.

External plugin operations named `list_projects` (Cabinet, Registry, Factory)
are unrelated application data, never Spec Workbench project navigation.

`python tools/workbench.py status` is repository/index diagnostics only.

Generic tooling (`tools/`, `tests/`, `skills/`, `.github/`, `PROJECT_INDEX.json`)
changes only on `main` via a `tools/<topic>` branch. Project branches
(`agent/<project>`) own `examples/<project>/` and `experiments/` only.
