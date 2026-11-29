# Review — INPUT_COVERAGE_REPAIR_EXECUTION_PLAN.md

Status: review of a proposed experiment; not methodology, not a gate, not a product decision.
Reviewed: `experiments/registry/INPUT_COVERAGE_REPAIR_EXECUTION_PLAN.md` at `agent/registry` 937bd2c, against `main` 18faee3 (main is fully contained in the branch).
Date: 2026-11-29. Scope: read-only. No file of the case or of the shared tooling was changed.

## Verdict

The plan is sound in its safety model and accurate about the existing tool APIs. It is not ready to execute as written, for two reasons:

1. It describes M35 / `OWNER_ACTION_FIELDS` as a proposal, while the branch it lives on has already accepted and populated it. Several examples, the illustrative policy grant and one stated principle are stale as a result.
2. On Registry there is no structured evidence of which fields an action consumes. Under the plan's own proof rule, P2 can generate no proven row and the P3 executor has nothing real to apply.

Recommendation: amend the plan (section "Required amendments"), then run P0 and P1. Make finding F2 an explicit go/no-go decision at the end of P0. Do not start P2/P3 before that decision.

## What was checked and held

| Check | Result |
| --- | --- |
| Links in sections 1 and 8 | 44 of 44 resolve (34 on `main`, 10 on `agent/registry`), plus the relative link to the prototype. |
| `design_editor.py` | `plan_edit`, `plan_sibling`, `render_unified_diff`, `apply_plan` exist. `plan_edit` accepts `replace-section`, `append-section`, `insert-section`, `replace-item`; Markdown only, byte-locality asserted. |
| `authoring_form.py` | `read_set`, `revision`, `changes`, `require_current`, `will_write`, `return_address` exist. `read_set` uses `Path.relative_to(case)`, so the plan's warning about inputs outside the case is correct. |
| `design_enum_map.py` | Accepts an existing table only when `key == [single_field]`. The plan's "not an executor for composite keys" is correct. |
| SPEC_STANDARD §6.10 | Version 2 of `record_tuple` already defines `key` as a non-empty list of row-model fields, so a composite key is in the language. §15.2 holds the "correspondence over a taxonomy" text the plan cites. |
| Prototype baseline | `node experiments/registry/registry_input_inventory.mjs examples/registry/global_spec.json` reproduces 32 actions, 44 codec rows, 41 value leaves, 67 candidate pairs; no missing value codec, no unknown codec path. |
| Seed sources in section 8 | A03, A12, A13, A15, A16 and R0-84 exist in the files the plan names. |
| Test suite | `python -m pytest -q --ignore=tests/test_workbench_mcp_state.py`: 1777 passed, 20 skipped, 1 xfailed. |
| Branch rule | `tools/input-coverage` from `main` matches `tools_ownership_check.py` and CLAUDE.md. |

## Findings

### F1 — M35 is accepted; the plan treats it as a proposal (blocking for the plan text)

Evidence on the branch:

- 14da0bd "OwnerActionField is State 1's M35", b35162a "an owner action's form holds the fields OWNER_ACTION_FIELDS names", 937bd2c "State 1 closed on M35 (no blocking topic)".
- `01_models.md` holds `## Model M35 — OwnerActionField` with fields `action: OwnerAction`, `field: str`, `source: OwnerFormSource`.
- `OWNER_ACTION_FIELDS` is a `record_tuple` with `row_model: OwnerActionField`, `key: ["action", "field"]` and 68 rows: 49 with source `owner`, 19 with source `page`.

Consequences for the plan:

- Section 4's example `markdown.insert_sibling (anchor M34, new key M35 …)` and section 3's grant of `record_tuple.add_rows` on `OWNER_ACTION_FIELDS` describe work that is done.
- Section 8, "A missing M35 row is never a proof of page source", now conflicts with the accepted M35 text, which says a field no row names for an action is no field of that action's form or link. The plan's caution was right for a proposal; for an accepted closed table the engine must treat absence as a declared fact and check it, not ignore it.
- Section 3's binding has no role for the `source` column or for its vocabulary (`OwnerFormSource`: `owner`, `page`). Section 5's origin taxonomy (user entry, page/context, system generated, forwarded) is wider than the two declared members; the binding has to map one onto the other explicitly.
- "Do not infer M35 accepted from this plan" should become "M35 is accepted as of 14da0bd; re-verify at execution".

