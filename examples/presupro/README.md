# PresuPro — case in research

PresuPro is the platform's estimate service: renovation estimates by zones and
items, material prices, PDF/XLSX documents, invoicing in Holded. It runs on the
home server (`cabinet-presupro`, `127.0.0.1:8017`) and is reached by the agent
through Cabinet Kernel.

## Status

**Research, before State 0** (opened 2026-12-01 by the owner). There is no
design state yet. The Factory project `PresuPro_sandbox` has a standard v1
specification that the Factory refuses (`factory_state`: `BLOCK
unsupported_standard_version`), so the code and its platform manifest record
are maintained by hand.

Until State 0 is authored, this case holds:

| file | what |
|---|---|
| `00_requirements.md` | the requirements table (PP-R…) and the register of hand changes made to the Factory without a spec |
| `SOURCE.md` | the evidence: Factory paths and earlier research on PresuPro |

The requirements are owner input, as `sources/registry_vnext_requirements_20261027.md`
was for Registry: State 0 records each one as a decision, narrows or replaces
it, and the hand changes in the register are then either adopted by the
design or reverted. Method for the migration:
`skills/spec-authoring/LEGACY_MIGRATION_EVIDENCE.md` (code and tests are probes,
never sources of norm).
