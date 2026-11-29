# Execution plan — project-independent Input Coverage and governed repair
     
Status: proposed experiment / implementation brief; not accepted methodology, not a product decision, not a gate.
Location: experiments/registry/ on agent/registry. Intended shared implementation branch: tools/input-coverage, based on current main. Review and merge shared changes into main before consuming them in a project branch.

Revision 3 (2026-11-29): incorporates [review F1–F7](INPUT_COVERAGE_REPAIR_EXECUTION_PLAN_REVIEW.md), including the data-room ownership correction added in 833340a. P0/P1 remain report-only. The P0 consumer-evidence decision is a prerequisite for P2/P3. No product edit is authorized.

## 0. Objective and operating rule

Turn the Registry inventory experiment into a generic Workbench capability that detects missing value paths across input surfaces and prepares or applies only explicitly authorized, mechanically justified repairs. The author decides semantics; Workbench performs enumeration, consistency checking, impact analysis, patch preparation and mechanical writes. The human/agent author must not be asked to rebuild inventories by hand.

Registry is the first real consistency case, not the architecture or independent positive control. A second unrelated synthetic case must exercise the same engine with different identifiers and a different surface, with independently authored structured evidence and planted defects. HTML, HTTP, CLI, MCP or other surfaces are supported only to the extent that their structured evidence is actually available; no claim of universal semantic inference.

No runtime SPEC_STANDARD change, no product-specific executable gate, no new normative product rules invented by the tool. No changes to Registry models/decisions as part of this tooling task. If a project needs a new semantic declaration, surface an obligation and return it to its owning state.

## 1. Read these existing implementations before writing code

Use the current main implementation as the authority for tool APIs, not a guessed API or this plan's proposed names. Links intentionally point to the shared branch; use the Registry branch for the experiment and case evidence.

