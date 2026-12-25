# PresuPro («Сметчик»)

The platform's estimate service: calculation, versions, price catalogues and
actual purchases of a renovation estimate.

## Status

**State 0 accepted by the owner; State 1 (16 models) closed by round 12 on
2026-12-25. State 2 waits for the owner's word.** Start from
[`HANDOFF_20261225.md`](HANDOFF_20261225.md), then ask
`python tools/authoring.py next presupro`.

| file | what |
|---|---|
| `00_product.md` | State 0: the product boundary, decisions R0-01 – R0-29 and open questions OQ-01 – OQ-12; draft of 2026-12-22 for the owner's acceptance |
| `sources/owner_rules_20261223.md` | the owner's decisions about rules, moved out of the State 0 frame on 2026-12-23: input for States 1, 2 and 4 |
| `sources/boundary_review_20261222.md` | the boundary checked against the running service, operation by operation: evidence for States 5 and 6 |
| `sources/requirements_20261201.md` | the running service as of 2026-12-01: requirements PP-R01 – PP-R23, the operations Kernel can call, the register of hand changes |
| `sources/evidence_20261201.md` | Factory paths, earlier research, decisions of other cases that bind PresuPro |
| `../../experiments/presupro/PRODUCT_BRIEF.md` | the owner's requirements and decisions of 2026-12-08 and 2026-12-09 |

The Factory project `PresuPro_sandbox` runs on a standard v1 specification that
the Factory no longer accepts, so its code is maintained by hand. Hand changes
are listed in the register as evidence of what the owner uses. Neither that
code nor the old specification is a source of requirements: PresuPro is
designed anew (owner's decision, R0-24).
