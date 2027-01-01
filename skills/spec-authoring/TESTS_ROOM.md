# The tests' room

The tests of the accepted decisions are prepared beside the specification, in a chat of
their own. The room's state is in files, so the chat can be closed and another one can
go on. Its graph is `tests`:

```bash
python tools/design_kernel_shadow.py <project> --graph tests
```

Its steps: the plan, the check of the surface, the authors and their judge, the diagnosis of the first run.

## Who acts

| Who | Does | Does not |
|---|---|---|
| Orchestrator | Runs the graph, hands out the tasks, brings questions to the owner | Writes no test and no text of a state |
| Researcher | Answers the three questions about one decision | Sees no code |
| Author of State 2 | Changes a decision the plan stops on | |
| Owner of the surface | Keeps the one list of what a test may call, with States 5 and 6 | Leaves a point of entry unnamed |
| Author of the tests | Writes one decision's file from the documents and the list; corrects it once | Sees no code, no run and no test written before |
| Judge | Names the faults the file would let pass; reads why the author declined any | Has not written it; writes no test |
| Diagnostician | Names the cause of what the first run left | Wrote neither the tests nor the code; corrects nothing |
| Owner | Decides the product's questions, agrees to every paid check | |

The room never edits a decision. What it finds goes to the author of State 2.

## The plan

The room can start as soon as State 2 is written in its form. Given States 5 and 6 as well,
the researcher found no more defects of the decisions on Registry (four decisions, twice).

```bash
python tools/tests_plan.py status "$CASE"                  # what is open; asks nobody
python tools/tests_plan.py check "$CASE" --only A09 A13    # asks a model, up to three questions a decision
python tools/tests_plan.py set "$CASE" code "A13 rule 7 not_visible" --reason "..."
python tools/tests_plan.py set "$CASE" author "A13 A13-2 condition" --reason "..." --show "a case" --show "another"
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
| `author` | The rule is clear and only a case is missing: the test's author owes the cases given with `--show` |

`author` takes one stop at a time, and only `unshown` or `condition`: where a test and a rule differ, the text is corrected.
One stop may lack several conditions, so name a case for each. The case does not hold the plan any more. It holds the
tests: see `confirm` below.

One cause often stops several items: change the decision once, or name all the keys in one `set`.
An entry holds while the text of its item does. An edit of a decision asks again about that
decision only; an edit elsewhere asks again where a quoted passage is gone.

The answers are a model's reading. Of ten defects of Registry's decisions that were found only by
writing and reviewing its tests, the three questions name eight. The two they miss: a repeated check
no history reaches (the model invented a history for it), and a test that says "refused" where the
request is answered. So the plan does not replace the review of the written tests.

## The surface

One file lists what a test may call, before the authors start: `tests/semantic/RUNTIME_SURFACE.md`.
Its tables begin with `call` (through the application's public surfaces) or `capability` (beside or
below them):

```text
| call | reaches |
| `lend(book, days=…)` → answer | `api.serve_request` |