### F2 — No structured consumer evidence on Registry (blocking for P2/P3)

- Contracts are signature strings, for example `create_project`: `(transaction: StoreTransaction, request_id: str | None, facts: GivenProjectFacts, instant: datetime) -> ProjectCardOutcome`.
- `notes_workbench/note_parser.py` splits a note into scope, class and text. Nothing parses the arguments of a call.
- The relation action → operation → value fields exists only in `[ORCHESTRATION]` prose, for example "For the LIST_PROJECTS member … it MUST call list_projects with the values' list_choice".

Section 5 states that prose extraction is candidate-only and never upgrades to proof. Applied to Registry, the consumer side is therefore entirely candidate. P2's "generate proposed rows from proven relations" yields nothing, and P3 builds an executor that only synthetic fixtures can exercise.

The plan does foresee this in general terms ("report missing structured evidence and propose minimal authoring-time declaration"). It should be promoted from a clause to a decision: P0 ends with either (a) a named minimal structured declaration of action → operation → argument bindings, routed to its owning state, or (b) an explicit statement that Registry stays report-only and P2/P3 are justified by other cases.

### F3 — The accepted table equals the heuristic output plus one row (regression design)

Comparing the prototype's 67 candidate pairs with the 68 table rows: 67 are common, none is prototype-only, and the single table-only row is `sign_in / presented_credential`. An engine validated by agreement with this table on the same notes proves nothing about the defect class. Section 7's "add regression fixtures for the defect class, not just current names or 67" is the right instinct; the plan should say outright that Registry cannot serve as the positive control and that the synthetic case must carry planted defects of every finding code.

### F4 — One `value_root` is not enough (binding schema)

`presented_credential` is declared in `OWNER_FORM_FIELDS` with carrier `request`; every other field of `OWNER_ACTION_FIELDS` is under carrier `values`. A binding with only `value_root: OwnerRequest.values` makes the engine report a false `unknown_field_path` for the sign-in row. The binding needs a role for the codec's `carrier` column and one root per carrier member.

### F5 — The table has no confirmation stage (model gap, owner question)

- `CONFIRMED_OWNER_ACTIONS` maps four actions; `show_confirmation` has no row in `OWNER_ACTION_FIELDS`.
- `erase_project / erasure` and `erase_audit_entries / erase_before` carry source `owner`; the nine `confirm_import` rows carry `page`.
- M35's Meaning says the page gives "every value a confirmation step carries (A13 rule 6)".

With the key `[action, field]` a field has one source per action, so "owner gives it at collection, page carries it at the shown step" cannot be read from the table. Section 5's three-stage model must be derived from `CONFIRMED_OWNER_ACTIONS` plus accepted rules, and the plan should say which. Whether the two `owner` rows are a defect is for the Registry owner; the engine should surface them as candidates, not judge them.

### F6 — Smaller points

- **Existing `inputs` lens.** `value_flow_workbench.lenses.inputs` judges scalar arguments of constructing functions. On the pushed Registry head it reports 0 of 0, and `carriers` reports 35 models without named facts. The reusable part is `case.load` and the model index, not the lens; section 1 should say so to avoid a forced fit.
- **Where binding and policy live.** The plan does not say. If they sit in `examples/registry/`, the agent that runs the repair can also edit the policy, and `tools_ownership_check.py` does not stop it. "Changing policy must itself be separately authorized" needs a mechanism: for example the policy digest inside the reviewed token, plus a rule that a commit touching the policy is never produced by the tool.
- **Who issues `--reviewed`.** `design_state2_form.py` binds the token to a separate reviewer (`--reviewer`); `design_enum_map.py` has no token. Section 6 mixes both without naming the role. As written, the agent that previews can also apply.
- **Absent targets in the read set.** `read_set` digests existing files only. Recording "must not exist" needs an extension of the shared helper or a wrapper; either is a change on `main` and belongs in P2's deliverables.
- **Test environment.** `tests/test_workbench_mcp_state.py` fails to collect with `mcp` 2.x (`FastMCP` renamed), and the repository pins no version. "Run full Workbench tests" in P1 should name the expected environment or the pin.

