# Data room — W0/W1, read-only table inspection

First implementation of W0–W1 from [the agreed sequence](../docs/INPUT_SURFACE_COMPOSITION_PROPOSAL_20261129.md#7-единая-последовательность-исполнения-предложение-к-согласованию), following [data-room proposal](../docs/DATA_ROOM_TABLE_INTERFACE_PROPOSAL_20261129.md) and [authoring rooms](../docs/AUTHORING_ROOMS_HANDOFF_20261127.md). No authoring gate, no writer, no Factory dependency.

## Run in the author's working copy

```bash
python tools/design_data_room.py examples/registry list
python tools/design_data_room.py examples/registry open OWNER_ACTION_FIELDS
python tools/design_data_room.py examples/registry reconcile
python tools/design_data_room.py examples/cabinet-kernel open WAIT_REASON_RESTING_STATUSES
```

Use the canonical ref/checkouts resolved by PROJECT_INDEX.json and the Workbench navigation tools; the command deliberately reads the directory passed by the caller, including uncommitted edits. JSON goes to stdout. No files are written. Exit 0 means a report was produced, **not** that input coverage passed. Exit 2 means the requested operation could not produce a report because its input was malformed or unreadable. A list with invalid individual tables returns a partial report (exit 0), preserving the valid entries. The command can run before assembly; it reads authored closures, never global_spec as the authority.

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

## Next work, explicitly out of this PR

Finish W0/W2 evidence survey; investigate independent typed consumer/argument flow (including the repeated AuditErasureInputs → OwnerValues conversion defect reported by the Registry author) and composition ownership before any schema/writes. Then one data-room-owned create/add_rows executor per #222. No parallel writer, no auto-repair from unresolved findings, and no additional gate.
