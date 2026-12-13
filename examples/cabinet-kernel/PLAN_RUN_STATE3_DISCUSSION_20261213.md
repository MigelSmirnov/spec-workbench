# Cabinet Kernel — where planning decisions belong

State 3 discussion, 2026-12-13. Owner choice recorded. This is input to the next
review, outside the design sources and the question ledger. Base `a100255c`
includes handoff `9ba4f6c4`. Factory `55530aa9` still holds spec `3efd39d8`.

## Fixed boundary

Keep one read-only operation `run_graph.plan_run` with its existing contract.
Only the facade coordinates the pinned graphs and their nested instances.
The caller `runs` continues to write records and advance the run. Decision 32
separates deriving a plan from executing it and delivering checked values.
A13 stays with `run_graph` as primary owner. A26 stays with `flows`.

## Owner choice confirmed on 2026-12-13

Four separately generated planning modules under one facade. Only the facade
calls them. Keep one contract for callers and isolate changes to private rules
when the intermediate contracts stay stable. Each boundary needs a named
result, an explicit consumer and evidence that facts survive the crossing.
The State 3 source and trace govern ownership.

## Questions for the review

1. **Conclusions.** Can the planner tell an undelivered list from a delivered
   empty list, and a pending empty case from its completed whole-node record?
   The operation conclusion belongs to effects (A11). The node conclusion
   must account for list assembly by run_values, even when each element
   succeeded (A13 rules 6–7, A26 rule 8). Do not require an inner element
   record for a mapped flow over an empty list.
2. **Delivery and drafts.** What does a consumer know about each receiving
   port, including the original source variant and reference (decision 82)?
   A13 rules 4–5 give failure priority over a closed guard. A draft cannot
   contribute a record to this same derivation. Which fact distinguishes an
   input still pending from an input that can never be delivered?
3. **Selection.** How is the choice among siblings distinguished from the
   choice among positions of a selected mapped flow (A13 rule 2, A26 rules
   7–8)? Preserve full element addresses. Only port lookup drops indexes
   (decisions 74 and 83). Require progress past a waiting element without
   reselecting a concluded one.
4. **Rest and outputs.** Can the final consumer distinguish a failed group
   from successful element records and a missing output from a guard-closed
   one? Preserve refusal precedence, the status implied by outstanding
   waits, and the absence of waits after termination (A14, decision 43).

An upstream conclusion enables delivery. Delivery in turn determines the
positions whose conclusions exist downstream. The four responsibilities
therefore do not imply four whole-graph passes. Keep traversal open. Require
each intermediate fact to have a named model and one owner before specifying
contracts. No particular prototype type or algorithm is evidence of necessity.

## Counterexamples to retain

- In a mapped flow with siblings a and b, after a at position 0 succeeds,
  choose b at 0 before a at 1. Ordering the returned records is independent.
- For z feeding a, permuting declarations must preserve the plan. Check
  empty, nonempty and unequal inputs. No partial list reaches a consumer.
- After c fails in c → b → a, derive b's failure first. Only the next history
  containing that record permits the draft for a.
- A mapped flow f over [] has one whole-node success without an index.
  Replanning with that record already present must return its empty output
  without selecting f again. The isolated Factory baseline produced 787
  successful records for the same element before interruption. A13 rule 6
  and A26 rule 8 already require one. Preserve this case as a witness.
  Reproducer in the Factory workspace, experimental/plan_run_experiment/scenarios.py.

## Data ownership checked before editing

The data room reports declared keys and a run_graph import for all nine
tables below. Decision 33 keeps their values with data_provider. This is
an inventory for review. Only direct use in approved contracts and notes
can justify an import under SPEC_STANDARD §7 and decision 79.

| Question | Existing tables to inspect |
|---|---|
| Conclusions | EXECUTION_STATUS_CONCLUSIONS, GROUP_CONCLUSION_RULES |
| Delivery | EDGE_DELIVERY_RULES, PORT_CLOSING_CONCLUSIONS, NODE_CONCLUSION_EFFECTS |
| Rest and outputs | WAIT_REASON_RANKS, WAIT_REASON_RESTING_STATUSES, RUN_STATUS_ENDED, MISSING_OUTPUT_REASONS |

NODE_CONCLUSION_EFFECTS also governs success of the run. RUN_STATUS_ENDED
has three further consumers, runs, store and surface. Preserve their uses.
The enum lookup confirms a total WaitReason → RunStatus mapping in
WAIT_REASON_RESTING_STATUSES. The data room's field projection reconciliation
is inapplicable to this case. It supplies no proof of consumer completeness.

## Reopening

The unchanged base was closed at round-211. Consult design_questions status
for the current round. Carry the accepted boundaries through the subsequent
states. The pre-existing State 7 review of canonical_values and service_invoker
is still pending. No export is implied by this discussion.

## Round 212 and continuation

State 3 is closed on the five module sections and two shared sections.
The disposition of T7 records the scope of the owner's confirmation.
No product decision, table value or caller-facing operation changed.
The trace retains all primary owners.

The local authoring pipeline returned state4_reviewed_flows with context
open against 1ec29de6732639d44abce120731cec92d7e8e442. The old plans still
cover their ten flows and 85 operations, but omit the new companions.
Update the affected flows before reviewing them. In particular resolve T1
by showing how the facade obtains positions, expands nested work, returns
member conclusions to the parent and distinguishes the supplied history
from work awaiting a write. Preserve the empty-list witness on replanning.

At State 5 bind the four capabilities to the facade alone. At State 6 settle
T2 with named results and explicit identities. Recheck table consumers and
the import closure against those decisions and the notes before export.
