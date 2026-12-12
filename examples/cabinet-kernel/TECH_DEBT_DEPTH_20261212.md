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
| `store` | `record_change` | 833 (watched, not debt) | 14 763 (23) |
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

## Watched, not debt — `store.record_change`, 833 lines

One function writes every change kind of the store (23 notes) in one
transaction under one writer; its size is the branches of the change kinds.
It has not failed in the recent returns, and the single transaction is the
invariant a split would have to keep. Its size is recorded and watched; it
becomes debt when a new change kind breaks an old one.

## Why it is debt and not a defect

Every function above passes OTK `20261212_222450`. The cost comes at the
next change: Route B reuses a draft only while its inputs are unchanged, so
one sentence in one note regenerates the whole function, and a large
function comes back in a new shape with new defects. The verification
returns of 2026-12-12 took four Workbench decisions and five Route B runs.

## The cost of a split: the seams (reviewed 2026-12-13)

A split is not free. Size in generated code costs at generation (the
generator invents more of a large function: three shapes of
`evaluate_graph`), not at reading: the notes are read top to bottom and hold
the algorithm's integrity whatever the code's shape, and a nesting such as
`plan_run → evaluate_graph` is the generator's choice, gone at the next
generation unless the spec declares the boundary. But each new interface is a
place where one rule must be said on both sides or have one home, and the
defects of 2026-12-12 sat on such seams:

- cause C: a source lost its variant when it reached another port across a
  flow node's boundary (decision 82);
- decision 83: "a `NodePorts` is found by node ids alone" was written for
  `plan_run` (decision 74) and not for `runs`, which looks the same thing up
  from its side.

So a split is justified by where the defects arise, not by size: proven for
`plan_run`, cheap for `prove_version`, not needed yet for `record_change`.

## To close

Per State 3 and decision 32: each hidden action becomes a deep module or a
public operation with a narrow interface, its own notes and its own
witnesses, so that a change regenerates only the action it touches.
Candidates to examine, not decided:

- `plan_run`: the element and node conclusions, the edge delivery and skip
  derivation, the ready node with its sources, the status and outputs. Each
  link reads the result of the one before, so the intermediate results
  become named models of the spec (for example the node conclusions and the
  edge states), each with one home, never a dozen arguments passed between
  operations; otherwise the split spreads the shared state across
  signatures and moves the defects onto the seams. Causes A, B and C of
  2026-12-12 sat in three different links: the boundaries are visible.
- `prove_version`: one operation per proof phase, the version's proof
  composing them. The phases run in order and share little: each passes or
  returns a `ProofFailure`; the interface is narrow.
- `record_change`: not split while it is watched (above).

Order the owner may choose: `prove_version` is the cheapest and safest
split; `plan_run` the most needed and the hardest.