| capability | enters | reaches |
| `clock.set`, `clock.advance` | `clock` | `clock.recorded_now` |
| `restart()` | `outside` | `lifecycle.start` |
```

`enters` is `outside` (the environment, files, a start and a stop), or the seams the capability takes,
by the names State 6 gives them in bold under "Test seams". A property a rule demands is no point of
entry: that a transaction rolls back does not say where a test may fail it.
The calls of an object stand in the first column one by one, as `clock.set` does. Given in the row's text
they are held to nothing: on the kernel a test calling `clock.advance(weeks=1)` passed.
A parameter every call takes is written once, in the conventions above the tables: `actor=…`.

Two things the check cannot see, and the author then guesses. Say in the row:

- **The form of a value.** A capability that takes "a value" says which: plain ones only, or records too, and
  how a record is written. `bind_constant(name, value)` carried JSON and nothing else; a list of records arrived
  as dictionaries, and the application broke on them.
- **What a second one of a kind starts with, and how it is filled.** `connection.add_confirmed(project_id)` made a
  second project with an empty folder of its own, while `source.put` writes only into the first one's.

```bash
python tools/tests_surface.py status "$CASE"    # asks nobody: names against names, calls against parameters
python tools/tests_surface.py uses "$CASE"      # the calls and the seams each test takes
python tools/tests_surface.py align "$CASE" --only test_a07_publication    # its author read the list as it stands
```

| Stops when | Who settles it |
|---|---|
| A call is followed by words and cannot be read: `call` → answer | The owner of the surface |
| A capability does not say where it enters | The owner of the surface |
| It enters by a seam State 6 does not name | State 6 names the point, or the capability goes |
| It reaches a name States 4 to 7 do not have | The owner of the surface |
| A test calls what is not listed, or with other parameters | The owner of the surface or the test's author |
| A test was never read against the list, or a row it leans on changed since | The test's author, then `align` |

On Registry before its first run, with `enters` filled in afterwards from the case's own record of its
capabilities, the check names every one of the 14 witnesses that failed there for want of a seam. It also
stops on the clock and the failing store, which States 5 and 6 supported in other places: a seam has one
home. The tool does not judge whether a capability called `outside` really is.

## The authors and the judge

Four steps a decision, each one question to a model: `write`, `judge`, `correct`, `review`. `review` is asked only when the
author declined something: the judge reads the reasons, so that nobody else has to. What he does not uphold, naming the listed
calls that would show it, goes back to the author once. Declined a second time and still not upheld, it stops as disputed, and
the orchestrator settles it with `close`; the owner is asked only what the product should do.

```bash
python tools/tests_author.py status "$CASE"                    # what each decision waits for; asks nobody
python tools/tests_author.py run "$CASE" --only A07 --steps 3  # of the model's quota: agree on it with the owner
python tools/tests_author.py take "$CASE" A07                             # hold a kept answer again; asks nobody
python tools/tests_author.py close "$CASE" A07 F3 --reason "..."          # or --tests test_x "test_y[case]"
python tools/tests_author.py prove "$CASE" DIR3/evidence.json             # a run with the faults the tests are said to notice
python tools/tests_author.py adopt "$CASE" A07 --reason "..."             # a file from before, or changed by hand
python tools/tests_author.py without "$CASE" A21 --reason "a review: nothing runs"
```

A decision whose plan hands over cases (`author`) has a fifth, `confirm`. The author gets them under `must_show`, and the
judge, who read the file without the plan, is then given each by name and names the tests that show it. A case he does not
find goes to the author as a finding, and he looks once more after the correction. His word holds for the file as it stood:
any later change asks again. No decline and no `close` stands for it. Not found twice, or declined, the case stops the
tests: mend the test by hand and `adopt` it, or settle the stop otherwise in the plan.

The author gets States 2, 5 and 6, the surface and what the plan says of the decision, not State 7: a value that stands only in a note is then
missed here, and not first by the one who writes the code. What the documents leave open the author leaves out
and says so at the end of the file, `# UNSETTLED: ...`; `status` shows those lines beside what the judge found
no call for. They are work for the author of State 2 or the owner of the surface.

The judge gets the same without the plan. A finding of his about how a name is spelled gives it as the file writes it and as
the documents do, and is dropped where the documents carry the first: on the kernel's A24 he read the same eight old tests three
times, the first without this check. Seven of 8 findings of misuse then, and 41 of the 45 beyond the faults the last time, told names
apart that are the same letter for letter. The dropped ones stay in the record under `not_taken`. `status` counts the questions already asked; one whose answer was lost counts too.

An answer that breaks one of these is asked for once more and then stays outside the case, in
`tests/semantic/rejected/`:

