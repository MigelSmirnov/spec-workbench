# Handoff 2026-12-09 — K-18 to K-21 (processes, labels, map in step, flow node)

Branch `agent/cabinet-kernel-process-catalogue`, draft PR #261 into
`agent/cabinet-kernel`. Server request: `SERVER_REQUEST_20261206_PROCESS_GRAPH.md`.
The PR checklist is the status; this file says where to start.

## Closed

- States 0-5 by question rounds (State 1 round-87, State 2 round-225, State 3
  round-197, State 4 round-171, State 5 round-213).
- State 6 by its lints: `design_stage6_contracts.py --lint` 337/337, identity
  and closure gaps 0. Decisions 60-67 in `60_contracts.md`. State 6 question
  rounds were not run: 35 of their units are decisions 1-59, never reviewed by
  a round; that review is separate work.
- Owner, 2026-12-09: the server's store is read as it is, not migrated
  (decision 67, M19, A24 rule 5, Required test 8).

## Next, in this order

1. Context rounds for State 3, then State 4. The fixes of State 1 round-85
   (`d4356cf6`) and round-86 (`03e99bc5`) changed State 1-2 texts after
   State 3 closed at `11a08424`, so `design_authoring_next.py` holds
   everything after State 5 until the round:
   `python3 tools/design_questions.py ask examples/cabinet-kernel --state 3 --since 11a084240c2b29fe53929bb7bb01100b47ae5ead`.
   Then rerun `design_authoring_next.py`; it names the State 4 round if one
   is needed.
2. State 7 notes for the new functions (`design_notes.py --gate` lists 19):
   `processes`, `catalogue`, `flows.read_flow`, `flow_effect_class`,
   `page_flows`, `version_effect_class`, `functions.page_slots`,
   `runs.runs_of_flows`, `store.classes_of_digest`, six `surface` handlers.
   Take the rules of the stage from `design_authoring_next.py` once it names
   State 7 (its `read` and `ask` lines) and the standard from the workbench
   MCP `spec_standard`; do not write notes from memory of an earlier case.
3. Store: tables for ProcessRow, ProcessVersionRow, ProcessActivationRow,
   LabelSetRow in `70_persistence_closure.json` (their methods get
   `StoreRepository` notes); `enclosing_nodes` column of standing grants; the
   FLOW_ID / SLOT_ID selector cases for `page_flows` / `page_slots`; the
   decision-67 reading in the record codec and `content_identity` notes.
4. `70_data_provider_closure.json`: `flow_expanded_nodes_max` (A20, 4096),
   MCP catalogue rows, tool schemas, OPERATION_ACTORS rows.
5. Revised notes for A26/K-20: `prove_version` (flow node phase 1, ceiling,
   several map_over ports, boundary classes), `plan_run` (expansion,
   node-path order, unequal lists), `start_run` (pins by path, named
   versions), grants by path in `effects`, `record_change` positions.
6. Close State 4 reachability (14), behaviour checks (16), imports closure;
   State 2 witnesses for A24-A26 in Factory
   `verification/configs/cabinet_kernel.yaml`.
7. Export to Factory, `verify_workbench_handoff`, `route_b_plan`, Route B,
   release to the server.

Start with `python3 tools/design_authoring_next.py examples/cabinet-kernel`
and `python3 tools/design_diagnose.py --case examples/cabinet-kernel`. After
any State 1-2 text change, States 3 and 4 need a context round
(`design_questions.py ask --state 3`).
