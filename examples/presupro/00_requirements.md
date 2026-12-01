# PresuPro — requirements table

Owner input for State 0, opened 2026-12-01. Each row is a requirement the
design must record as a decision (or narrow, or replace, saying so). Status
says where the running code stands today:

- **in force** — the code does it and the gate or tests check it;
- **hand change** — done by hand in the Factory without a design (register below);
- **open** — not done; the reason is in the row.

## A. Described for the platform (manifest)

The owner's principle (2026-12-01): Cabinet Kernel knows nothing of any service.
It checks and records functions and flows; a service is usable by the agent
only as far as its manifest record describes it. A service that is described
badly is a defect of the service, not a gap the agent fills by guessing.

| id | requirement | status |
|---|---|---|
| PP-R01 | Every operation PresuPro exposes, over HTTP or MCP, is declared as a capability in `platform/manifest/presupro.json` with its effect class, idempotency key and replay; an undeclared or vanished operation stops the gate. | in force |
| PP-R02 | An operation the agent binds through Kernel has exactly one HTTP route. A capability served by several routes (the document in PDF and XLSX, the estimate with its totals, an update by PUT or PATCH) gets single-route capabilities beside it, one per route. | hand change: `estimate.export.pdf`, `estimate.export.xlsx`, `estimate.update.patch`, `materials.update.patch`, `materials.detail.read` (section D) |
| PP-R03 | Every bindable operation describes its inputs and outputs as **ports**, in the terms Kernel's `propose_binding` takes, so the agent copies them unchanged: name; `value_schema` in the kernel's JSON Schema subset (one `type`, no unions; a value that may be null has no `type`); carriage (`value` or `file`); media type of a file; cardinality; disclosure class; and for an input where it goes (path, query, body) and whether it is required. An object that is a model names it. | hand change: all 27 operations Kernel can call (section D) |
| PP-R04 | Ports live beside the capabilities, not inside them: describing an operation must not change the digest a binding holds, so it never invalidates the bindings already made to it. | hand change |
| PP-R05 | The ports are checked against the code — route handler, request and answer models, path placeholders, required flags, nullability, file media type, nested models, schema subset — and a disagreement stops the gate like an undeclared route. | hand change (`tools/platform_surface_gate.py`, tests); the gate also refuses length bounds (PP-R17), a query input of a method with a body and an untyped path or query input (PP-R19) |
| PP-R06 | Each port's disclosure class is PresuPro's statement of what the value can carry: `client_name`, `notes`, `registry_project`, `client` and every document `personal_data`; zones, items and totals `business_confidential`; ids, status, dates, flags `open`. | hand change |
| PP-R07 | A refusal is described where the caller meets it: 404 unknown estimate or Registry project, 409 archived project, erased or restricted customer, duplicate id or locked estimate, 502 Registry unreachable. The agent learns the codes from the record, because Kernel withholds a refusal's text when the call carried personal data. | hand change (ports notes); the codes in force |
| PP-R08 | While PresuPro has no design, every hand change names its PP-R ids in the Factory commit and in the register below, and the record carries the known defect `hand-maintained-without-workbench-spec`. | in force |

## B. Customer and project data (Registry)

| id | requirement | status |
|---|---|---|
| PP-R09 | PresuPro speaks the Registry v2 service API with its own token and only the operations that token allows (Registry A09). | hand change |
| PP-R10 | An estimate linked to a Registry project keeps no customer fiscal or contact data; the tax id and legal name are read from Registry for each document — PDF, XLSX, invoicing preview, invoice — and never stored (Registry R0-80, R0-83). An erased or restricted customer refuses the document. | hand change |
| PP-R11 | The snapshot a linked estimate keeps holds only identity: project id, alias, status, `customer_ref` (Registry R0-82). | **open** — the snapshot keeps the display name and the address; Registry's `read_project_context` gives no alias yet. Known defect `snapshot-keeps-registry-personal-values` |
| PP-R13 | A linked estimate needs no person's name: the label it shows comes from the project's alias. | **open** — `client_name` is required by the model. Known defect `client-name-required-for-linked-estimate`; owner question Q1 |

## C. Open operations

| id | requirement | status |
|---|---|---|
| PP-R12 | `estimate.update` gets a single-route capability with ports (PP-R02, PP-R03). | hand change: `estimate.update.patch`; PUT is the same handler and has no projection |
| PP-R14 | The MCP `create_estimate` can link a Registry project as HTTP does. | open — known defect `mcp-create-estimate-drops-registry-link` |
| PP-R15 | Every operation Kernel can call has ports, all at once (owner, 2026-12-01: "all operations, now"); a bindable capability without ports stops the gate. | hand change: section D; completeness test in `tools/test_platform_surface_gate.py` |
| PP-R16 | A Holded contact for a private customer is created as a person with the customer kind Registry gives. | hand change: the kind from Registry's `customer_kind`, or the tax id's form for a standalone estimate; the contact still gets no address (known defect `holded-contact-created-without-address`) |