| Existing component | Integration role |
| --- | --- |
| [README / ownership and authoring navigation](https://github.com/MigelSmirnov/spec-workbench/blob/main/README.md), [PROJECT_INDEX.json](https://github.com/MigelSmirnov/spec-workbench/blob/main/PROJECT_INDEX.json) | Resolve canonical project; root tools/tests/skills change via tools/* branches to main. |
| [Registry diagnostic prototype](registry_input_inventory.mjs) | Read-only reference, regex limitations, baseline and regression seeds. Keep runnable until parity is verified. |
| [design_value_flow.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_value_flow.py), [VALUE_FLOW_WORKBENCH.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/VALUE_FLOW_WORKBENCH.md), [value_flow_workbench](https://github.com/MigelSmirnov/spec-workbench/tree/main/tools/value_flow_workbench) | Reuse value_flow_workbench.case.load and the model index as applicable, not lenses.inputs: that lens judges scalar arguments of constructing functions, not surface/action bindings (Registry review observed 0/0). Choose a distinct lens or package after P0; do not force a fit. |
| [design_index.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_index.py), [DESIGN_INDEX_WORKFLOW.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/DESIGN_INDEX_WORKFLOW.md) | Structural addresses, exact source spans and navigation evidence; lexical mentions do not imply semantics. |
| [design_editor.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_editor.py) | Markdown executor: plan_edit, render_unified_diff, apply_plan, plan_sibling. Byte-preserving single-splice, structural re-index/rollback. Do not duplicate editor or pretend it is a multi-file transaction. |
| [authoring_form.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/authoring_form.py), [AUTHORING_FORMS.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/AUTHORING_FORMS.md), [tests/test_authoring_form.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tests/test_authoring_form.py) | Mandatory shared write lifecycle: read_set, revision, preview, stale check, exact reviewed apply, return address, idempotence. Extend the common tests. |
| [design_state2_form.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_state2_form.py) | Separate-reviewer preview/accept workflow; a digest or self-declared reviewer name is not authentication. |
| [design_enum_map.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_enum_map.py) ([PR #209](https://github.com/MigelSmirnov/spec-workbench/pull/209)) | Existing data-room table form for two enum columns with a single key. Generalize its implementation through a single data-room-owned record-tuple operation (composite keys and supported scalar/member columns). Preserve the current CLI and behaviour as a specialization; share identity checks, reader listing, import trials, preview and apply. No second record_tuple writer in repair_workbench. |
| [find_enum_lookup.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/find_enum_lookup.py) ([PR #212](https://github.com/MigelSmirnov/spec-workbench/pull/212)) | Read-only finder returning a ready table-form call; use the same discover-to-form pattern for input-coverage findings. Existing finder handles only single-key enum lookups; do not pretend it already supports composite keys. |
| [AUTHORING_ROOMS_HANDOFF_20261127.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/docs/AUTHORING_ROOMS_HANDOFF_20261127.md) | Each room owns its forms, validation and conversion of answers to edits. Common entry/dispatch preserves working-copy identity and return address. CLI and MCP call the same operation; start with local CLI, not remote writes. |
| [STATE1_AUTHORING_HANDOFF_20261127.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/docs/STATE1_AUTHORING_HANDOFF_20261127.md) | Route a row model according to whether it has independent product meaning or is only a technical constant-row shape. Owner/reviewer decides, not the repair tool. Preserve accepted identity and source authority across routing. |
| [design_stage6_data.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_stage6_data.py), [DATA_CLOSURE_WORKBENCH.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/DATA_CLOSURE_WORKBENCH.md), [identity_workbench](https://github.com/MigelSmirnov/spec-workbench/tree/main/tools/identity_workbench), [model_closure_validation.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/model_closure_validation.py), [design_imports.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_imports.py) | Structured closure ownership, typed model identity, data placement, validation and imports. File names containing 60 do not alone establish semantic State 6. |
| [design_stage5.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_stage5.py), [design_stage5_exposure.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_stage5_exposure.py), [design_stage6_contracts.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_stage6_contracts.py), [design_notes.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_notes.py) | Existing public operation, exposure, contract and notes evidence; use stage owners rather than inventing independent parsers. |
| [design_field_closure.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_field_closure.py), [design_closure_gaps.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_closure_gaps.py), [design_record_construction.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_record_construction.py) | Neighbouring diagnostics and typed source/sink checks. Avoid duplicate findings and divergent type grammars. Candidate future repair producers. |
| [design_router.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_router.py), [design_routes.json](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_routes.json) | Advisory read-only workflow routing; not an executor. A future route may expose the new lifecycle, without turning router into a writer. |
| [obligations.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/obligations.py), [OBLIGATIONS.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/OBLIGATIONS.md) | Read-only frontier projection; later project unresolved findings as obligations with evidence and owners, not a second persisted obligation registry. |
| [design_spec_projection.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_spec_projection.py), [design_assembly.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_assembly.py) | Existing deterministic projection and assembly verification. Never patch global_spec.json as normative source. Projection must fail closed if not ready. |
| [authoring_sequence.json](https://github.com/MigelSmirnov/spec-workbench/blob/main/skills/spec-authoring/authoring_sequence.json), [design_authoring_next.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/design_authoring_next.py), [project_extensions.py](https://github.com/MigelSmirnov/spec-workbench/blob/main/tools/project_extensions.py) | Later integration into shared authoring ladder; no project-local executable gates or arbitrary project modules. |
| [SPEC_STANDARD.md](https://github.com/MigelSmirnov/spec-workbench/blob/main/skills/spec-authoring/SPEC_STANDARD.md) | Language authority, in particular §6.10 typed record tuples and §15.2 correspondences. Verify current standard before implementing. |

## 2. Target architecture and ownership

    explicit project binding + explicit repair policy
                         |
               shared diagnostic producer
                         |
                 findings / evidence
                         |
               typed repair plan builder
                         |
            policy + evidence + dependency checks
                         |
             authoring_form preview / approval
                         |
             whitelisted typed executor(s)
              /                          \
       design_editor              structured closure owner
              \                          /
          trial verification + coordinated publish
                         |
            re-run checks / projection / receipt

Use Python for the shared implementation, consistent with existing Workbench APIs. Tentative names (adapt to existing package organization): input_coverage_workbench or a new lens within value_flow_workbench; design_input_coverage.py as a thin CLI only if a separate entry point is justified; a small shared repair_workbench package for typed plans, policy and executor dispatch, not a second authoring_form or data-room writer. The repair layer owns cross-cutting authorization, dependency ordering and verified dispatch; the owning room alone implements its typed operation, validation, preview and conversion to edits. Extract shared data-room internals from design_enum_map.py if needed, leaving that CLI as a compatible specialization; do not copy its writer. Prefer minimal additions over building an empty platform for future use. The generic repair contract can be adopted by other diagnostic producers incrementally.

Never import Registry by name in shared code. Project-specific identifiers and evidence appear only in declarative binding data, example inputs and tests. Binding data is not a plugin, executable code, a source of authority or a bypass around authoring gates.

## 3. Explicit inputs and proposed interface

Three independently validated inputs:

1. Case + versioned binding: roles of artifacts, shapes and stable addresses. Specify input surface/action vocabulary, input carrier roots, serialization field description, per-action consumer evidence, optional confirmation transitions and field-name conventions. Multiple surfaces may share types. Support more than one surface via explicit stable IDs, not inferred from model names.
2. Versioned repair policy: a positive allowlist of operation AND target AND mode, with default deny. The checked-in policy is visible to the author; changing policy must itself be separately authorized, never a tool repair. A run may narrow it, never silently widen it. Binding does not grant writes.
3. Evidence: accepted source references for facts and mechanically resolvable relations. Any new product decision belongs in the normal authoring state, not the binding/policy file. Author approvals of mechanical plans cannot substitute for an accepted semantic decision.

Configuration location: propose case-owned declarative examples/<case>/input_coverage_binding.json and case-visible examples/<case>/repair_policy.json (final naming in P0). Both are outside the executor's write allowlist. Policy authority comes from an explicitly owner/reviewer-approved trusted baseline, not a file supplied by the executing agent. P2 must establish independent approval (e.g. protected/owner-reviewed commit or trusted external approval record) binding the policy and binding digests, case identity, read-set and exact preview. Reject unapproved policy edits, substitution or widening. Git path ownership alone is not authorization. The tool never produces a patch touching policy, binding or its approval mechanism; without independently established approval, remain read-only.

Illustrative binding (Registry values only; proposed schema, do not blindly implement names):

```json
{
  "schema_version": "spec_workbench_input_binding.v1",
  "surfaces": [{
    "id": "owner",
    "action_model": "OwnerAction",
    "request_model": "OwnerRequest",
    "carrier_roots": {
      "request": "OwnerRequest",
      "values": "OwnerRequest.values"
    },
    "actions": {"table": "OWNER_ACTIONS", "key": ["action"]},
    "controls": {"table": "OWNER_ACTION_CONTROLS", "key": ["action"]},
    "codec": {
      "table": "OWNER_FORM_FIELDS",
      "key": ["name"],
      "path_column": "name",
      "carrier_column": "carrier",
      "codec_column": "reads_as"
    },
    "action_fields": {
      "table": "OWNER_ACTION_FIELDS",
      "key": ["action", "field"],
      "action_column": "action",
      "field_column": "field",
      "source_column": "source",
      "source_model": "OwnerFormSource",
      "source_map": {
        "owner": ["user_entry"],
        "page": ["page_context", "system_generated", "forwarded"]
      },
      "coverage": "closed_form_membership"
    },
    "confirmation": {
      "table": "CONFIRMED_OWNER_ACTIONS",
      "key": ["confirm_action"],
      "confirmed_column": "confirm_action",
      "action_column": "owner_action",
      "stage_evidence": ["A13 rule 6"]
    },
    "tuple_position_marker_symbol": "OWNER_FORM_POSITION_MARK"
  }]
}
```

The proposed source map groups possible origins; it does not establish the concrete producer or stage. Verify vocabulary, keys, column roles and closed membership against accepted sources; binding must not override semantics. Resolve fields through codec carrier to the declared root: sign_in / presented_credential belongs to request. For a verified closed table, absence is a declaration that the form/link does not hold the field, not a positive page origin or proof that a consumer does not require it. Missing or unclosed evidence cannot assert closed absence. The fixture must state its actual supported mapping/evidence roles; table column names, carrier roots, and any representation conventions not supplied by the standard must be explicit, not magic. Optional or not-yet-authored artifact names are marked missing/unjudged with reasons, not treated as empty valid tables. Schema reject unknown keys and invalid bindings. Do not accept executable regex/scripts, shell strings, arbitrary paths, or dynamic imports as project configuration.

Illustrative policy for a synthetic case with a deliberately missing independently proven row (default absent policy = read_only, no grants; no Registry grant is proposed):

```json
{
  "schema_version": "spec_workbench_repair_policy.v1",
  "mode": "review_required",
  "grants": [{
    "producer": "input_coverage",
    "operation": "record_tuple.add_rows",
    "target": {
      "artifact": "70_data_provider_closure.json",
      "symbol": "DEMO_ACTION_FIELDS"
    }
  }],
  "unresolved": "block_affected_edit"
}
```

This is a demonstration, not actual permission from the owner. Modes: read_only, review_required and (only after acceptance of safe writing) automatic_proven. Explicitly distinguish add/remove/update rows, create table, replace/insert Markdown section/item and projection. No broad wildcard or implicit escalation. A grant for adding rows does not authorize creating a table or modifying models. Only a separately accepted plan and policy may permit semantic-neutral propagation. New product decisions are never auto-authorized; no change to tool configuration/permissions by executor. Unresolved dependencies block their dependent operations; unrelated diagnostics remain reportable. A stale or unknown source is not proof.

## 4. Common repair plan contract

Use a versioned JSON contract independent of producer and transport. Proposed minimal fields:
- producer, tool/schema versions, case and working-copy identity, surface ID(s);
- read_set and revision using authoring_form; includes binding, policy, all read evidence, relevant file inventory and absent targets (detect newly created files as well). Existing read_set digests only existing case-relative files. P2 must implement and test a shared wrapper or extension on main for explicit must-not-exist preconditions and inventory changes. If inputs live outside case, explicitly include them in a safe digest scheme; do not misuse authoring_form.read_set's case-relative path assumption.
- stable findings with code, action, field path, variant/condition, source/sink/codec stage, evidence addresses, resolution owner, proof state (proven / candidate / unresolved / not_applicable / not_judged) and rationale;
- typed repair operations with stable IDs, dependencies, source finding IDs, target address, expected prior value/digest, exact proposed change/payload, normative evidence, permission decision, executor ID, expected postcondition;
- unresolved questions and blocked operations; denominators and unsupported evidence;
- preview digest, return_to, verification plan and results/receipt.

Use stable ordering and IDs, canonical serialization for digest; no timestamps in deterministic content. Plan may list candidates, but apply must reject unapproved/unproven/unauthorized entries; never infer approval from an editable string such as status=approved. Bind approval to exact shown plan/policy/evidence and proposed result. Recompute read-set, authorization and proof at apply, check targets are within case and use whitelisted executors. A typed operation is data, not an arbitrary command. Separate evidence of existence, semantic origin, user-editability and transfer. No proof by name matching alone.

Example conceptual operations on a synthetic case: markdown.replace_section (existing M01, Meaning, exact reviewed heading+content), markdown.insert_sibling (anchor M01, absent M02, exact separately accepted item), record_tuple.add_rows (DEMO_ACTION_FIELDS, declared compound key, deliberately missing independently proven row). Registry M35 already exists; do not create it or change its rows based on this example. Normative content cannot be synthesized from a heuristic report. Missing parent structures block dependent repairs.

## 5. Detection algorithm and diagnostics

- Load the canonical models, operation and exposure plans, typed closures and notes through existing stage APIs where possible. Assembled global_spec may be a projection comparison or legacy diagnostic input, not the authority for a write. Do not require assembly for the shared pre-assembly lens.
- Inventory all actions/operations, including no-input, links, alternate entry points, envelopes, upload bodies and metadata. Track coverage denominator and distinguish no fields proven from no clause recognized.
- Recursively flatten typed carriers: records, optional/defaulted fields, tuples with position variables, discriminated unions with guards and variant-specific fields. Preserve variant and condition, not merely the union of leaves. Handle recursive/unsupported shapes explicitly with a bounded traversal and diagnostic, never silently treat as scalar.
- Establish demanded inputs from structured action-to-operation-to-argument bindings checked against exact contracts and accepted rules. Signatures alone do not identify argument sources; the action-field table cannot prove its own completeness. P0 must make the consumer-evidence go/no-go decision in section 7. Distinguish required, optional, defaulted, branch-specific and read-only. Textual notes extraction is advisory/candidate only; citations alone do not prove a typed relation. If current artifacts cannot express the mapping, report missing structured evidence and propose minimal authoring-time declaration with owner approval.
- Track input origin per action/field/branch/stage: user entry/selection, page/context, system generated, previous-step forwarded, or explicitly not applicable. Require evidence of the concrete producer as well as the consumer. For a verified closed table, absence is a negative form/link membership claim: compare against independent consumer evidence, distinguishing legitimate alternate sources from gaps. Absence never establishes a positive page source. If closure is missing, membership is unknown. Check carrier and codec existence/type, render/parse round trip where specified, sink compatibility, and actual coverage of action variants. Preserve trust boundaries: target, CSRF, request ID, version, credential, server-held state and confirmation token are different roles. Never promote a server-bound value into an editable user input by inference.
- Model confirmation as at least initial collection -> shown step -> submitted step; trace guarded inputs, target and versions; confirmed payload cannot silently change; use accepted confirmation mapping, not hardcoded action names. For Registry derive stage semantics from CONFIRMED_OWNER_ACTIONS, A13 rule 6 and accepted State 5 owner-surface rules, with confirmation input models and orchestration notes as supporting evidence, not proof by prose alone. M35's [action, field] key has no stage: do not infer stage-specific origin or silently add a third key. Report erase_project/erasure and erase_audit_entries/erase_before (owner), confirm_import rows (page) and absence of show_confirmation rows as candidates where stage semantics remain ambiguous. Whether a defect exists belongs to the Registry owner. For import-like collections preserve selected IDs, tuple positions and identity/context vs editable leaf values.
- Findings: input_without_source, input_without_consumer, unknown_field_path, field_without_codec, input_without_control, confirmation_input_lost, union_variant_incomplete, input_source_conflict, stale_action_field, plus evidence_not_judged/unsupported_shape as needed. Only issue a defect where evidence justifies it, otherwise candidate/unresolved. Reuse existing diagnostic codes where equivalent.
- Count actions, variants, demanded paths, matched codecs, producer/consumer edges, unresolved paths and unjudged portions. A zero-judgment lens over an applicable nonempty surface cannot pass. Explicit not-applicable differs from missing configuration.

## 6. Safe write integration

Follow AUTHORING_FORMS.md rather than inventing another preview/apply lifecycle. Expose a proposed CLI (names may be adjusted to established conventions):
 
```text
python tools/design_input_coverage.py CASE check --binding BINDING --json
python tools/design_input_coverage.py CASE template --binding BINDING --policy POLICY
python tools/design_input_coverage.py CASE preview --form FORM
python tools/design_input_coverage.py CASE review --form FORM --reviewer REVIEWER
python tools/design_input_coverage.py CASE apply --form FORM --reviewed APPROVAL_REFERENCE
```

The exact executable interface is a deliverable, not an existing command. Review is performed by an authorized reviewer distinct from the plan producer/executor, using the independently trusted approval channel specified in section 3. A caller-supplied --reviewer name or digest alone does not establish authority. The reviewer approves the exact preview, evidence and policy/binding revision; no self-approval. If independent authorization is not enforceable, the tool stays read-only and the owner uses an independently controlled workflow. automatic_proven stays disabled in P3. check/template/preview do not modify the case; template may emit a form to stdout or explicit output path outside normative files. Automatically fill mechanically proven proposals; leave only semantic questions for the author. Do not ask the author to write patches or enumerate all field rows.

Markdown: call design_index to resolve stable item/section addresses and design_editor.plan_edit / plan_sibling, render_unified_diff and apply_plan. Preserve exact bytes outside fragment. No line-number-only writes; no use of editor to patch unindexed State 5/7 prose or JSON. If a relevant document has no supported address, report unsupported executor or use its owning authoring API; do not bypass.

Structured data: extend the existing data-room table form once to expose a generic record_tuple.add_rows operation for an existing declared table. This operation and its implementation belong to the data room, not repair_workbench. Both the existing enum-map specialization and the generic form must delegate to one common record-tuple validation/preview/write implementation, preserving existing behavior, row-model identity, reader listing, import trials and authoring-form lifecycle. The repair plan dispatches to this operation through a whitelisted typed interface; a direct author-facing call and repair dispatch use the same room API and cannot bypass its checks. For the initial scope, verify row model, scalar/member types, key including composite uniqueness, exact existing row preservation, membership, source references, accepted data-provider ownership and import/identity checks. No arbitrary JSON pointer executor. An identical existing row is no-op; conflicting row with same key blocks; remove/update/create table or model require separate supported typed operations and separate permissions. The current design_enum_map implementation is not yet a composite-key executor; refactor its common operations rather than introducing a parallel writer. Keep its existing two-enum/single-key commands and finder output compatible. Add tests that prove direct data-room and repair dispatch use the same validation and result, including readers/import trials and identity. The read-only finder pattern may return a ready typed form address and prefilled evidence from input coverage, not a shell command to execute blindly. Generalize only what tests justify.

Projection: run the existing stage closure/identity/import/notes checks appropriate to the change. Use design_spec_projection plan/verify/apply where supported, and assembly verification only when the case is ready. No direct edits to generated global_spec, no fake closure or status=closed. In a partially authored case do not manufacture a global spec just to satisfy a diagnostic.

Multi-file safety: single-file editor rollback does not make a batch atomic. First apply typed plans on an isolated trial copy of the exact read-set, show combined diff and verification; refuse unsupported dependent edits. Before publish, revalidate full read-set and plan/policy digests. Design a coordinated publication/rollback mechanism with explicit concurrency assumptions (no concurrent writers or enforceable locking) and crash recovery where required. Do not claim filesystem-wide atomicity; use a reviewed commit/worktree handoff or recoverable journal as appropriate. In the first writing milestone, restrict to one supported target file per apply until multi-file safety is implemented and tested. Never commit or push automatically. If any precondition fails, no publication; if publication fails, recover original bytes and report failure or unrecovered state truthfully. Re-running an already applied form is no-op; changed evidence requires fresh preview.

## 7. Execution milestones / deliverables

### P0 — Baseline and scope (read-only)
- Resolve project via PROJECT_INDEX and authoring pipeline. Re-run current prototype in canonical Registry checkout, record commit/blob IDs, commands and output; preserve it. Historical baseline from the experiment was 32 actions, 44 codec rows, 41 value leaves and 67 heuristic action/value pairs. These are snapshot observations, not completeness proof or current invariants.
- Inspect current Registry State 1/2/5, closure and notes. Identify source authority and exactly what is structured vs inferred. Keep current product repair independent. Record blockers if branch has moved.
- Record the actual pushed authoring phase: the review at 937bd2c found State 2 blocked with 111 open items while the owner reported unpushed local closure. Re-baseline after push; do not treat old counts as invariants or require product closure for read-only diagnosis.
- Mandatory P0 exit decision (F2): consumer mappings on Registry currently exist in ORCHESTRATION prose; signatures do not prove action-to-argument mappings. Choose and review one outcome. (A) Propose a minimal typed action -> operation -> argument declaration with stable references, guards, source paths and explicit conversions/defaults, routed to the canonical owning state (State 5 boundary mapping, State 6 exact bindings if needed; confirm with methodology owner). The tool prefills candidates, but the owner accepts semantics through normal authoring; no duplicate normative source or new SPEC_STANDARD feature merely for Registry. Registry remains report-only until evidence is accepted and validated. (B) Keep Registry explicitly report-only if no appropriate representation/owner is agreed. Identify another independently justified structured-evidence repair use case for P2/P3; if none, stop after P1. Neither outcome upgrades heuristic extraction to proof. Do not build write machinery merely because synthetic fixtures permit it.
- Produce gap/reuse map for APIs in section 1, and smallest supported scope for v1. No implementation duplication. Inspect both 2026-11-27 authoring-room handoffs and current data-room forms/finder, record their actual APIs and compatibility surface. Identify the single data-room-owned operation that the repair planner will later dispatch to. Re-resolve semantic source addresses on the pushed Registry head, which the F7 review notes has advanced beyond the original baseline; do not assume M35 retains the same content or routing.
- Acceptance: reproducible pushed baseline, evidence inventory, scope and limitations recorded, reviewed A/B decision and blockers/next step; no normative writes.

### P1 — Generic read-only engine + binding
- Extract engine into shared Python tooling, reuse existing type/index parsers; explicit versioned binding, strict validation and stable JSON reports. Use current prototype only as comparison, not copy Registry prose regex as normative grammar.
- Add a synthetic case with renamed models/actions/tables and a different surface, clean independently authored structured evidence and separate mutations planting defects for every supported finding code. Assert diagnostic/address and no false positive on clean fixture; assert honest status for unjudged cases. Include missing bindings, codecs, variants, tuple paths, no-input operations, sources/sinks, conflicts, stale rows and confirmation transfer. Do not derive expected results from the same extraction/table being tested. Registry is a consistency case: 67 historical heuristic pairs are all in its accepted 68-row table; the extra row is sign_in / presented_credential. Agreement does not independently prove completeness.
- Report evidence-backed diagnostics; candidate-only prose extraction never upgrades to proof. Expose counts and coverage.
- Acceptance: deterministic output; no hardcoded Registry identifiers in engine; report-only; same engine on both fixtures; no new gate. Record Python/dependency versions and test commands/results. Resolve the known MCP 2.x FastMCP collection incompatibility with a documented compatible environment or separate dependency fix before claiming a full green suite. Review reported 1777 passed, 20 skipped, 1 xfailed using python -m pytest -q --ignore=tests/test_workbench_mcp_state.py; exclusion is a baseline caveat, not a full pass. Do not silently exclude or modify unrelated tests.

### P2 — Shared repair plan + policy (read-only)
- Prerequisite: P0 A/B decision reviewed, P1 results reviewed and an independently justified repair use case identified. Otherwise stop.
- Introduce minimal producer-neutral plan/operation/evidence interface. Implement strict policy with target scope and default deny, validate read-set, stable IDs, dependency blocking and return_to. Generate proposed rows from proven relations, not heuristics; export unresolved authoring questions.
- Integrate preview/approval with authoring_form, render exact change previews using design_editor API and the data-room-owned typed table planner. The repair layer must not implement its own record_tuple writer. Implement shared absent-file/read-set extension or wrapper and independent reviewer approval mechanism. Test unauthorized operation, wrong target, stale data/policy/binding, unapproved policy substitution, self-approval, unknown schema, changed preview, duplicate plan IDs, absent target appearing and path escape.
- Acceptance: check/template/preview do not mutate case; author sees evidence, target, exact payload, grant and remaining questions; no candidate can become executable.

### P3 — First write executor, explicit opt-in
- Extend the data room's existing table form with narrow composite-key record_tuple.add_rows for an already-declared table with accepted binding. Extract one common record-tuple operation from design_enum_map.py as appropriate; keep legacy single-key two-enum form, CLI, finder and tests compatible. Expose the room operation via typed API; repair_workbench dispatches to it without owning validation or writes. Include existing identity/reader/import trials and return address. Integrate Markdown executor through existing design_editor for supported separately reviewed fragments; use plan_sibling only when new item key and content have accepted source. CLI and any future MCP use the same room operation; remote writes are out of scope.
- Single-target writes only; trial verification; stale check; idempotent reapply; exact approved diff. Add common authoring-form tests and operation-specific tests. Use synthetic fixtures for all actual write tests. Registry preview only unless its owner separately authorizes product edits.
- Acceptance: one table writer, no parallel validation or persistence path; existing enum-map tests and finder still pass; direct data-room form and repair dispatch produce equivalent validated preview/results and reject the same invalid rows. Only approved, proven, explicitly granted typed edits apply; wrong input/no grant/stale/validation failure leaves case unchanged; no unrelated bytes or structured values altered; exact postcondition and repeat diagnostic report.

### P4 — Coordinated repair + projection (after P3 review)
- Implement safe dependent multi-file repair application (model, closure, table, imports, notes if their owning writer supports it), trial verification and recovery; do not require it for P1-P3. Add regression on failure in the middle of a batch, stale worktree, conflict and failed verification.
- Use existing projection/assembly tools, record actual verify commands and outputs. If required writer or evidence unavailable, fail closed and return owning stage.
- Acceptance: no partial successful report; verified preview/result parity; known recovery behavior tested; unrelated project unchanged. Automatic_proven stays disabled until separately approved and validated.

### P5 — Promotion and reuse
- Run Registry case and a structurally independent case; compare known defects against evidence-backed outcomes; all unsupported/ambiguous cases explicitly unjudged. The Registry owner decides any actual changes. Add regression fixtures for the defect class, not just current names or 67 historical count.
- Feed read-only unresolved findings into existing obligation graph via existing report adapter interfaces, not persistent duplicate registry. If useful, add advisory route in design_router. A later separate reviewed change may introduce shared authoring gate with explicit applicability, exit/stop rules, denominators, migration guidance and tests; never project-local gate.
- Only then consider onboarding field closure, contract closure, enum-map and other diagnostics as additional producers using same repair plan contract. Do not require rewriting all existing tools in this implementation.
- Acceptance: docs and test coverage; shared tools under main via tools/* PR; no runtime standard change; authoring gate only with explicit separate review.

## 8. Registry evidence / first regression

Read canonical [Registry models](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/01_models.md), [State 5 owner surface](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/50_public_apis_5_surfaces.md), [State 2 record rules](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/02_rules_records.md), [access rules](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/02_rules_access.md), [audit rules](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/02_rules_audit.md), [installation/import rules](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/02_rules_installation.md), [value models](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/60_model_closure_values.json), [provider closure](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/70_data_provider_closure.json), [notes](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/80_notes.md) and [assembled diagnostic comparison](https://github.com/MigelSmirnov/spec-workbench/blob/agent/registry/examples/registry/global_spec.json). M35 was accepted in 14da0bd and State 1 closed on M35 in 937bd2c; re-verify at execution. F7 notes the branch has since advanced and may revise the row model's routing. Apply the State 1 handoff's door question: a concept with independent product meaning follows State 1; a technical constant-row shape may follow contract-only closure with appropriate evidence. This is an author/reviewer decision, never an automatic repair. If M35 is trimmed, moved or re-routed, follow the accepted product rule and updated stable source addresses (including absence and page-source semantics), not a hardcoded M35 location. Record unresolved ownership if no accepted evidence can be located. The reviewed/current snapshot has 68 rows keyed by [action, field], 49 owner and 19 page; sign_in / presented_credential is under request carrier. Counts are snapshot observations, not invariants. Registry is a consistency case, not an independent positive control.

Seed regression coverage: create/correct project; record/correct customer; publish pointer; grant vs revoke project; answer access request decline/grant discriminated union; mark customer guarded end date; erase audit cutoff and confirmation; import collection mapping/confirmation; sign-in credential; generated request IDs; repeated item selection, page-bound versions, no-input navigation. M29 describes codec/carrier; accepted M35 describes closed action-field membership and owner/page source. Absence is a declaration of non-membership in the action's form/link, not a page source or independent consumer evidence. The two source members do not distinguish context, system, forwarding or confirmation stages; require explicit accepted evidence and report uncertainty. Source candidates include A03, A12, A13, A15, A16 and R0-84 plus pointer decisions; verify exact accepted text before deriving any row. Do not bake this list into engine.

## 9. Definition of done and handoff

For every milestone report: changed files, branch and commit, reused APIs, new public contract/schema, test commands and real results, coverage counts, unresolved decisions, unsupported inputs, safety limits and next executable step. Update common tests/docs when promoting. The implementation agent should execute P0 then P1, present results and proceed with P2/P3 only after the explicit P0 consumer-evidence decision, independent repair justification and review of the interface and permission model. If structured evidence or independent authorization cannot be established, remain at diagnostics. Do not silently expand the scope into P4/P5 or change a product. No promises of semantic closure from unstructured notes.

The goal is governed autonomy: Workbench may mechanically repair a specification only where the change is both proved by accepted evidence and explicitly permitted by the author.
