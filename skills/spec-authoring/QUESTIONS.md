# Questions before generation

A design state is closed when the model that will generate from it has nothing
left to guess about what that state decides. Gates check the form of a text; they
cannot see a decision nobody made. This method asks instead.

## Why the generator's own model

Cabinet Flow's build passed every gate and linker check while no end-to-end path
worked; three quarters of the audited defects were decisions nobody had made, and
ten generations of one module passed the gates with ten different meanings
(Factory `docs/CABINET_FLOW_SPEC_AUDIT_20260927.md`). Asked before generation,
the same model named 86% of those decisions, most in every run, and often wrote
down the very wrong value it later generated. Its open questions are the choices
it would otherwise make silently.

## A round

```bash
python tools/design_questions.py ask examples/<case> --state <N>
python tools/design_questions.py dispose examples/<case> --state <N> --topic T3 \
    --fixed <commit> | --carried <later state|generation|factory_checks|deploy> --what <text> | --accepted <reason>
python tools/design_questions.py status examples/<case> --state <N>
python tools/design_questions.py carried examples/<case> [--to <layer>]
```

**One round per change** (owner decision 2026-11-08, #147, comment
6721261089). A round reviews only the units that need one: never reviewed, or
changed since their latest review. A state is closed when the latest round
on each unit's current text raised no open contradiction against it and every
other judged topic of that round has an author disposition (below, "Closing a
round"). No second round is asked on the same text.

`ask` gives the prompt of the layer (owner decision 2026-11-08, #147): in
States 0–5 the open units of State N whole, the closed units of N that name a
changed decision, and of the earlier states the units that define what the open
units name (a decision, a model, an operation, an INV-* or R-* id) or that name
what they define — the earlier texts whole only when that cannot be decided,
and the round says why (`questions_workbench/layer_prompt.py`). It gives it
(for State 7: one generated module's
prompt, below; State 6 has no round of its own) to several
independent reviews (three by default) with the
state's `question_scope` from `authoring_sequence.json`, then
groups their open points into topics, and has every topic raised by two or more
reviews judged (below) — in States 0–5 also a topic one review raised with a
witness. The round is kept under
`examples/<case>/questions/state<N>/round-<k>/`: each review, and `summary.json`
with the texts' digests, every topic, how many reviews raised it and, for a
repeated topic, its judgement.

The instruction of a review in States 0–5 says three things (owner decision
2026-11-08, item 5): **what the layer decides** — its `owns` and its
`question_scope`; **what changed** — the units under review, each with its
diff; and **what it receives** — the obligations earlier layers carried here
(and the topics their authors carried here by a disposition), with the
passages it depends on given below the instruction, and the deterministic
results at its handoff. Lists of what not to ask were removed where the scope
already excludes it (the State 2 paragraph on bound checks, the five protocol
questions, "do not propose designs"): a long "do not ask about X" list signals
an unclear layer boundary. The judge's mechanical rules are unchanged. On
client-portal the fixed part of a State 2 instruction (one unit listed, no
results) fell from 3,902 to 2,242 characters.

The selection of what a layer receives falls back to the earlier texts whole
less often (client-portal, units of State 1: 33 of 42 → 18 of 42; State 2: 25
of 41 → 14 of 41): State 0 has no earlier state and never falls back; a
level-2 section whose level-3 headings define names (`### R0-23 — …`,
`### StaffAccount`) is received by those passages, not whole; model numbers
(`M32`), a section cited by its quoted title, a module heading of one short
name (`` `api` ``) and a model's id field (`service_principal_id` for
ServicePrincipal) resolve; a qualified operation heading defines its last name
only. The closure over what the chosen passages name still runs until nothing
is added (owner review r4504187842 of #157), but through models, decisions and
operations only, not through modules or plain sections. A unit that names
nothing an earlier state defines still reads the earlier texts whole, and the
round says why.

A review whose answer is not a JSON object with `open_points` is asked once
more. When the second answer fails too, the review is kept as failed — its
answers recorded, no point taken from it, never a fabricated one — and the
round goes on with the others while at least two answered; `summary.json`
lists it under `failed_reviews`. With fewer than two answering reviews the
round is refused. Before this, one malformed answer lost a round of three
reviews already paid for (#147).

### A round is asked with its transition

The texts alone hide what the next gate will reject. On client-portal (issue
#147) States 0–7 closed over ten State 7 rounds while assembly then reported
270 messages about decisions of States 1, 2, 4 and 6. So a document round's
instruction also carries the transition of its state
(`TRANSITION_PROTOCOL.md`): the protocol's five questions, what the state owns,
the obligations earlier states carried to it with their results, what it
carries further, and the deterministic findings of its gate and checks. The
judge sees the same results and may not judge a topic answered or indifferent
when a result shows it open. The results are not design text: no quote may come
from them, they are not cut into units, and a changed result reopens no unit.
The round keeps a digest of what it was shown (`layer`).

`status` keeps two verdicts: `closed`, whether the rounds and their
dispositions closed every unit, and `ready`, which adds that the transition
holds. It exits 0 only when both do; a closed round never hides a
`not_checked` or blocking result. Per unit it reports what keeps it open — a
round it needs, an open contradiction, topics awaiting a disposition — and
what its latest round carried on (`unit_status`), and it lists what earlier
states carried to this one (`carried_in`).

A point's witness below is a **defect witness**: a history in which the texts
give two outcomes. It is not a decision's `[witness: …]` tag, which binds an
invariant to an existing check (`TRANSITION_PROTOCOL.md`, "Invariant
evidence"); whether that check asserts the invariants its item names is judged
per check after State 7, at the State 8 handoff, never in a round of State 2.
Nor is which existing check an item is bound to: of an invariant's test, a
State 2 round asks only whether its Required tests item says what must be
shown, and its judge takes a question about a binding as `later_state` 8. On
client-portal rounds 84–91 reviewers kept asking which existing check is bound
to CLK-002, because the scope still read "an invariant nothing can verify".

### State 2's own work

State 2 decides rules and invariants: what always holds, the one responsibility
that owns each invariant, and a Required tests item that says what a witness
must show. The author writes the decisions; the reviewers of a round ask why —
what is missing, which decisions contradict each other, who owns each
invariant — and the judge decides which of those questions the texts leave
open. Its check at the handoff is `invariant_tests`: every invariant has a
Required tests item.

Whether an existing check asserts what an item names is not a State 2 question
(owner decision 2026-11-08, issue #147). A new application has no code and no
checks at State 2, and the layer must work the same way for it as for a
migrated one: a decision is never fitted to the checks or the code that exist.
So a State 2 round is given neither check code nor verdicts, a `[witness: …]`
tag is only text of its item, and a changed check reopens no State 2 unit.
State 2 carries the obligation to `state8_assembly`, where `witness_material`
runs on the per-check judgement (`design_questions.py judge-checks`). A Factory
check judged `partial` or `does_not`, or whose material cannot be read whole,
is carried from there to Factory verification, addressed to the case's
`factory_checks_issue` (owner decision 2026-11-08, item 6): it does not block
State 8 or export. A State 2 invariant with no Required tests item still
blocks State 2 (`invariant_tests`). On client-portal per-check
judgement inside State 2 stopped the round on 52 `partial` verdicts out of 68
bindings and drove it to the ping-pong limit; those were gaps of Factory checks,
not of the decisions.

### The Codex CLI is the standard provider

Rounds ask through `codex exec` under the operator's ChatGPT login: `--provider codex`,
the default (owner's decision). That login does not serve the generator's model
(`gpt-5.3-codex`), so the round asks another one (`gpt-5.6-sol` by default, `--model` to
choose) and records it as `codex-cli:<model>:<reasoning>`; `status` names the provider of
the latest round. A state closed by Codex rounds is closed: no second pass with another
model is required before it is handed to the Factory. `--provider openai` asks the
generator's model through the Responses API for whoever wants that comparison.

## Judging a repeated topic

Repetition says that reviews agree a question exists, not that it matters: a
review always finds one more question, one level deeper (Cabinet Kernel, States
1 and 2 reopened on 2026-10-03: three rounds each, 2–4 new repeated topics every
time, about texts nobody had changed). So a separate judge call sorts each
repeated topic into one kind, and only two kinds keep a state open:

| kind | means | evidence the tool checks | blocks |
|---|---|---|---|
| `contradiction` | two passages say different things | two quotes, verbatim in the texts | yes |
| `consequential_gap` | two careful implementers build different behaviour that the owner, an agent, a caller or a service notices | the two behaviours and who notices; any quote verbatim in the texts | yes, when it quotes a passage; deferred otherwise (below) |
| `answered` | the texts already answer it | the answering quote, verbatim in the texts | no |
| `answered_later` | only with `--provider codex`: a later state's text already decides it | the deciding quote, verbatim in the later states' texts | no |
| `later_state` | it is outside this state's `question_scope` and belongs to a later state | a state number after this one | no |
| `judged_before` | the same question a recent round already judged non-blocking, on passages that have not changed | the prior judgement's id; its quotes still verbatim in the texts | no |
| `indifferent` | no one acts differently on any answer | the reason | no |
| `preexisting` | only with `--since`: about a passage the change did not touch | the quote, verbatim in both versions | no |
| `hypothesis` | States 0–5: a contradiction or quoted gap the judge could not give a witness | the reason no witness could be built | no; put to the next round's reviewers |

The judge reads the same `question_scope` as the reviewers. Without it, State 0
of Cabinet Kernel (its first round, 2026-10-10) was held open by seven
acceptance-mechanics topics — what puts the photo case into `pending`, the
oracle of the third-party analysis case — that belong to the rules of State 2
and their required tests: the reviewers raised them inside the scope's words,
and the judge, told only that "orders, encodings, formats, schemas, signatures,
field types and notes" are later, could not place them there. A topic outside
the state's scope is `later_state`, however real; the owning state's own round
asks it.

### A blocking topic needs a witness

A question that sounds right is not yet a defect. In States 0–5 a
`contradiction` or a `consequential_gap` that quotes a passage blocks only with
a **witness**: one admissible history in which the texts give two different
outcomes. Its parts:

- `initial` — a state the product can be in;
- `events` — the actions in order, each with who does it;
- `outcomes` — the two outcomes the texts allow; for a contradiction, the
  outcome each passage gives;
- `observer` — who sees the difference;
- `basis` — passages, verbatim, that make the history admissible: these
  actions exist and these actors may take them.

The tool checks that every part is present, that the two outcomes differ, and
that every basis passage is found verbatim, like any quote.

A topic whose evidence otherwise holds but has no complete witness is kept as a
`hypothesis`. It does not block, and it is never offered as a precedent. The
next round's reviewers are shown the latest round's hypotheses and asked to
raise one again only with a witness.

A failed quote still blocks as before: an unverified judgement is not
downgraded.

Registry State 2 (2026-10-31, spec-workbench
`experiments/registry-state2-investigation/`) is where this came from. Every
defect its 34 rounds found had a witness. Most of the long tail that kept the
state open had none: a host's sleep, an undeletable probe file, the clock
stepping back. Each was plausible, but no one showed a history in which the
product went wrong. Decided by the owner 2026-11-01.

**A single review with a witness is judged.** Reviewers may attach a witness to
a point. In States 0–5 a topic is judged when two or more reviews raise it, or
when one review raises it with a witness: an initial state, events and two
different outcomes. The judge sees that witness as a draft to check, not as
evidence. On Registry the defect "an erasure that removes nothing leaves no
entry, against R0-66" was raised by a single review in rounds 2 and 10 and
never judged. It was only judged in round 11, eight rounds after it first
appeared.

**A contradiction names what each side rests on.** In `bases`, for each of its
two passages, the judge quotes verbatim the earlier-state passage it rests on,
or gives none. A basis not found in the earlier states' texts fails the
judgement. The round keeps `unsupported_sides`, the passages that rest on no
earlier passage: usually the side to change.

On Registry round 4 the judge named a contradiction between A15 rule 6 and
A15's formal invariant without naming R0-66, the State 0 promise behind the
invariant. The author changed the invariant to agree with the defective rule,
and the defect stood seven more rounds.

State 7 keeps its own rule: a contradiction inside one module's prompt, quoted
on both sides. A witness does not apply there, nor to a `standard_violation`
in any state: its two quotes are its evidence.

### A gap no passage speaks to

On Cabinet Kernel States 2 and 5 (2026-10-05) the last three waves each raised
one new topic, never asked before, always a `consequential_gap` with no quote
and no contradiction: sandbox standard streams, the MCP listener binding, the
manifest size, what `process_count` counts. Each was a real question, but an
implementation detail no design passage spoke to, and a state needs two clean
waves in a row, which a fresh such topic every wave makes unlikely.

So a `consequential_gap` that quotes no passage does not block a state up to
State 5. The round keeps it with `deferred_to` ("State 6 contracts or State 7
notes") and counts it in `deferred_topics`; it must be answered there before
the case is assembled. A gap that quotes a passage still blocks, and its quotes
must be found verbatim — a gap anchored in a text is a defect of that text. A
deferred judgement followed as `judged_before` stays deferred. A gap blocks a
state only when it quotes that state's own documents. A gap whose every quote
lies elsewhere — in earlier states, closed by their own rounds, or in the later
texts the judge searched (notes, contracts) — is a gap of those texts: it does
not block, and the round keeps it with `quoted_elsewhere` and `deferred_to`
"the states whose texts it quotes". A contradiction blocks wherever its
passages are (owner, 2026-10-06: Cabinet Kernel State 5 round 89 blocked on
five gaps quoting States 0–2 and the notes, none quoting State 5). The judge is told
to quote every passage that bears on the gap, so a gap is deferred only when the
texts are silent. Decided by the owner 2026-10-05.

### Topics a later state already decides

The reviews read States 0..N only, so a question whose answer was written
later — an encoding in a State 7 note, a field in a State 6 contract — comes
back as a gap every round. The generator reads those later texts too, so it does
not guess there. Cabinet Kernel State 2 ran 66 rounds without closing, its
points per review flat at 66–95; on 2026-10-04 its two blocking topics (the
`idempotency_key_fields` of a `read` binding, the Content-Type of a JSON body)
were both already decided in State 7 notes, and answering them again in State 2
would have contradicted one of them.

With `--provider codex` the judge therefore also gets the top-level documents of
the states after N, as files under `later/` of its otherwise empty, read-only
directory. It searches them instead of receiving them whole, so the context of a
State 2 judge grows by what it reads, not by ~40k tokens of contracts and notes;
the reviews are unchanged. Their digests are kept in the round's `judge` as
`later_documents`; the state's closure still compares only States 0..N. A judge
that cannot read files (the Responses API) is not offered `answered_later`.

### What the judge receives

The judge decides a few repeated topics, each carrying the reviewers' verbatim
quotes. Until 2026-11-08 it was also given the whole round text — on
client-portal State 2 round-91 the same 148k-character layer prompt the
reviewers got, plus the whole 34k diff since closure: 223k characters for 16
topics. A judge that reads files (`--provider codex`) in States 0–5 now gets
the round text the way it gets the later states (owner decision 2026-11-08,
#147; `questions_workbench/judge_context.py`). Inline it receives only:

- the topics, with the reviewers' questions, points, quotes and witnesses;
- the units of State N the topics concern, each with its diff since closure
  when the round has `--since`; a topic naming no unit concerns every unit
  under review;
- the units, of State N or an earlier state, that hold a passage the reviews
  quote, and the earlier-state units whose definitions the topics or their
  units name (the identifier selection of the layer prompt, one step);
- the prior judgements and the transition block, as before.

The full texts of States 0..N are files under `states/` of its working
directory, beside `later/`, and for a reopened state the texts it was closed
with under `closed/`. The instruction tells it to search them before judging a
topic answered, answered later, quoted only from another state, or contradicted
by a passage the reviews did not quote. On round-91 the inline request falls
from 222,746 to 71,899 characters; what is left is mostly the topics
themselves (33k) and the four units they concern.

Nothing about the check changes: `judge.check` receives the full texts from the
round, not what the judge was shown, and finds every quote verbatim in them. A
quote the judge found by searching a file passes; a quote found nowhere still
blocks. The round keeps `searched_files` and `inline_characters` in its
`judge`. A judge that cannot read files, and the State 7 judge, whose text is
one module's prompt, still get the round text inline.

### The same question gets the same answer

A judge call is a sample: on Cabinet Kernel State 2, rounds 67 and 68 judged
about fifteen repeated topics on old, untouched passages `preexisting`, and
round 69, on texts that differed in three sentences, judged seven of the same
topics contradictions or gaps. With that many topics, two clear rounds in a row
are a matter of luck, and editing the texts does not change the odds.

Since 2026-11-08 a state closes by one round per change, so this luck no
longer decides a closure; a precedent still keeps the answer the same when a
later round, on a changed text, meets the same question about unchanged
passages. The judge is shown the verified non-blocking judgements of the
state's latest three judged rounds (newest first, one per topic) whose quoted passages are all
still found verbatim, and may follow one as `judged_before`, naming it. A
judgement whose passages changed is not offered: on Cabinet Kernel State 5
round 104 a precedent quoting notes reworded by the Stage 8.1 modality repair
was offered, followed, and then refused as blocking. The tool accepts that only when the named judgement
was offered and every passage it quoted is still found verbatim — in the texts,
or for `answered_later` in the later states' texts; a judgement that followed a
precedent passes the original kind and quotes on. A topic whose passages
changed is judged afresh, and a blocking judgement is never a precedent.

The judge is not trusted: a judgement whose evidence fails its check — a quote
not found character for character, a "later" state that is not later — blocks
like a gap. Closing what blocks is the work below; a non-blocking topic is
recorded in the round and, for `later_state`, must reach that state's texts as
a carried question.

### Every state closes unit by unit

A review of a whole state of rules finds about fifty topics a round: on
Cabinet Kernel State 2 (21 decisions), rounds 80–82 of 2026-10-06 each blocked
on two new topics, never repeated, half of them misreadings, each about a
decision nobody had changed. Two clear rounds in a row over all of it are luck,
and a one-line edit to one decision reopened all 21.

So a state closes in units: one per accepted decision (`## Accepted decision
Axx` to the next level-2 heading), one per other level-2 section and per
document preamble, and `context` — whether the earlier states' texts and this
state agree. A round asks only about the units that need a round: each point
names its unit, and a point about another unit is set aside (kept in the
review, not grouped). A topic keeps open only the units its points name; one
that names none keeps no unit open and closes as itself (`(no unit)` in
`status`): it is judged on the state's latest round, needs its own
disposition, and a contradiction among such topics blocks the state until a
round on a changed text no longer raises it; the next round supersedes it,
as a unit's next review supersedes that unit's topics (2026-11-09: on
client-portal State 1 such topics of round 49 had kept ten unchanged
decisions open with no round able to reach them). A unit is closed by its latest
round on its current text (below); the state is closed when every unit is.
Editing one section reopens that section; editing an earlier state reopens
`context`. Decided by the owner 2026-10-06 for State 2; one round per change
since 2026-11-08.

Until 2026-10-10 only State 2 was cut so; the other states closed as one text,
and any edit reopened all of it — Cabinet Kernel State 5 ran 107 rounds. Late
decisions therefore went around the rounds: decision 26 rewrote States 3–5,
nobody asked again, and the pipeline went on to assembly. Every state with a
round is now cut into units (owner, 2026-10-10), so a late edit costs a round
about what it changed, not a re-audit of the state.

**A closure kept before units is carried.** A state closed as one text before
this rule — its latest round closed it, or its two latest rounds were clear on
the same documents — counts as closed unit by unit on the text it closed on.
The round finds that text in the case's git history (the commit that kept the
closing round first), cuts it into units and treats each as closed on its
digest then; the first unit round records what it carried (`carried` in its
summary), so later calls need no search. After a late edit only the edited
units are open, and each is reviewed for its diff (below). A state that never
closed, or whose closed text git no longer holds, carries nothing: its first
two unit rounds review everything. A state already closing in units (State 2)
needs no carrying.

**A closed unit that names an edited decision is asked again.** When a
decision changed since its own closure, every closed unit whose text names it
(`A15`, as a word) comes back into the round. It is reviewed only for whether it
still agrees with that change: a rule there that the change contradicts, or
leaves without its exception. The round keeps them as `referenced_by_change`.
A clear review on the referencing unit's unchanged text keeps it closed.

On Registry the reversal of A15 rule 6 left A14 rule 5 contradicting it. A14 had
been closed since round 3. It came back into a round only because its rule 3
happened to be edited in the same change, and the contradiction was found one
round later.

A unit that was reviewed and then edited is reviewed for its edit, not again
whole: the round finds the text of its latest review in the case's git
history (one round per change: the base is that review, whether or not it
closed the unit), gives
the reviewers the diff, and asks only about the change and what it affects; a
point quoting an unchanged passage of that unit, more than three lines from the
change, is set aside. On 2026-10-07 a one-sentence edit reopened Cabinet Kernel
A18, and three reviewers given the whole decision raised new storage-hardening
topics every round — corrupt databases, hard links, link races — none about the
edit. A unit never reviewed, or whose reviewed text git no longer holds, is
reviewed whole (owner, 2026-10-08).

### State 7 is asked as the generator reads it

The notes are not read as one text by anyone who generates: the Factory cuts
one local specification per module and builds one prompt from it — the
module's imports, contracts, the contracts and constants it may use, its
models and its notes. The method was first measured that way: on Cabinet Flow
the generator was given its own module prompt and asked to list every guess it
would be forced to make, and named 86% of the decisions nobody had made
(Factory `docs/CABINET_FLOW_SPEC_AUDIT_20260927.md`,
`docs/cabinet_flow_pochemuchka_trial_20260927.json`, branch
`agent/cabinet-flow-runtime-run`, commit `9641888`).

So a State 7 round has one unit per **generated** module, and its text is the
prompt the Factory builds for it: the Factory's own normalizer and slicer, its
`generate_models_draft.py` for the runtime models module, then its
`generate_agent.build_prompt` with that models code
(`factory_slice_workbench.module_prompts`), exactly as a generation run builds
it. Until 2026-10-12 the review left the models code out and asked about
another text — enum values instead of member names, a port without its
operations — and every State 7 unit closed on that text reopened, for the
diff of its prompt, once the review asked about the production one.
A module the Factory emits without a model (`deterministic_emission_kind`:
`models`, the data provider, the declared backends, table repositories) is not
asked. Each review reads one module's prompt; its points are that module's;
topics are grouped and judged per module, on that prompt. An edit to a note,
an import, a contract or a model a module sees changes its prompt and reopens
exactly that module, reviewed for the diff of its prompt; the prompts a round
asked about are kept in its `prompts/` directory so the diff can be found.

The prompts are built from the case's assembled `global_spec.json`: a round
refuses when it does not hold the current design (run
`design_spec_projection.py --apply` and propagate the notes first), and when no
Factory is found (`SPEC_WORKBENCH_FACTORY_ROOT` or the sibling `code_factory`).
It never closes a state it could not ask. On 2026-10-10 Cabinet Kernel
decision 25 added a note allowing `surface` to import pydantic while its
IMPORTS list held none; the contradiction stood in that one prompt, and Route
B met it as `unknown_top_level_import`.

State 6 has no round of its own. Its exact contracts live in
`60_contracts.json` and the closures, not in `60_contracts.md`, and the
generator meets them only inside each module's prompt — signatures, models,
constants, imports — which is exactly what State 7 asks. A round over the
State 6 documents read prose about artifacts it could not see: Cabinet Kernel's
first one (2026-10-10) blocked on "exact contract artifacts" and "release
constant values" that stand in those JSON files, and descended into listen-
address grammar and manifest size limits. A contract defect that reaches the
generator stands in some module's prompt, and State 7 meets it there.

State 7 asks only for contradictions inside one module's prompt — a note that
allows or names what the IMPORTS, a contract, a model or a constant does not
hold, two notes deciding the same thing differently — each quoted on both
sides. Its first round on Cabinet Kernel (2026-10-10) asked for every guess:
519 repeated topics, 445 of them gaps such as the exact wording of an error
message, all blocking, because State 7 has no later state to defer to; the one
real contradiction (pydantic) was raised by one review of three and never
judged. Behaviour is closed by States 2–5 and checked by the semantic
witnesses; what only the prompt can show is that it contradicts itself. So
every State 7 topic is judged, even from one review (both quotes are checked
mechanically), only a `contradiction` blocks, and a gap the judge still names
is recorded; since 2026-11-08 it takes a disposition like any other gap
(below, "Closing a round").

Asking for contradictions alone missed what the notes leave to the generator
and the standard forbids: `expense_intake` of client-portal passed rounds
18–20, then Route B rejected its generated code. Since 2026-11-08 (#147,
comment 6724353913) the State 7 review also gets the SPEC_STANDARD sections
`state7_notes` lists and is asked for violations of their rules, each quoting
the rule and the passage; a verified one blocks like a contradiction ("The
rules of the state", above). Gaps the standard does not speak to are still not
asked.

### Closed on the current texts, before anything after State 5

A round no one runs closes nothing, and until 2026-10-10 nothing asked for
one: the sequencer went to assembly and admission said READY_TO_EXPORT while
`status --state 3` said the texts had changed. Now, past State 5,
`authoring.py next` first checks every state whose phase it has passed and that
declares a `question_scope` and has a document; the earliest one not closed on
its current texts becomes the step, blocked, with its open units and the `ask`
command — with `--since` the ref it last closed at, when it did. Stage 9
admission checks the same as `FA019`. A case with no round for a state is
blocked too ("no question round yet"): that is the rule, not a migration gap. A state whose units only wait for
dispositions gets the `dispose` command instead of `ask`: its text did not
change, so no round is asked.

State 7 is asked on prompts built from `global_spec.json`, so before its round
`authoring.py next` names what brings that file up to the design:
`design_spec_projection.py --apply`, then `design_notes.py --propagate
--base-ref last-sync`. `authoring.py local <project> advance` does both, and
with `--rounds` asks the round; dispositions and fixes stay the author's.

### Where a quoted earlier passage came from

Every passage of an earlier state that a judgement quotes is kept in the round
with the commit and the date that introduced it (`provenance`, by `git log
-S`). This covers its quotes, its witness's basis and its contradiction bases.
A passage outside git, or too short to look up, is kept without a commit.

A history can decide what the texts cannot. On Registry the State 0 row
"erasing an erased customer returns it unchanged" was written on 2026-10-26.
R0-35, which introduced revisions, came a day later. The two promises never
met, so the State 2 question of a resubmitted erasure was the owner's to
answer (`experiments/registry-state2-authoring/`).

When a quoted passage is older than the promise that narrows it, ask the owner.
Do not choose for them.

## The rules of the state: its SPEC_STANDARD sections

Owner decision 2026-11-08 (#147, comment 6724353913). Every phase of
`authoring_sequence.json` lists in `docs` the SPEC_STANDARD sections it is
written by (path, section, why): `state7_notes` §2 notes, §15.3.1, §7 imports
and §15.9; `state1_models` §5; `state2_rules_decisions` §15.3.1;
`state3_module_responsibilities` §7; `state5_public_module_operations` §7 and
§8. They reached the author, never the reviewer: the round's instruction never
named the standard, and a reviewer asked "what contradicts what" reads a note
against the prompt alone.

So every round of a state whose phase lists sections gives its reviewers those
sections verbatim, cut by the extractor `spec_standard` uses
(`notes_authoring.standard.section`: by number or heading, with subsections),
and asks, beside the state's own `question_scope`, for every passage of the
text under review (State 7: the module's Factory prompt) that breaks one of
their rules. Such a point quotes both sides verbatim: the rule from the
standard, the passage from the text. The judge gets the same sections and
judges it a `standard_violation`; `judge.check` finds the passage in the texts
and the rule in the sections given, as it finds a contradiction's two quotes.
No list of our own is added: the rule is the standard's, or there is no topic.

A verified violation blocks like a contradiction, in every state and without
a witness — the rule is the standard's, not an outcome the texts allow. It
takes no disposition, `accepted` included, and closes when the text changes and
the one round on that change no longer raises it. One whose quotes fail is not
downgraded either.

In State 7 only the module's notes are design text. The prompt also carries
the Factory's own text — imports, contracts and model surfaces it cuts from the
specification, the static gate contract and the closing generation
instructions, the same for every module — which no author of the case changes
and the rules of a note do not reach. The reviewer is told so, and the judge
gets the module's notes listed apart (the specification's notes the prompt
carries, `prompts.notes_in_prompt`). `judge.check` holds it mechanically: a
verified violation whose passage is not found in those notes is kept as
`generator_text` (`claimed_kind: standard_violation`, `outside_notes`) — not
blocking, asking for no disposition. A contradiction between a note and that
text still blocks: the note is what can change. Why: client-portal State 7
round 23 held `financial_policy` on three §2 "violations" (T1–T3) of the
Factory's `model_copy` instruction (code-factory#200) — no prefix, no
modality, a method call — while the module's six notes were unchanged.

A verdict says which rules it was checked under. Every round keeps
`judge_rules`: the version of `judge.check` (`judge.RULES_VERSION`, raised with
every change of the check that can change a kept verdict; 2 since #175) and
the digest of the standard sections a violation's rule was looked up in. A
unit's verdicts were revisited only when its text changed, so a change of the
rules reached no unit whose text stayed: `financial_policy`'s round 23 T1–T3
kept blocking after #175 because its prompt never changed. `status` now names
the State 7 modules held open, on the text they were reviewed on, by verdicts
kept under other judge rules (`needs_rejudge`), and

    python tools/design_questions.py rejudge examples/<case> --state 7 --unit <module>

checks them again: it takes the judge's answer the module's latest round kept
(`judge.modules.<module>.raw`), applies the current `judge.check` to it on the
module's current prompt — the very text the round judged, by its digest — with
the current sections and the module's notes, and keeps the result as a new
round that asked no model (`rejudge: {of, unit, judge_rules}`, provider
`rejudge: …`, scope the one module). Each topic keeps the verdict it replaces
(`rejudged`); the earlier round stays as it was written, and its dispositions
of those topics are carried into the new round (`rejudged_from`; `carried`
lists them once). It refuses a changed prompt or changed evidence (ask a
round), a round asked `--since`, a round already checked under the current
rules, and the document states, whose verdicts also rest on other states'
texts as they were at the round. A re-judgement is no round of the layer: the
topics that name no unit, the precedents and the hypotheses are read from the
rounds that asked reviewers.

Each phase gets only the sections it lists, never the whole
standard: State 7 about 20 000 characters (§2 8 232, §15.3.1 3 168, §7 6 557,
§15.9 1 974) on top of a module prompt of 8 000–40 000; State 1 6 611; State 2
3 168; State 3 6 557; State 5 8 446; States 0 and 4 list none and are asked as
before.

Why. client-portal `expense_intake` passed State 7 rounds 18–20 on
contradictions alone (7ef7b262, below), then Route B stopped it at
`model_constructor_unknown_field`: the generator built
`Expense(currency=…, document_reference=…)` and
`ExpenseIntake(intake_fingerprint=…)` from a `[FIELD_ASSIGNMENT]` note that
says only "assign to each record exactly the fields that record's model
declares". A structure left to prose contradicts nothing.

What the sections find is the standard's, no more. The first probe of
`expense_intake` with them (2026-11-08) raised 14 verified §2 violations — the
dotted navigation and method calls the notes write (`tx.expenses()`,
`intake.project_id`), the inline allow-list "supported OCR contract versions
[1]", a note class chosen by topic — and not the field defect: no section of
SPEC_STANDARD requires a note to give the source of every field of a record it
builds, or forbids naming a field the model does not declare. Only the
deterministic backends have such a rule (§6.1 `projections` cover the return
model's fields exactly; §6.2 the aggregate's fields are covered by root and
relations). Until the standard states one for notes, a round does not ask it.

Since §6.13 (`record_construction_backend/v1`) the field defect has a home that
is not prose: a case that declares a builder writes each field's source in
`70_record_construction_closure.json`, and the State 6 gate
(`tools/design_record_construction.py`, RC001–RC015) refuses an unknown or
unsourced field before any round. A note then names the builder, not the
fields, so a round still has nothing to ask about them.

### What the reviews read is kept, and measured

A Codex review reports no usage, so until 2026-11-13 a document round kept
nothing of what its reviews were given: the judge's `inline_characters` were
on record, the reviews' were not. Every round of States 0–5 now keeps
`reviews_read` in its summary (`layer_prompt.record`): the size of the
instruction and of the text, the units under review and their neighbours,
every earlier passage received with its size and its `depth` — 0 when a unit
under review names it or it names what the unit defines, n when the closure
reached it in n steps — and, when the earlier texts were read whole, why.

Measured on the kept rounds of client-portal and registry (57 rounds of States
3–5 under the single-round rule, texts rebuilt as each round read them): the
closure is most of what a review of States 3–5 reads — a median of 170–204k
characters, of which 47–92k are direct links — while of 258 verified topics
225 stand on the state's own text or a direct link, 13 on a passage one
closure step away (8 of them blocking), none on a passage further away, and
20 on a passage the selection never gave: a section no identifier names
("Facts several modules touch, and their one owner", "Actors and trust
boundaries", a document's preamble), found by the judge in its files. A verdict
shows what the judge quoted, not what a review had to read to see the
question, so this decides nothing by itself.

`ask --probe <dir> --state <0..5> [--unit <u>] [--reading selection|route]`
measures it: a round over the named units (default: all; never `context`),
each whole on its current text, kept outside the case, with no precedent, no
earlier hypothesis and the input size of every request. `--reading route`
gives the reviews what the judge has (`layer_prompt.render_route`): inline the
units under review and their direct links, the earlier states whole as files
to search, and an index of every earlier passage not inline — what it defines
and which given passage names it. Nothing is cut and nothing falls back to the
whole texts. Two probes of the same units, one of each reading, compare what
the two find; a round of a case reads the selection until the owner decides
otherwise.

To measure a change of the round's own instruction on a case whose units are
closed, `ask --probe <dir> [--module <m>]` asks State 7 over every generated
module (or the named ones) on its current prompt, offers no precedent, logs the
input size of every request, and keeps the round in `<dir>`, outside the case:
it records no round, closure or disposition.

## Closing a round: contradictions and dispositions

Owner decision 2026-11-08 (#147, comment 6721261089). Every step of the
method had moved the same work — getting certainty in advance — one layer up,
and two LLM reviews agreeing twice is statistics, not proof: client-portal
State 2 needed rounds 79–95, rounds 82–90 ping-ponged on A28 and A32 over how
a check should work, and States 0–7 "closed" by rounds still met 270 findings
at assembly. Each layer now does its share and hands the rest on explicitly.

- **A contradiction blocks**, as before: two passages, both quoted verbatim
  and checked mechanically, blocking wherever its passages are. So does a
  verified `standard_violation` (above). It takes no
  disposition. It closes when the text changes and the one round on that
  change no longer raises it — on every unit it names: a unit whose own text
  did not change closes once one of the contradiction's quotes no longer
  stands in the texts and a round of the state followed (registry State 4,
  2026-11-16: round 43 named one contradiction on four units, its passages
  stood in two). A contradiction whose quotes failed is not
  downgraded: it blocks too, and may be asked again on the same text.
- **Every other judged topic** — a consequential gap (quoted, deferred or
  recorded at State 7), a hypothesis, a judgement whose evidence failed — gets
  one author disposition, recorded beside the round in `dispositions.json` by
  `design_questions.py dispose`, with no further round required:
  - `fixed` with `--fixed <commit>`: a commit of the case's history, after the
    round, that changes the case. A unit whose text changed is reviewed by one
    round on that change (its diff); that round's own topics get dispositions
    in turn. A fix is not re-asked otherwise: the next layer reads it as its
    input, and assembly and generation check it.
  - `carried` with `--carried <layer> --what <text>`: the receiving layer from
    a closed set — a later state (by number, up to 8, assembly), `generation`
    (where the microscope shows the choice of principle), `factory_checks`,
    or `deploy` — and what it must decide there. A topic carried to a state
    reaches that state's round as an obligation it received (its transition,
    `status` `carried_in`, `authoring next` `carried_dispositions`);
    `design_questions.py carried` lists them all.
  - `accepted` with `--accepted <reason>`: the author's reason.
- **Judged kinds that already did not block need nothing**: `answered`,
  `answered_later`, `judged_before`, `later_state`, `indifferent`,
  `preexisting`. A topic raised again on unchanged text and judged
  `judged_before` stays non-blocking as before.
- **One round per change.** "Two clear rounds on the same text" is removed:
  that rule is what made ping-pong. A round on unchanged text is not asked
  (`ask` refuses and says which units wait for dispositions or for a fix), so
  a session's stop on rounds that ping-pong over the same topic is moot.

A disposition may name one unit (`--unit`) or none, when it covers every unit
the topic concerns. `fixed` and `accepted` close the topic; `carried` closes it
here and opens it where it was carried.

### Instructions at the point of disposition

`ask`, `rejudge` and `status` return `author_guidance` when topics still need a
disposition or a blocking contradiction/standard violation needs repair. The
same instructions reach a new session through `authoring next` for a phase
with question rounds, in JSON and in human-readable output. A refused repeat
round on unchanged text also includes them.

Before editing, identify the owning state from the phase purpose,
`question_scope` and layer obligations, then choose among the existing
dispositions. A `fixed` must not import later-layer choices just to remove a
question. In a `carried` topic, `--what` preserves the choice, options,
consequences and guarantee every option must keep, not only its title. If the
guarantee itself belongs here and is undecided, decide it here first. An
`accepted` reason explains permitted freedom; an absent requirement quote does
not settle a missing product choice for the owner.

These are author instructions, not a semantic validator of a fix.
Contradictions and `standard_violation` still take no disposition, and
deterministic transition findings still require their own checks to close.

### Decision owner before consequence (States 2 and 5)

These phases declare `gap_needs_requirement` in `authoring_sequence.json`.
Their reviewers still notice where the generator must choose, but distinguish
the current stage's missing decision from a later layer's choice. The latter
is reported with its owner, options, consequences and any already accepted
requirement every implementation must preserve; it does not demand the
implementation here. Words such as "order", "lock" or a technical name do
not determine ownership. Refusal or authorization precedence may express a
required guarantee of State 2. State 5 judges obligations between modules;
exact contract forms and hidden procedures are left to later layers.

The judge first identifies the owner, then asks whether the outcomes must be
distinguished. A current-stage `consequential_gap` needs a verbatim
`requirement` and a `divergence` explaining which outcome violates it. An
observer alone is insufficient. A gap without that requirement stays an
unresolved `hypothesis` requiring an author disposition; it is neither proof
of freedom nor automatically deferred to State 6/7. An absent product choice
is a hypothesis with `owner_question`, options and consequences for the
owner, shown in round and status output. An `indifferent` verdict that itself
names an owner question is also kept unresolved. The instructions require
incompatible obligations for a contradiction: different detail alone does
not establish one. Whether obligations actually conflict remains a semantic
judgement; checking quotes does not prove it.

`later_state` may name a later state through 8, `generation`, `factory_checks`
or `deploy`. Under this policy it needs a disposition so the choice is handed
on rather than silently dropped. A `carried` disposition automatically
preserves a verified judge requirement in `keeps`, with its options and
consequences. The author may add repeatable `--keeps` clauses from accepted
text, including on older rounds. Every clause is checked verbatim (code marks
and whitespace aside); the receiving round reads it with `--what`. It does
not prove that the quotation is relevant or the proposed option safe.

The policy is recorded as `judge_rules.decision_boundary`. Old observer-only
verdicts are not offered as precedents under it; earlier closed units are not
automatically reopened. A followed guarantee-bearing precedent preserves
its guarantee and disposition obligation. State 7 retains its existing
mechanical rules.

Scripted tests verify routing, quote checks and preservation, not the semantic
quality of a model. Before promoting the changed judge, compare old and new
probes at fixed tool and case revisions, separately for State 2 and State 5.
Read every softened verdict for missed required results, missing product
decisions and real incompatibilities; include known contradictions and
standard violations. Do not infer fewer future rounds from a replay.

## Closing a question

Ask first who uses what the question is about.

1. **Nobody uses it** — remove the obligation, the fact or the model. Refining
   what nobody reads grows the design; this is where a kernel turns into a broker.
2. **The texts already answer it** — write the answer where the reader of that
   state will find it: a pointer that stays in another document is not an answer.
3. **Nothing answers it** — add it as data or as a decision of the owning state,
   or, when it is a product choice, bring it to the owner with the options the
   review listed and a recommendation. Record the owner's answer as the owner's;
   a recommendation the owner has not confirmed is not a decision.

## When a state is closed

- **Stop rule.** A question belongs to a state only as its `question_scope`
  says. A question of a later state is recorded in the texts as carried to that
  state and is closed there; without this rule reviews descend forever into
  orders, encodings and formats.
- **Closure.** Every unit's latest round on its current text (`status`
  compares digests) raised no open contradiction against it, and every other
  judged topic of that round that concerns it has a disposition. A topic
  raised by one review without a witness is not judged and asks nothing. A
  unit closed by two clear rounds before 2026-11-08 stays closed; the new rule
  never reopens it. Rounds kept before the judge existed keep their rule:
  closed when no topic was raised by two reviews.
- **Reopened state.** When a closed state is edited, re-close it with
  `ask --since <git-ref where it was closed>`: the judge sees the change and
  sets aside, as `preexisting`, topics about passages the change did not touch.
  A reopened state is checked for what the change did, not audited again from
  scratch.
- **A recurring kind of question asks for a convention.** When topics of one
  kind keep coming (which failure is named first, which bytes are counted),
  write one convention that answers the whole kind, not one fix per place;
  Cabinet Kernel States 3 and 5 converged only after that.
- **Recurrence is the test of a closure.** A question closed by the owner must
  not come back in the next round; when it does, the closure did not reach the
  text.

## The shadow of a State 1 round

On PresuPro State 1 went through five rounds, and the later ones were held mostly
by questions of other states. A separate filter and a judge asked first whose
question a topic is are tried beside the round before anything is replaced:

```bash
python tools/design_questions.py shadow examples/<case>            # the latest State 1 round
```

It asks Haiku for the owner of each question and Sonnet for the verdicts, through
`claude -p` under the operator's Claude login (never a metered API key), and keeps
`shadow-<n>.json` beside the round. `would` says what each topic would ask: an
owner's decision or a contradiction would hold the state; what the author can
answer from accepted decisions would be a list of repairs. The file has no effect:
the round, its dispositions and the closure stay as they are, and the author
answers the round, not the shadow.

An answer the tool cannot read is asked again, three times in all. When none is
usable nothing is written into the case; the error shows how each answer began and
names a file in the system's temporary directory that holds them whole.

## Cost

A round is a few tens of thousands of tokens — far less than one generation run
of a module set. Rounds repeat until closed; on Cabinet Kernel State 1 the points
per review fell from 15 to 3–5 once the stop rule applied, and the tenth round
repeated nothing.

### Reading a State 7 probe before editing

`ask --probe` reviews the generator prompt without prior judgements. Its count
of blocking findings describes the experiment. Use the ordinary State 7
`status` for the case's closure. Review an existing probe without a model call:

```bash
python tools/design_questions.py probe-evidence "$CASE" "$PROBE_DIR" operations
```

The report names the exact saved prompt, the probe topics for this module,
and the module's recorded verified `answered` judgements with their reasons
and quotes. It checks the prompt digest and whether the old quoted evidence
is still present. The author checks whether a previous answer addresses this
particular finding. When a cited rule lives in another module or design
document, inspect what the consumer actually receives before changing the
specification. A design decision can already be settled while the consumer
still lacks the contract detail it needs. The report changes no dispositions.