## D. Every operation Kernel can call (2026-12-01)

The functional surface of PresuPro for the agent, generated from
`platform/manifest/presupro.json` at Factory `7b92eb2f`. `?` marks an optional
input; the class of a port is <sub>o</sub> open, <sub>b</sub>
business_confidential, <sub>p</sub> personal_data.

| group | operation (capability) | route | effect | inputs | outputs |
|---|---|---|---|---|---|
| estimates | `estimate.create` | `POST /estimates` | draft-write | id?<sub>o</sub>, client_name<sub>p</sub>, project_type<sub>b</sub>, project_id?<sub>o</sub>, zones?<sub>b</sub>, iva_percent?<sub>o</sub>, notes?<sub>p</sub> | id<sub>o</sub>, status<sub>o</sub>, client_name<sub>p</sub>, project_type<sub>b</sub>, zones<sub>b</sub>, iva_percent<sub>o</sub>, notes<sub>p</sub>, locked<sub>o</sub>, created_at<sub>o</sub>, updated_at<sub>o</sub>, registry_project<sub>p</sub>, client<sub>p</sub>, invoice_ref<sub>b</sub> |
| estimates | `estimate.detail.read` | `GET /estimates/{estimate_id}` | read | estimate_id<sub>o</sub> | id<sub>o</sub>, status<sub>o</sub>, client_name<sub>p</sub>, project_type<sub>b</sub>, zones<sub>b</sub>, iva_percent<sub>o</sub>, notes<sub>p</sub>, locked<sub>o</sub>, created_at<sub>o</sub>, updated_at<sub>o</sub>, registry_project<sub>p</sub>, client<sub>p</sub>, invoice_ref<sub>b</sub> |
| estimates | `estimate.totals.read` | `GET /estimates/{estimate_id}/totals` | read | estimate_id<sub>o</sub> | materials_subtotal<sub>b</sub>, labor_subtotal<sub>b</sub>, margin_total<sub>b</sub>, taxable_subtotal<sub>b</sub>, iva_total<sub>b</sub>, grand_total<sub>b</sub>, discount_total<sub>b</sub>, currency<sub>o</sub>, iva_breakdown<sub>b</sub> |
| estimates | `estimate.list.kernel` | `GET /kernel/estimates` | read | client_name?<sub>p</sub>, status?<sub>o</sub> | estimates<sub>p</sub> |
| estimates | `estimate.update.patch` | `PATCH /estimates/{estimate_id}` | draft-write | estimate_id<sub>o</sub>, client_name?<sub>p</sub>, project_type?<sub>b</sub>, zones?<sub>b</sub>, status?<sub>o</sub>, iva_percent?<sub>o</sub>, notes?<sub>p</sub>, client?<sub>p</sub>, registry_project?<sub>p</sub> | id<sub>o</sub>, status<sub>o</sub>, client_name<sub>p</sub>, project_type<sub>b</sub>, zones<sub>b</sub>, iva_percent<sub>o</sub>, notes<sub>p</sub>, locked<sub>o</sub>, created_at<sub>o</sub>, updated_at<sub>o</sub>, registry_project<sub>p</sub>, client<sub>p</sub>, invoice_ref<sub>b</sub> |
| estimates | `estimate.delete` | `DELETE /estimates/{estimate_id}` | destructive | estimate_id<sub>o</sub> | deleted<sub>o</sub> |
| estimates | `estimate.export.pdf` | `GET /estimates/{estimate_id}/export/pdf` | read | estimate_id<sub>o</sub> | document<sub>p</sub> |
| estimates | `estimate.export.xlsx` | `GET /estimates/{estimate_id}/export/xlsx` | read | estimate_id<sub>o</sub> | document<sub>p</sub> |
| invoice (Holded) | `invoicing.preview` | `GET /estimates/{estimate_id}/invoicing/preview` | read | estimate_id<sub>o</sub>, doc_type?<sub>o</sub> | estimate_id<sub>o</sub>, doc_type<sub>o</sub>, provider<sub>o</sub>, payload<sub>p</sub>, warnings<sub>o</sub>, totals<sub>b</sub> |
| invoice (Holded) | `invoicing.convert` | `POST /estimates/{estimate_id}/convert` | external-effect | estimate_id<sub>o</sub> | id<sub>o</sub>, status<sub>o</sub>, client_name<sub>p</sub>, project_type<sub>b</sub>, zones<sub>b</sub>, iva_percent<sub>o</sub>, notes<sub>p</sub>, locked<sub>o</sub>, created_at<sub>o</sub>, updated_at<sub>o</sub>, registry_project<sub>p</sub>, client<sub>p</sub>, invoice_ref<sub>b</sub> |
| materials | `materials.list.kernel` | `GET /kernel/materials` | read | query?<sub>b</sub>, category?<sub>b</sub> | materials<sub>b</sub> |
| materials | `materials.detail.read` | `GET /materials/{material_id}` | read | material_id<sub>o</sub> | id<sub>o</sub>, name<sub>b</sub>, category<sub>b</sub>, unit<sub>b</sub>, aliases<sub>b</sub>, products<sub>b</sub> |
| materials | `materials.create` | `POST /materials` | draft-write | id?<sub>o</sub>, name<sub>b</sub>, category<sub>b</sub>, unit<sub>b</sub>, aliases?<sub>b</sub>, products?<sub>b</sub> | id<sub>o</sub>, name<sub>b</sub>, category<sub>b</sub>, unit<sub>b</sub>, aliases<sub>b</sub>, products<sub>b</sub> |
| materials | `materials.update.patch` | `PATCH /materials/{material_id}` | draft-write | material_id<sub>o</sub>, name?<sub>b</sub>, category?<sub>b</sub>, unit?<sub>b</sub>, aliases?<sub>b</sub>, products?<sub>b</sub> | id<sub>o</sub>, name<sub>b</sub>, category<sub>b</sub>, unit<sub>b</sub>, aliases<sub>b</sub>, products<sub>b</sub> |
| materials | `materials.delete` | `DELETE /materials/{material_id}` | destructive | material_id<sub>o</sub> | deleted<sub>o</sub> |
| materials | `prices.refresh.kernel` | `POST /kernel/materials/{material_id}/prices:update` | external-effect | material_id<sub>o</sub> | snapshots<sub>b</sub> |
| stores | `stores.list.kernel` | `GET /kernel/stores` | read | — | stores<sub>o</sub> |
| stores | `store.search_products` | `POST /stores/brico_depot/products:search` | external-effect | query<sub>b</sub>, limit?<sub>o</sub> | products<sub>b</sub> |
| price book | `pricing.seed_meta.kernel` | `GET /kernel/pricing/seed-meta` | read | — | record<sub>b</sub> |
| price book | `pricing.units.kernel` | `GET /kernel/pricing/units` | read | — | records<sub>b</sub> |
| price book | `pricing.categories.kernel` | `GET /kernel/pricing/categories` | read | public?<sub>o</sub> | records<sub>b</sub> |
| price book | `pricing.services.kernel` | `GET /kernel/pricing/services` | read | category_id?<sub>o</sub>, category_slug?<sub>o</sub>, public?<sub>o</sub> | records<sub>b</sub> |
| price book | `pricing.service.kernel` | `GET /kernel/pricing/services/{id_or_slug}` | read | id_or_slug<sub>o</sub>, public?<sub>o</sub> | record<sub>b</sub> |
| price book | `pricing.packages.kernel` | `GET /kernel/pricing/packages` | read | public?<sub>o</sub> | records<sub>b</sub> |
| price book | `pricing.package.kernel` | `GET /kernel/pricing/packages/{id_or_slug}` | read | id_or_slug<sub>o</sub>, public?<sub>o</sub> | record<sub>b</sub> |
| price book | `pricing.coefficients.kernel` | `GET /kernel/pricing/coefficients` | read | — | records<sub>b</sub> |
| service | `health` | `GET /health` | read | — | status<sub>o</sub> |