| Held to | Why |
|---|---|
| It calls what is listed, with the parameters given | As the surface does |
| Every tagged witness has its test; every case a literal name of at most 60 characters | A case without a name cannot be followed from one version to the next; a value of 50 MB became a name once |
| A correction closes each finding with a test that is there, or declines it: `document`, `conflict` or `no_call` | The judge's list is no advice |
| A finding declined for what the documents say carries the passages, word for word; for a conflict, two that differ, and the words each has and the other has not | On the kernel's A10 25 findings of 118 were declined, many for names "in conflict" that are the same |
| A correction loses no case and changes no test or value unsaid | Two faults the first version noticed passed the corrected one |
| It changes no helper, fixture or constant that earlier tests use unsaid | On A10 one helper changed, and a test that had passed failed |

A decline that cannot be taken the second time does not cost the whole correction: the file is taken, and that finding stays open.
On A10 one inexact quotation had thrown away ten minutes of the author's work.

The kept answer is whole. When the list or a decision was wrong and not the answer, mend that and `take` it.
Nobody is asked while the list gives a call that cannot be read: no answer could use it.

The last two checks see that something changed, not whether that weakened it. Nor does a quotation show that a finding was
rightly declined, and `no_call` stands on the author's word alone: that is the judge's `review`.

Once the application has run, what `run_diagnosis` traced to the tests comes back here as a finding: a failure by its
file, an unnoticed fault by the decision its quotation stands in. So does a decision whose text changed. A cause of the tests that reaches no decision this way is a stop: quote the
decision itself, not State 6 or a note that says more of it (that belongs in the cause's note), or `keep` it. A failure is no reason to touch the file before it has a cause.

That a test notices a fault is not taken on its author's word. A finding of an unnoticed fault that is closed with a test
stays a stop until the same fault is made again with the file as it stands:

```bash
python tools/deliberate_faults.py projects/X --out DIR3 --again DIR2/faults.json     # in the Factory: the same faults by name
python tools/tests_author.py prove "$CASE" DIR3/evidence.json
```

A fault still unnoticed opens its finding again, with the test that was named. Any later change of the file asks for
the run anew; no model is asked for it. Say in the diagnosis which value or order the fault lets pass: "no test puts such
a file there" made the author of A18 damage the record more grossly than the check it was about. Seven faults were closed
there with a test, and four of them went on unnoticed.

An accepted file is no finished one either: A18's took 16 faults of 24 (the 8 cases before it 12), and four of its 23
cases failed on the unbroken application. Two waited without a number of seconds, one asked a call what the list
says it cannot show, one stood on a rule and a note that disagree.

On three decisions of Registry, with 26 faults written down beforehand, the corrected files noticed 21, the first
versions 14, and the tests of the same decisions before them 6. That was one answer of each kind, before the checks
above existed. The judge named all five faults the author of A01 had missed. Of 259 cases 27 still failed on the
unbroken application: the surface left a use open, a test was wrong, or the application was.

A16 was then done again with the finished tool: 12 faults of 13, as before, but no case lost (82 named cases became
128; the free correction had dropped 45 of 57). 20 cases failed on the unbroken application. Eight of them spoiled
one value and forgot the second rule it breaks; four stood on two rules of the decision that disagree.
The nine causes that were the tests' went back through `run_diagnosis`: one question, nine cases mended, none lost,
all 13 faults noticed. The eleven that still failed are the decision's and the application's, one of them without a
cause yet. One decision, one run: whether the author heeds the warning about a second rule unasked is not known.

The second application was Portal Deliverer, on one decision with a file from before (A2, how a photo is prepared).
The judge was told nothing of the 22 faults made beforehand in that module. Four change nothing; the old file, 3 cases,
noticed 6 of the other 18. The judge's 108 findings held all 12 it missed. One correction, taken at the first answer,
made 148 cases of the 3 and noticed all 18. Three cases failed on the unbroken application, each for one of the two
things a row of the surface did not say (above); with both supplied on a copy they pass. The author had named one of them
under `UNSETTLED` and written the two cases that need it all the same: read those lines before the first run.
One decision, one run.

The third was Cabinet Kernel, on A10 with its file from before: 11 cases, 12 faults noticed of 24 chosen beforehand. The first
correction made 87 cases; 37 failed on the unbroken application for two rows of the surface, and with those mended by hand it
noticed 17. With the two rows made clear, declines held to passages and read by the judge, a second try from the same start made
105 cases. 104 passed untouched, and it noticed 17 too: the better file by its cases, not by these faults. The judge had sent 25 declines back. Three disputes about
names that are the same letter for letter were left for the orchestrator. One decision, one run of each kind.

A24 there went through the whole room next, on the list as it then stood: 8 cases before it, 14 faults noticed of 24. One
correction made 62 cases; 56 passed untouched, and it noticed 21. The other six had one cause, a mistake of the author's: a
waiting point of one answer compared whole with one of another, which has a field more. Traced by `run_diagnosis`, they were
mended in one question, a helper and two lines, and all 62 passed. Of the three faults left one changes nothing; two are real:
a run that rests with its output already produced, and a predecessor whose port is not named as the first step's. The judge had
named, unasked, the gap known from the measure before. Seven questions of the model's.

The price is the time of a run. Each call there starts a process of its own, so the file takes two minutes with four at
once, and the same 22 faults took 40 minutes. Give `deliberate_faults.py` the file of the decision alone (`--tests`).

## The first run is a diagnosis

The first run of an assembled application proves neither the code nor the tests. It is data. Until what
it left has a cause, nothing is corrected: not the code, not a test, not a note. That the code does so
is no cause. Only a later assembly goes to acceptance, and its rules are not softened for the first one.

```bash
python tools/coverage_risk.py run projects/X --out DIR --json DIR/risk.json          # in the Factory
python tools/deliberate_faults.py projects/X --out DIR2 --limit 30                   # in the Factory; slow
python tools/run_diagnosis.py take "$CASE" --build ID --app APP --risk DIR/risk.json --junit J.xml --survived DIR2/survived.json
python tools/run_diagnosis.py check "$CASE" --app APP       # one question a function, of the model's quota
python tools/run_diagnosis.py set "$CASE" "failed tests.test_a07::test_x" no_seam --quote "..." --note "..."
python tools/run_diagnosis.py status "$CASE"                # what has no cause, and who corrects the rest
python tools/run_diagnosis.py keep "$CASE" KEY --reason "..."   # a correction nobody is going to make
```

It explains three things: places of risky functions no test reached, tests that failed, and deliberate
faults no test noticed. The last are made on a copy of the application, one small fault at a time, on
lines the tests do run: a line that ran is not a line that was checked. The Factory's
`tools/deliberate_faults.py` makes them by rule, without a model, and `--survived` takes its
`survived.json`. A fault that lived is a question: a rule without a test, a test that looks past it, or a
change that changes nothing (`not_reachable`). Of 30 on Registry its tests noticed 17; of six survivors read
by hand four were gaps and two looked harmless.

A model answers for the unreached places. The causes of the other two are entered with `set`; a key that ends with `*`
stands for all that begin so. On A10 two rows of the surface left 37 cases of 87 failing.

| Cause | Who corrects |
|---|---|
| `rule_without_test`, `decision_unclear` | The state the quoted demand stands in |
| `test_too_narrow`, `test_against_spec` | The author of the tests |
| `surface_unclear` | The owner of the surface: a row leaves a use open. Quote the row. Then its tests are read again |
| `no_seam` | State 6, where the points a test may enter are named |
| `code_against_spec` | The Factory: the code or its generator |
| `code_invented` | State 2: no document says what should happen, so it is decided first |
| `not_reachable` | Nobody |

The owner is not asked of the model: it is the earliest state that carries the quoted passage. So a note
is corrected only when the demand stands in State 7 and nowhere before it. That a note is the only home
of a refusal is itself worth a look: State 2 may owe the rule.

A new assembly is taken again. A function whose text did not change keeps its causes for the lines still
unreached; a changed one is asked again. The case keeps places and causes, never the application's code.

The answers are a model's reading, held to the documents by their quotations only. Before a correction
is made at the Factory, reproduce the fault. A percentage is no goal: a function of Cabinet Kernel had
all its lines covered and still failed.
