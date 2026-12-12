# Technical debt — operations too large to generate stably (2026-12-12)

Recorded by the owner's decision of 2026-12-12 as technical debt, beside
`TECH_DEBT_RUNTIME_20261201.md` and `TECH_DEBT_DISCLOSURE_20261201.md`. No
design state of this case is changed by this note; the debt enters State 3
as a question round when the owner opens it. Code references are to
`projects/cabinet_kernel` at code-factory `main` 898c4caf (OTK
`20261212_222450`, accepted spec `fbe77ed3`).

## The measure

Generated functions, lines from `def` to the end of the body (nested
functions counted inside their parent):

| module | function | lines | notes of the scope, characters (count) |
|---|---|---|---|
| `flows` | `prove_version` | 1 142 (`prove` nested in it, 915) | 9 241 (16) |
| `run_graph` | `plan_run` | 878 (`evaluate_graph`, 560) | 17 870 (14) |
| `store` | `record_change` | 833 | 14 763 (23) |
| `sandbox_runner` | `runner_source` | 441 | 8 054 (11) |

Every other kernel function is under 400 lines. `surface.answer_request`
(11 470 characters of notes, 22 notes) is a dispatcher, as decision 32 says,
and is not counted here.

## Debt 1 — `flows.prove_version`, one function of 1 142 lines

The proof of a flow version (A26, the phases of `ProofPhase`) is generated as
one function with the whole proof nested inside it. Decision 74 repaired a
defect of its phases; the third `flows` failure of that return was a loop
that unpacked a node's ports as a pair, against no text. A function of this
size is read by no reviewer as a whole, and a change of any of its sixteen
notes regenerates all of it.

## Debt 2 — `run_graph.plan_run`, the largest notes of the case

Decision 32 split `runs.advance_run` (11 577 characters of notes at the time)
and `sandbox.execute_function` (13 049) on the owner's rule: when a module's
change brings new defects, a decision is open or several actions hide under
one name. `plan_run` was born of that split and is now larger than either:
17 870 characters in 14 notes. It holds at least the conclusion of each
element and node, the delivery of each edge, the skip and upstream-failure
drafts, the next ready node with its sources, the waits, the status and the
outputs, at every depth of flow nodes.

Evidence that the rule applies again (handoff of 2026-12-12, open question
1):

- four sets of defects in two days, each in a new place (decisions 76, 82
  and the causes A–C; decision 83 was in `runs`, behind cause C);
- the paid microscope lens gave three generations of `evaluate_graph` in
  three shapes, 535–744 lines;
- the four defects of 2026-12-12 were repaired in the notes, not by a split:
  the shape that passed OTK is one generation and holds only while the
  inputs of `plan_run` do not change.

## Debt 3 — `store.record_change`, 833 lines

One function writes every change kind of the store (23 notes). It has not
failed in the recent returns; it is recorded for its size, and because a new
change kind regenerates all of it.

## Why it is debt and not a defect

Every function above passes OTK `20261212_222450`. The cost comes at the
next change: Route B reuses a draft only while its inputs are unchanged, so
one sentence in one note regenerates the whole function, and a large
function comes back in a new shape with new defects. The verification
returns of 2026-12-12 took four Workbench decisions and five Route B runs.

## To close

Per State 3 and decision 32: each hidden action becomes a deep module or a
public operation with a narrow interface, its own notes and its own
witnesses, so that a change regenerates only the action it touches.
Candidates to examine, not decided:

- `plan_run`: the element and node conclusions, the edge delivery and skip
  derivation, the ready node with its sources, the status and outputs;
- `prove_version`: one operation per proof phase, the version's proof
  composing them;
- `record_change`: one writer per change kind behind the one transaction.

Order the owner may choose: `plan_run` first (most defects), then
`prove_version` (the largest function), then `record_change`.