Not callable by Kernel, and why:

| capability | why | what the agent binds instead |
|---|---|---|
| `estimate.update`, `materials.update` | PATCH and PUT routes | `estimate.update.patch`, `materials.update.patch` |
| `estimate.read` | the estimate and its totals, two routes | `estimate.detail.read`, `estimate.totals.read` |
| `estimate.export` | PDF and XLSX, two routes | `estimate.export.pdf`, `estimate.export.xlsx` |
| `materials.search` | list and one material, two routes | `materials.list.kernel`, `materials.detail.read` |
| `pricing.read` | eight routes | the eight `pricing.*.kernel` |
| `stores.list`, `estimate.list`, `prices.refresh` | answer a JSON array; Kernel takes an object (known defect `array-answers-not-bindable`) | `stores.list.kernel`, `estimate.list.kernel`, `prices.refresh.kernel` |
| `materials.attach_product_link` | MCP only | a flow: `materials.detail.read`, change `products`, `materials.update.patch` |

| id | requirement | status |
|---|---|---|
| PP-R17 | A port schema uses only what Kernel checks correctly at run time: no `minLength`, `maxLength`, `minItems`, `maxItems` (Kernel reads every JSON number as a float and refuses these as invalid at run time, though `propose_binding` accepts them; a Kernel defect). | hand change (`8bc4675c`) |
| PP-R18 | Every operation Kernel binds answers a JSON object whose fields are the outputs. An operation that answers an array or a free dictionary gets an object twin under `/kernel/...`; the plain route keeps its shape for the frontend and MCP. | hand change (`7b92eb2f`) |
| PP-R19 | An input goes where Kernel places it: path placeholders and query values carry a scalar type; a method with a body (POST, PUT, PATCH) takes its inputs in the body only. `invoicing.convert`'s `doc_type` and `allow_zero_prices` are query arguments, so a binding cannot set them and the defaults apply. | hand change (`7b92eb2f`) |
| PP-R20 | An output schema is no stricter than the model: an estimate item's `type` is any string. | hand change (`7b92eb2f`) |
| PP-R21 | The store search is an operation of the backend (`POST /stores/brico_depot/products:search`); the MCP tool calls it instead of searching itself. | hand change (`7b92eb2f`) |
| PP-R22 | The description is proved by Kernel's own code, not by the gate's copy of its rules: every port set passes `bindings._validate_binding`, and every real answer of PresuPro on a temporary database passes `fit_port_value`. | hand change (`tools/test_presupro_ports_runtime.py`; files, `invoicing.convert` and the price-book details not called) |
| PP-R23 | Describing an operation never changes a capability a binding may hold: the capability's text is in its digest; prose goes to ports or the instance. | hand change (`543793b6`, after the pin was refused for `71cec27e` and `90db9f10`) |

