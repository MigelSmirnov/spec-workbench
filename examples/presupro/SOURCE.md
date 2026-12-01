# PresuPro — source context and evidence

Factory paths are at `code_factory` branch `agent/presupro-manifest-ports`
(2026-12-01), on top of `agent/home-server-registry-service-api` (PR #294).

| source | what it shows |
|---|---|
| `projects/PresuPro_sandbox/backend/` | the running service: FastAPI routes `api/routes.py`, services `services/*` (estimates, billing, invoicing, exporter, pricing), Registry client `adapters/registry.py`, Holded client `adapters/holded.py`, SQLite storage `storage/*` |
| `projects/PresuPro_sandbox/core/models.py` | the request and answer models (`CreateEstimateRequest`, `Estimate`, `EstimateZone`, `EstimateItem`, `EstimateTotals`, `RegistryProjectSnapshot`, `Client`) |
| `projects/PresuPro_sandbox/mcp/presupro_mcp_server.py` | the MCP surface (FastMCP), used by agents before Cabinet Kernel |
| `projects/PresuPro_sandbox/specs/base/global_spec.json` | the standard v1 specification; refused by the Factory, not a source of norm |
| `platform/manifest/presupro.json` | the declared surface: capabilities, instances, `ports`, known defects; `origin: declared` |
| `tools/platform_surface_gate.py` | checks the record against the code, ports included |
| `platform/home_server/` | how PresuPro runs on the home server and reaches Registry |

## Earlier research

| where (Spec Workbench) | what |
|---|---|
| `examples/cabinet-backend/presupro_estimate_lineage_discovery.md` | estimate identity, versions and lineage as PresuPro exposes them |
| `examples/cabinet-backend/PRESUPRO_IDENTITY_PLAN.md` | no stable ids for zones and items; the compatibility plan |
| `experiments/cabinet-vault/presupro_estimate_box_v0.yaml` | PresuPro as a self-describing box (exploratory) |
| commits `68182802`, `da82a2d8`, `8d85a740`, `32275266` | currency, pricing semantics and monetary probes of PresuPro estimates |

## Decisions of other cases that bind PresuPro

| case | decision | what it asks of PresuPro |
|---|---|---|
| registry | R0-80, R0-83 | keep no customer fiscal or contact data; read billing per document |
| registry | R0-82 | a kept snapshot holds only id, alias, status, `customer_ref` |
| registry | R0-88 | links between services are made by the agent through Kernel |
| registry | A09 | PresuPro's token: validate, read context, read billing, list and read artifacts |
| cabinet-kernel | K-14 | every port carries a disclosure class; the agent sees digests of non-open values |
