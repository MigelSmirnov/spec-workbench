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
| PP-R02 | An operation the agent binds through Kernel has exactly one HTTP route. A capability served by several routes (the document in PDF and XLSX, the estimate with its totals, an update by PUT or PATCH) gets single-route capabilities beside it, one per route. | hand change: `estimate.export.pdf`, `estimate.export.xlsx`; open: `estimate.update` (PP-R12) |
| PP-R03 | Every bindable operation describes its inputs and outputs as **ports**, in the terms Kernel's `propose_binding` takes, so the agent copies them unchanged: name; `value_schema` in the kernel's JSON Schema subset (one `type`, no unions; a value that may be null has no `type`); carriage (`value` or `file`); media type of a file; cardinality; disclosure class; and for an input where it goes (path, query, body) and whether it is required. An object that is a model names it. | hand change: the five estimate operations; open: the rest (PP-R15) |
| PP-R04 | Ports live beside the capabilities, not inside them: describing an operation must not change the digest a binding holds, so it never invalidates the bindings already made to it. | hand change |
| PP-R05 | The ports are checked against the code — route handler, request and answer models, path placeholders, required flags, nullability, file media type, nested models, schema subset — and a disagreement stops the gate like an undeclared route. | hand change (`tools/platform_surface_gate.py`, tests) |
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
| PP-R12 | `estimate.update` gets a single-route capability with ports (PP-R02, PP-R03). | open |
| PP-R14 | The MCP `create_estimate` can link a Registry project as HTTP does. | open — known defect `mcp-create-estimate-drops-registry-link` |
| PP-R15 | Materials, pricing and invoicing operations get ports when the agent first needs to bind one; until then the record says which operations have none. | open — known defect `ports-cover-estimate-only` |
| PP-R16 | A Holded contact for a private customer is created as a person with the customer kind Registry gives. | hand change: the kind from Registry's `customer_kind`, or the tax id's form for a standalone estimate; the contact still gets no address (known defect `holded-contact-created-without-address`) |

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

## Register of hand changes

Changes made in the Factory without a design. Each one is adopted or reverted
by the design states.

| date | Factory commit | branch | requirements | what |
|---|---|---|---|---|
| 2026-12-01 | `a4adf971` | `agent/home-server-registry-service-api` (PR #294) | PP-R09, PP-R10 | Registry v2 client; billing read per document (PDF, XLSX, preview, invoice) |
| 2026-12-01 | `e99e2e45` | `agent/home-server-registry-service-api` (PR #294) | PP-R01 | manifest: the `home_server` instance and its Registry dependency |
| 2026-12-01 | `07dfaf7b` | `agent/presupro-manifest-ports` | PP-R02 – PP-R08 | manifest: `ports` and `model_sources`, export split per format, known defects; gate checks ports; server agent told to take ports from the record |
| 2026-12-01 | `10b46d43` | `agent/presupro-manifest-ports` | PP-R16 | Holded contact created as a person or a company by the customer's kind |