## Questions for the owner

- **Q1** (PP-R13). For an estimate linked to a project, should `client_name`
  become optional and the label come from Registry's alias, or stay a free
  label the agent fills with the alias?
- **Q2** (PP-R09, Registry R0-88). PresuPro reads Registry directly with its
  own token, as Registry A09 allows. R0-88 makes links between services the
  agent's, through Kernel. Is reading the project and the billing at document
  time a service's own read (stays direct), or a link the agent should make
  through Kernel (PresuPro then takes the billing as an input)?
  **Answered by the owner, 2026-12-01 — for now:** a service's own reads stay
  direct with its token (A09): PresuPro checks the project and reads the
  billing per document itself. What connects services — publishing an
  estimate to the Portal, linking a document to a project — goes through the
  agent and Kernel (R0-88). The cost is that each new service that needs a
  Registry read is a new row of Registry's rights and a Registry release; the
  owner returns to "every read through Kernel" when the services grow in
  number.
- **Q3** (PP-R15). Describe the ports of every operation now, or each when it
  is first bound?
  **Answered by the owner, 2026-12-01:** every operation, now (section D).

## Register of hand changes

Changes made in the Factory without a design. Each one is adopted or reverted
by the design states.

| date | Factory commit | branch | requirements | what |
|---|---|---|---|---|
| 2026-12-01 | `a4adf971` | `agent/home-server-registry-service-api` (PR #294) | PP-R09, PP-R10 | Registry v2 client; billing read per document (PDF, XLSX, preview, invoice) |
| 2026-12-01 | `e99e2e45` | `agent/home-server-registry-service-api` (PR #294) | PP-R01 | manifest: the `home_server` instance and its Registry dependency |
| 2026-12-01 | `07dfaf7b` | `agent/presupro-manifest-ports` | PP-R02 – PP-R08 | manifest: `ports` and `model_sources`, export split per format, known defects; gate checks ports; server agent told to take ports from the record |
| 2026-12-01 | `10b46d43` | `agent/presupro-manifest-ports` | PP-R16 | Holded contact created as a person or a company by the customer's kind |
| 2026-12-01 | `543793b6` | `agent/presupro-manifest-ports` | PP-R04, PP-R23 | bound capabilities restored byte-identical so the kernel can move its pin |
| 2026-12-01 | `8bc4675c` | `agent/presupro-manifest-ports` | PP-R17 | length bounds dropped from ports; the gate refuses them |
| 2026-12-01 | `7b92eb2f` | `agent/presupro-manifest-ports` | PP-R02, PP-R03, PP-R12, PP-R15, PP-R18 – PP-R22 | every operation described and callable: object twins, single-route projections, store search in the backend, gate rules, run-time proof |
