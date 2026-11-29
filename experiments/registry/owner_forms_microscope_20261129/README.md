# owner_interface: how the generator writes the owner's form fields (2026-11-29)

Research evidence, not a gate. Kept to design regression tests for the owner's
forms (`OWNER_ACTION_FIELDS`, M35) and to measure the next note against.

## What was sampled

Factory `generation_microscope.py --runs 10` on module `owner_interface` of the
accepted Registry spec `62ba1021` (Workbench `agent/registry` @ `3d2b1d72`),
provider Codex CLI `gpt-5.6-sol`, medium effort. All ten candidates passed the
generation gates (`microscope_report.json`: pass rate 10/10, ten distinct shapes).
`candidates/route_b_62ba1021.py` is the candidate Route B deployed for the same
spec (verification `20261129_151457` failed A19).

## How each candidate was judged

`harness.sh <candidate.py> <label>` copies the last built Registry tree
(`projects/registry/build/` of the Factory line), puts the candidate in place of
`owner_interface.py`, and runs the semantic tests A13, A16 and A19 with
`test_probe_forms.py`, seven probes of what the owner can give from a page:

| probe | what it asks |
|---|---|
| p1 | the upload page offers a form whose `import_choices.picks.0.project_id` is a project of the file |
| p2 | the mapping page offers each pick's display name for the owner to type, filled, with each pick's id |
| p3 | the mapping page offers a v1 customer value with its name for the owner to type |
| p4 | the import's confirmation step form carries the picks, upload number, file digest and confirmation value |
| p5 | the project list offers `create_project` with editable facts and a hidden request id |
| p6 | the customer list offers `record_customer` with an editable name |
| p7 | a project card's `correct_project` form arrives filled with the card's facts |

The paths in `harness.sh` are the session's scratch and the Factory line; adjust
`S` and `REG` to rerun. `results.txt` is its output for the eleven candidates.

## What the generator chooses between

The whole failure is one step: from an `OWNER_FORM_FIELDS` row name holding the
position mark (`import_choices.picks.#.project_id`) to the concrete fields of a
value. Probes p1–p4 and A19 pass or fail together.

| what the candidate does | candidates | outcome |
|---|---|---|
| walks the value through `model_items` along the row's path parts, every position of a tuple at the mark, names the field by `_write_form_path` | 01, 07, 08 | works (01 and 07 pass all 39; 08 misses p5) |
| writes the row's name as it stands, the mark inside the field name | 02, 03 | fields named `import_choices.picks.#.…`, empty, unreadable |
| looks the value up by the row's name text, finds nothing, writes nothing | 09, 10, route_b_62ba1021 | empty forms |
| takes the rows of another action (`presented_credential` in the import form) | 06 | wrong fields |
| no form, or a page that raises | 04, 05 | the import itself fails (A16) |

Separate, rarer: `create_project` without fields (p5) in 02, 03, 06, 08.
`correct_project` not filled (p7) in 03 and 05.