### F7 — One table executor, owned by the data room (added 2026-11-29, after reading PRs #209–#214)

The plan's P3 introduces `record_tuple.add_rows` for composite keys inside a new `repair_workbench`. The author interface merged on 2026-11-27 already has a table form with the full lifecycle, `design_enum_map.py` (#209), and a read-only finder that hands the author its ready call, `find_enum_lookup.py` (#212). That form accepts only a single-key table of two enum columns (`old.get("key") == [key]`), so it could not take `OWNER_ACTION_FIELDS`: composite key `[action, field]`, three columns, one of them `str`. The table was written by hand, and the rule its rows follow settled in the prose of M35.

Two writers for `record_tuple` would diverge in row-model identity checks, reader listing and import trials, all of which live in `design_enum_map.py` today. The composite-key executor should be built once, as an extension of the data room's table form, and the repair plan should dispatch to it as one of its whitelisted executors. `docs/AUTHORING_ROOMS_HANDOFF_20261127.md` already states the boundary: each room owns its forms and the conversion of answers into an edit; CLI and MCP call one operation.

A related scope note. `docs/STATE1_AUTHORING_HANDOFF_20261127.md` proposes a door question for row models: does the row have product meaning, or is it only read from a constant. `ConfirmedOwnerAction` and `OwnerActionControl` took the second route and are declared in the closure only; `OwnerActionField` became State 1's M35. If M35 is trimmed or re-routed, the statements this review cites from it in F1 and F5 (absence of a row; what the page gives) move to another state, and the plan's evidence addresses in section 8 must follow them. That routing is the author's and the reviewer's decision, not the tool's.

## Baseline caveat

The branch has moved since this review was written: it was checked at 937bd2c and the head is now past round 76 of State 1 and round 41 of State 7. Nothing here was re-verified on the newer head.

On the pushed head of that time, `python tools/authoring.py next registry --json` reports phase `state2_rules_decisions`, blocked, with 111 open State 2 items. The owner states that State 2 has no blocking topic locally and that this work is not pushed yet. P0 must therefore record its baseline after the push; every count in this review that depends on files 50/60/70/80 may move.

## Required amendments before execution

1. Rewrite the M35 passages (sections 3, 4, 8) for an accepted, populated table; replace the illustrative grant and the `insert_sibling` example with ones that are not already done.
2. Add to the binding: codec `carrier` column with a root per member, action-field `source` column with an explicit map to the origin taxonomy, and the key columns of each table.
3. Add a P0 exit decision on structured consumer evidence (F2), with both outcomes spelled out.
4. State that Registry is a consistency case and the synthetic case is the positive control with planted defects (F3).
5. Name the source of the confirmation stages (F5).
6. Fix the location and change control of binding and policy, and the role that issues the review token.
7. Narrow the reuse claim for `value_flow_workbench` to model loading.
8. Move the composite-key table executor out of `repair_workbench` into the data room's table form (F7); the repair plan dispatches to it. Add the two handoff documents of 2026-11-27 to section 1.

## Reproduction

```bash
git switch agent/registry
node experiments/registry/registry_input_inventory.mjs examples/registry/global_spec.json
python tools/workbench.py show registry
python tools/authoring.py next registry --json
python tools/design_value_flow.py examples/registry --coverage
python -m pytest -q --ignore=tests/test_workbench_mcp_state.py
```

The table comparison in F1, F3 and F4 reads `rules.data_provider_backend.constants` of `examples/registry/global_spec.json`: `OWNER_ACTIONS`, `OWNER_FORM_FIELDS`, `OWNER_ACTION_FIELDS`, `CONFIRMED_OWNER_ACTIONS`.
