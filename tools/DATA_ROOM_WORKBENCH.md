# Data room — table inspection and authoring

First implementation of W0–W1 from [the agreed sequence](../docs/INPUT_SURFACE_COMPOSITION_PROPOSAL_20261129.md#7-единая-последовательность-исполнения-предложение-к-согласованию), following [data-room proposal](../docs/DATA_ROOM_TABLE_INTERFACE_PROPOSAL_20261129.md) and [authoring rooms](../docs/AUTHORING_ROOMS_HANDOFF_20261127.md). No authoring gate or Factory dependency. The W1 commands remain read-only; W4 adds explicit author-controlled single-file table edits.

## Run in the author's working copy

```bash
python tools/design_data_room.py examples/registry list
python tools/design_data_room.py examples/registry open OWNER_ACTION_FIELDS
python tools/design_data_room.py examples/registry reconcile
python tools/design_data_room.py examples/cabinet-kernel open WAIT_REASON_RESTING_STATUSES
```

Use the canonical ref/checkouts resolved by PROJECT_INDEX.json and the Workbench navigation tools; the command deliberately reads the directory passed by the caller, including uncommitted edits. JSON goes to stdout. The inspection commands do not write files. Exit 0 means a report was produced, **not** that input coverage passed. Exit 2 means the requested operation could not produce a report because its input was malformed or unreadable. A list with invalid individual tables returns a partial report (exit 0), preserving the valid entries. The command can run before assembly; it reads authored closures, never global_spec as the authority.

- list: record_tuple constants, row model, optional key, row count, total if present, and per-table status. A keyless v1 table is valid and explicitly has key_status absent; a malformed declared key is invalid, and does not suppress other entries.
- open: actual rows, row model and source, declared imports from the existing imports service, explicit field_projection IR consumer edges, textual Notes mentions separately, source_refs from the provider closure and the relevant projection closure, and return_to in the same working copy. It is a card, not a new persisted catalogue. The original declaration is preserved without inventing a key or total flag.
- reconcile: use the codec/action-field column roles from the registered field_projection IR; compare both directions. Every unreferenced codec is a structural observation, with row address, carrier and unresolved disposition. No assumptions about which carrier must appear in an action table. No product-specific identifiers in the tool. A missing referenced codec is a separate finding. Reports distinguish absent backend (not_applicable), incomplete declarations (not_judged), findings and no_structural_findings. The lens requires the declared keys of the two projection tables, unlike general table inspection. Enum membership is not judged here: it belongs to the State 6 data check. None of these certifies semantic consumer coverage.

The initial card resolves supported exact decision/model/module/public-op references using the existing stage parsers; free-text owner sources and other formats are explicitly unsupported, not silently resolved. The source_refs lists are explicitly marked scope: closure and are not claimed as table- or row-specific semantic justification. Unsupported free-text references remain visible, without inventing a link to a particular row. Import evidence is declared, not a proved call graph. Other backend consumer roles, impact on question rounds, independent consumer coverage, composition and preview are not yet judged. No attempt to execute case code or Factory.

## W0 inventory (connector observation, 2026-11-29)

The canonical refs from PROJECT_INDEX.json were inspected for the two closure files, not arbitrary branches. Blob SHAs are evidence of the read; absence means that file was absent on the inspected ref, not that a product has no inputs or tables.

| Project | Canonical ref | Data-provider closure | Field-projection closure |
| --- | --- | --- | --- |
| room-planner | agent/room-planner | absent | absent |
| cabinet-backend | agent/cabinet-web-card-persistence | absent | absent |
| cabinet-web-backend | agent/cabinet-web-card-persistence | 523aeb0f | absent |
| cabinet-flow | agent/cabinet-flow | 237d58cd | absent |
| cabinet-kernel | agent/cabinet-kernel | cd3a63a6 | absent |
| client-portal | agent/client-portal | 65123bc8 | absent |
| vvc-marketing-workspace | agent/vvc-marketing-workspace | absent | absent |
| registry | agent/registry | b521a0e9 | 5aa0e557 |
| portal-deliverer | agent/portal-deliverer | b6ac2cf1 | absent |

Six providers, one projection. Review of d063a88 on the real directories found 37 tables opening in the four v2 providers, and six keyless tables in the v1 providers (five cabinet-web-backend, one cabinet-flow) rejected by the initial card. The keyless fix supports both versions; the new pinned fixture covers the actual cabinet-flow case. The card has wider applicability; the reconciliation currently applies only to Registry among the indexed cases. This is the initial W0 applicability inventory, not a count of composed surfaces or the P0 exit decision. The cross-project composition/consumer evidence survey and methodology decision remain W2 prerequisites. No new configuration schema.

## Reproduction / acceptance

`tests/fixtures/data_room/pinned_tables.json` stores minimal extracts of the actual table rows, model declarations and projection IR for pinned revisions. It is a historical test fixture, not a new design authority. Provider documents are intentionally reduced to relevant constants, not complete closures for assembly. The fixture records the source blob and ref.

| Case | Pinned ref | Expected |
| --- | --- | --- |
| Registry before | [7d4aea2](https://github.com/MigelSmirnov/spec-workbench/commit/7d4aea2) | 44 codecs, 68 action rows; unreferenced confirm_action (values), stated_version and confirmation_value (request) |
| Registry after | [83092b6](https://github.com/MigelSmirnov/spec-workbench/commit/83092b6aedb7db34fbf100227b59dbb110ab4912) | 44 codecs, 69 action rows; only the two request observations remain |
| Cabinet Kernel | [b3c88aa](https://github.com/MigelSmirnov/spec-workbench/commit/b3c88aaf0ac3036513ee5c20b4fcaa0b5b10c6b3) | WAIT_REASON_RESTING_STATUSES, three rows, single key reason; reconciliation not_applicable |
| Cabinet Flow | [98da24f](https://github.com/MigelSmirnov/spec-workbench/commit/98da24f) | AUTHENTICATION_FAILURE_DELAYS, nine rows, v1 with no key or total; reconciliation not_applicable |

```bash
python -m pytest -q tests/test_design_data_room.py
```

Tests also mutate names/roles, add a missing forward reference, check absent/incomplete/invalid IR, duplicate patterns, reference status, v1 keyless inspection, isolation of malformed entries in list, and missing required projection keys. Live canonical-card tests use the existing canonical_cases helper and skip truthfully when the corresponding case is not materialized. The existing CI does not check out canonical cases; the pinned fixtures run there, and live tests are intended for local canonical checkouts (SPEC_WORKBENCH_CANONICAL_CASES). The pinned extracts run without access to the case refs. Full Workbench CI remains the existing workflow. Do not call a fixture run a successful Registry Route B.

## W4: author-facing create and append

The general form requires an existing closed row model, accepted identity and explicit ordered key. The existing enum-map CLI remains a specialization, including migration and its identity questions. Both call the shared record_tuple_workbench declaration, validator and JSON patch service; the new form does not replace the existing enum workflow.

```bash
python tools/design_data_room.py examples/registry create MY_TABLE --row-model ExistingRow --key action field > /tmp/table-form.json
# Fill rows, source_refs and basis in the JSON form, then:
python tools/design_data_room.py examples/registry preview /tmp/table-form.json
python tools/design_data_room.py examples/registry apply /tmp/table-form.json --preview-digest <approval_digest>
python tools/design_data_room.py examples/registry open MY_TABLE
# For an existing keyed table:
python tools/design_data_room.py examples/registry add_rows MY_TABLE > /tmp/add-form.json
```

Replace the example symbol, model and fields with actual accepted declarations. The template provides fields, finite enum/bool domains and existing rows; no guessed values. The author supplies the rows, source_refs (use uniquely resolving file-qualified addresses if necessary), and a nonempty basis explaining the already accepted rule. An exact unsupported reference already present in the provider closure may be used with an explicit source_attestations mapping from that reference to the author's reason. The preview retains status unsupported and labels the evidence author_attested_not_machine_resolved; dangling/ambiguous or new unsupported references are refused. This exception is manual only, not machine evidence for future automatic repair. A distinct basis paragraph is recorded once per table, not once per operation; existing rationale is preserved and genuinely new bases may still add text. This is the author's attestation, not a proof of consumer semantics. For entity row models explain why a constant table may reuse the entity. If a v1 provider must become v2 to introduce a key, the form requires allow_upgrade_v1: true, and the exact change appears in the preview.

Supported cells follow §6.10 v2: nonempty str, int (not bool), bool, enum values and optional enums. Validate exact columns, distinct key fields and unique row keys. Totality, if selected, covers the full finite enum/bool Cartesian product; never silently relax a total table. Rows use enum wire values, not member names. create will not overwrite an existing different constant. add_rows preserves existing row order and only appends new keys at the end, in supplied order; a matching row is a no-op and a conflicting key is refused. Field Projection emits in table order, so a new field for an existing action becomes its last field. This is intentional append-only scope: if insertion at a particular position is required, do not use this operation; a separately reviewed insert operation is future work. Create preserves the supplied order. The general form does not create models, edit key/coverage or remove/update rows; the one model edit it makes is `add_column` below.

Preview includes the precise diff, identity trial, declared import readers and Notes mentions, and return address. For a table explicitly bound to Field Projection, it also runs the existing reconciliation over the current and proposed IR in memory: before/after, added and removed findings, and whether the baseline was comparable. A newly introduced missing codec reference or invalid proposed projection structure blocks apply (no approval digest); unresolved unused-codec observations remain visible but do not independently block an author's edit. Creating a missing table can restore an invalid baseline, which is reported as such. No semantic coverage proof or new pipeline gate. It checks the same working copy/read_set, explicit operation, expected prior table, and author basis. Apply recomputes the report, requires the exact approval digest and rechecks the sources and target bytes before the shared git apply. The digest binds a preview but is not an identity credential, independent review, or agent permission. The spelling --preview-digest makes that explicit; --approve is retained as a compatibility alias. W5 must supply independent authorization and cannot interpret this digest as a grant. Only the provider closure may change (table, optional v1 upgrade, accepted source refs and rationale); other files are untouched. Do not run concurrent writers. The general form is manual author-facing, not a Repair Plan executor. No automatic finding-to-write dispatch or authorization policy. Full import validation and question-round impact remain not_judged; the author still uses the existing Workbench transition/assembly checks.

```bash
python -m pytest -q tests/test_record_tuple_authoring.py tests/test_design_enum_map.py tests/test_design_data_room.py
```

The W4 regression suite also uses pinned Registry table extracts with actual enum declarations and the M35 source excerpt: replay the missing confirm_action row (same rows as the author's fix, not the same ordering), recreate the 69-row table exactly in its original order, and refuse the review's not_a_codec example without writing. These are reduced fixtures, not a new Route B or full case validation.

## Add a column to an existing table

`add_column` adds a field to the row model of an existing keyed v2 table and its cell to every row, in one patch. A table's rows must match its row model exactly, so the field and the cells cannot land in two steps: this is the one form that writes the row model's closure (`60_model_closure_*.json`) next to the provider. It exists so that a correspondence over a taxonomy that a table already holds can gain a second reading as data (SPEC_STANDARD §15.2), not as prose in a note.

```bash
python tools/design_data_room.py examples/<case> add_column EXECUTION_STATUS_CONCLUSIONS --column failed_conclusion --type NodeConclusion > /tmp/column.json
# Add failed_conclusion to every row of rows; fill source_refs and basis, then:
python tools/design_data_room.py examples/<case> preview /tmp/column.json
python tools/design_data_room.py examples/<case> apply /tmp/column.json --preview-digest <approval_digest>
```

The template gives the existing rows in table order without the new cell, `fields_after` and `column_domain` (the finite domain of an enum, optional enum or bool type). Nothing is prefilled: a null would pass silently for an optional type, so a row without the new cell is refused. Every other cell, the row count and the row order must stay as they are; the key and coverage do not change, and a total table stays total. The column is a new lower_snake field of a supported §6.10 v2 type, appended last to the row model's fields.

The form refuses a row model it does not alone own: one that another table uses, that another model names as a field type, that `60_contracts.json` names, or that has a State 1 model record. A new field there changes more than this table; change it where it is owned. The preview adds `row_model_file`, the notes that name the row model, and a `follow_up`: readers of the table receive the new field through the row model, so name the column by its address in the note of each reader that must read it, then assemble, export and run the question rounds `authoring next` names. Retrying the completed form is a no-op; a form older than the row model or the table is refused.

## Scalar constants: set, rename, remove

The scalar constants of the data provider (`string`, `positive_integer`, `boolean`, `string_tuple`, `string_mapping`, SPEC_STANDARD 6.10) are data of the same closure as the tables. Until 2026-12-03 the room knew only tables, so on 2026-12-02 (client-portal, Registry v2) four path constants were renamed into operation names and four literals of the notes became constants by hand. `list` now lists them under `constants`, `open SYMBOL` gives a constant's card (value, every place that names it, its forms), and three forms edit them (`tools/constant_authoring.py`):

```bash
python tools/design_data_room.py examples/<case> set_constant REGISTRY_TIMEOUT_SECONDS > /tmp/form.json   # new or changed value
python tools/design_data_room.py examples/<case> rename_constant REGISTRY_PROJECTS_PATH > /tmp/form.json  # fill new_symbol; value may change too
python tools/design_data_room.py examples/<case> remove_constant REGISTRY_ACTIVE_SEGMENT > /tmp/form.json
python tools/design_data_room.py examples/<case> preview /tmp/form.json
python tools/design_data_room.py examples/<case> apply /tmp/form.json --preview-digest <approval_digest>
```

The author fills `value_type` and `value` (set, rename), `new_symbol` (rename), `source_refs` (the decision that owns the value: `decision:A30`) and a `basis`, recorded once as a rationale paragraph. Values are checked against 6.10; a `record_tuple` is refused (tables keep `create`/`add_rows`); rename never overwrites, remove never empties the provider. Constants stay in alphabetical order.

**The form writes only `70_data_provider_closure.json`.** Every other place is listed in the preview as `follow_up` and edited by the author (owner 2026-12-03: a typo in a new name must stay in one file, where the preview shows it, and not be copied into the notes, the modules and the imports):

- `export`: a new constant is not yet among what `data_provider` owns in `30_modules.md`;
- `literal`: a note writes the new value as a literal (`"Authorization"`, `404`): name the constant there and add the consumer's `reads` row;
- `same_value`: another constant already holds the value: one home (15.4), unless the match is chance;
- `reader` / `mention`: every Markdown line (question rounds excepted: they are history), every `uses`/`pending` row of `65_imports.json` and every rationale paragraph that names the changed, renamed or removed constant;
- `then`: propagate notes, reproject, run the rounds `authoring next` names. The Factory verification files that name the constant are reported by the export (`verification_impact`).

The room is the `edit_tool` of the `pre_contract_structured_data_closure` phase, so `authoring next` names it; a notes lint L3 finding of a number or a quoted value carries the `set_constant` command (`edit`).

## Next work

Complete W0/W2 cross-project evidence survey and methodology decision on composition/consumer bindings, including the repeated AuditErasureInputs → OwnerValues conversion defect. Independent authorization and findings-based repair stay behind P0/W5. Do not add a second writer, a new gate or infer a product decision from a finding.
