# PresuPro («Сметчик»)

The platform's estimate service: calculation, versions, price catalogues and
actual purchases of a renovation estimate.

## Status

**State 0, a draft under the owner's review.** Start from
[`HANDOFF_20261222.md`](HANDOFF_20261222.md), then ask
`python tools/authoring.py next presupro`.

| file | what |
|---|---|
| `00_product.md` | State 0: the product boundary, draft of 2026-12-09 |
| `sources/requirements_20261201.md` | the running service as of 2026-12-01: requirements PP-R01 – PP-R23, the operations Kernel can call, the register of hand changes |
| `sources/evidence_20261201.md` | Factory paths, earlier research, decisions of other cases that bind PresuPro |
| `../../experiments/presupro/PRODUCT_BRIEF.md` | the owner's requirements and decisions of 2026-12-08 and 2026-12-09 |

The Factory project `PresuPro_sandbox` runs on a standard v1 specification that
the Factory no longer accepts, so its code is maintained by hand. Every hand
change goes into the register until the design adopts or reverts it. The old
specification is not a source of requirements (owner's decision).
