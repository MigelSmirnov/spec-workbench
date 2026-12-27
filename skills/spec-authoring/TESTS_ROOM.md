# The tests' room

The tests of the accepted decisions are prepared beside the specification, in a chat of
their own. The room's state is in files, so the chat can be closed and another one can
go on. Its graph is `tests`:

```bash
python tools/design_kernel_shadow.py <project> --graph tests
```

Built so far: the plan, the first step. The later steps are listed below as the intended
order; no tool runs them yet.

## Who acts

| Who | Does | Does not |
|---|---|---|
| Orchestrator | Runs the graph, hands out the tasks, brings questions to the owner | Writes no test and no text of a state |
| Researcher | Answers the three questions about one decision | Sees no code |
| Author of State 2 | Changes a decision the plan stops on | |
| Owner | Decides the product's questions, agrees to every paid check | |

The room never edits a decision. What it finds goes to the author of State 2.

## The plan

The room can start as soon as State 2 is written in its form. Given States 5 and 6 as well,
the researcher found no more defects of the decisions on Registry (four decisions, twice).

```bash
python tools/tests_plan.py status "$CASE"                  # what is open; asks nobody
python tools/tests_plan.py check "$CASE" --only A09 A13    # asks a model, up to three questions a decision
python tools/tests_plan.py set "$CASE" code "A13 rule 7 not_visible" --reason "..."
python tools/tests_plan.py brief "$CASE"                   # what the authors of the tests are given
```

`check` spends the model's quota: agree on it with the owner. `status` names the number of
questions waiting. An answer is asked for once more when it passes an item over or quotes what
is not there.

| Question | Stops when |
|---|---|
| `shown`: which tests show each rule and invariant | No test shows it |
| `conditions`: does a test break on each condition of an invariant alone; does each test agree with the rules | None does; the test and the rules differ, or the test claims more than it shows |
| `reach`: can each situation happen in the first release and be seen from outside | It cannot; it cannot be seen |

What is shown only in part does not stop. It goes to the test's author as cases, with what the
documents do not settle yet.

Close a stop by changing the decision, or with an entry when the text is right:

| Fate | Meaning |
|---|---|
| `code` | No surface shows it: the Factory checks it on the code |
| `outside` | A release, a deployment or another product keeps it |
| `wrong` | The answer is mistaken |

One cause often stops several items: change the decision once, or name all the keys in one `set`.
An entry holds while the text of its item does. An edit of a decision asks again about that
decision only; an edit elsewhere asks again where a quoted passage is gone.

The answers are a model's reading. Of ten defects of Registry's decisions that were found only by
writing and reviewing its tests, the three questions name eight. The two they miss: a repeated check
no history reaches (the model invented a history for it), and a test that says "refused" where the
request is answered. So the plan does not replace the review of the written tests.

## After the plan

1. **The surface**, with States 5 and 6: one owner of the calls, the helpers and the points where a
   test may replace a clock or fail a store. It is fixed before the authors start: on Registry 26 tests
   were realigned when it changed under them.
2. **Authors**, one file a decision, in parallel; then a judge who wrote none of them.
3. **The run**, when there is code. Coverage by branches and CRAP then ask the opposite question: which
   code does no test reach? Each uncovered branch of a risky function gets one answer: a rule without
   a test, behaviour no rule owns, or a branch nothing can enter. A percentage is no goal: a function of
   Cabinet Kernel had all its lines covered and still failed.
