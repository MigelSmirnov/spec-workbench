# PresuPro («Сметчик»)

The platform's estimate service: calculation, versions, price catalogues and
actual purchases of a renovation estimate.

## Status

**States 0, 1 (16 models) and 2 (16 decisions) were closed on 2026-12-31. On 2027-01-01
the owner made the invoice a separate document at the estimate (OR-117): States 0
and 1 (now 17 models) are revised for it, State 2 still describes the earlier scheme. State 3 has not begun. Most choices of the last two days were made by the orchestrator on the
owner's delegation and wait for the owner's review. The tests' plan is open.** Start from
[`HANDOFF_20261231.md`](HANDOFF_20261231.md), then ask
`python tools/authoring.py next presupro`.

| file | what |
|---|---|
| `00_product.md` | State 0: the product boundary, decisions R0-01 – R0-29 and open questions OQ-01 – OQ-12; draft of 2026-12-22 for the owner's acceptance |
| `sources/owner_rules_20261223.md` | the owner's decisions about rules, moved out of the State 0 frame on 2026-12-23: input for States 1, 2 and 4 |
| `sources/delegated_decisions_20261230.md` | OD-01 – OD-56: decisions taken on the owner's delegation, reversible by the owner; the section «Отменено» names the replaced ones, OD-47 and OD-48 were never used |
| `sources/boundary_review_20261222.md` | the boundary checked against the running service, operation by operation: evidence for States 5 and 6 |
| `sources/requirements_20261201.md` | the running service as of 2026-12-01: requirements PP-R01 – PP-R24, the operations Kernel can call, the register of hand changes |
| `sources/evidence_20261201.md` | Factory paths, earlier research, decisions of other cases that bind PresuPro |
| `../../experiments/presupro/PRODUCT_BRIEF.md` | the owner's requirements and decisions; first edition 2026-12-08, this one 2027-01-01, with the invoice (§7) |
| `sources/cabinet_supplier_invoice_rules.md` | rules of supplier invoices taken out of the brief, kept for Cabinet; they do not bind PresuPro |

The Factory project `PresuPro_sandbox` runs on a standard v1 specification that
the Factory no longer accepts, so its code is maintained by hand. Hand changes
are listed in the register as evidence of what the owner uses. Neither that
code nor the old specification is a source of requirements: PresuPro is
designed anew (owner's decision, R0-24).
