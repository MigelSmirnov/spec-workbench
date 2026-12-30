# Research before a question round

A question round ([QUESTIONS.md](QUESTIONS.md)) finds what a written text leaves
open. It reads the documents of the states and nothing else. So it cannot tell a
statement the owner decided from one the author made up, and it finds a decision
the owner never made only after the text exists, one topic at a time. On
PresuPro State 1 went through five rounds this way: each repair of a topic
stated something new, and the next round asked about it.

The research is the step before the round. It reads the state against two
things the round does not have:

- the **decision map** ([decision_map.json](decision_map.json)): what States 0,
  1 and 2 must answer and what they must leave to a later state. Every item
  names the document it restates. A boundary case says who owns a passage two
  states could claim; where none does, the later state owns it (`tie_rule`).
  Both may rest on an owner decision, named in `source`;
- the **sources of the case**: the documents that hold the owner's decisions,
  declared by the case with their authority.

## What a case declares

`research_sources.json` beside the state documents:

```json
{
  "schema_version": "spec_workbench_research_sources.v1",
  "owner_language": "Russian",
  "sources": [
    {"path": "sources/owner_rules.md", "authority": "owner"},
    {"path": "../../experiments/<case>/PRODUCT_BRIEF.md", "authority": "marked", "mark": "Решение",
     "note": "A paragraph marked «Решение» binds; «Предложение» and «Вопрос» do not."},
    {"path": "sources/gdpr_matrix.md", "authority": "requirements", "answered_in": "Где"},
    {"path": "../../experiments/<case>/RULE_SOURCES.md", "authority": "reference"}
  ]
}
```

| Authority | Meaning |
|---|---|
| `owner` | A decision of the owner; everything it states binds. |
| `delegated` | A decision the orchestrator took because the owner delegated it. It binds until the owner decides otherwise, and only the part that belongs to States 0-2 is written in. Never declare such a decision `owner`. |
| `marked` | Binds only where its `note` says so. The note is required; `mark` is the bold word that opens a decision, or several with commas. A bold word that opens passages and is neither a mark nor in the note stops the chain. |
| `requirements` | A list of what is asked of the product: a law, a standard, a draft. Each item needs an answer and binds only through it. `answered_in` names the column in which the table itself says which decision answers. |
| `reference` | Never binds: background the decisions may rest on. |

A path is relative to the case and stays inside the repository. The behaviour of
an existing implementation is never a source: code is a probe, not a norm
([LEGACY_MIGRATION_EVIDENCE.md](LEGACY_MIGRATION_EVIDENCE.md)).

Every file kept in the case's `sources/` is declared, `reference` if it binds
nothing. A case the owner gave nothing says so: `"sources": [], "none": "<why>"`.
It owes no research. An assembled case (`global_spec.json`) owes no declaration
until its next change begins a ledger.

## What became of each decision

A brief belongs to the case, not to one state: States 0, 1 and 2 each answer
their part of it, and the tests show it. On PresuPro the owner's brief held most
decisions, and the author used it when reminded.

`tools/source_ledger.py` reads the items of the declared sources and the
numbered decisions of State 0, and says which have no place. `next` hands them
to the author of a state before it is written (`owner_sources`), the State 2
ticket carries their text (`owner_decisions_due`), and the step `settle_sources`
stops the chain before the research while one is open.

| Fate | Meaning |
|---|---|
| `recorded` | It stands in the named decisions, rules or models; `--test` names what shows it. |
| `later` | State 1 or 2 answers it, and is handed it. |
| `replaced` | A later decision stands instead. |
| `deferred` | A named release takes it, by a named decision. `begin --release` opens all that waited for it. |
| `outside` | Not this product's; the reason says who keeps it. |
| `question` | The owner is asked. State 2 does not close on it. |

A decision the texts cite is not yet carried: of the omissions the researches of
PresuPro found in decisions with an id, all 18 were in decisions the texts named.
So `sources.check` asks a model about each decision of a source, statement by
statement, with the texts of the states: it is said here (with the passage), it is
missing, the texts say otherwise, it is a later state's, it decides nothing. The
tool looks up every quotation and names a sentence nobody judged. What is missing
stops the state; what is a later state's is handed to that state. An answer stays
good while its passages stand, so an edit asks again only about what it touched.
The check costs a model call for each unknown decision: like a research it runs
when the author says so (`advance --rounds`), with the owner's agreement. Its
answers are kept in `source_checks.json`. An entry of the author speaks before it. An entry goes stale with the
text of its item. An item is asked of the last state written, so a decision the
owner takes at State 2 reopens no State 0.

The check is a model's reading: near the border of two states it calls the same
kind of fact missing in one decision and a later state's in another. Either way
the fact is asked again. The numbered decisions of State 0 are not checked by a
model: a later state that names one is taken at its word. Write an entry for what
is deferred. `source_ledger.py tests` lists the items that became
rules with the tests that show them: the input of the tests' own work.

## A decision taken under delegation

The owner may tell the orchestrator to decide and not wait. Each such decision gets an id in a source with the
authority `delegated`. Before it is written in, `source_ledger.py place` asks a model once which of its statements
are promises States 0-2 must keep and which say how a promise is kept, and so belong to a later state. Until every
statement has a place the chain stops with `SOURCE-UNPLACED`.

- The worker is given the promises and not the rest, and the check looks only for the promises.
- The rest is carried to its state (`carried_dispositions`, `design_questions.py carried`) with the promise that
  bounds it. Read it: a promise sent away by mistake is repaired by writing it as a sentence of its own.
- `decision_places.json` keeps the answers; commit it with the case. A decision whose text changed is placed again.
- When the owner decides otherwise, write the owner's decision in an `owner` source and mark the old one
  `replaced`.

Why: on PresuPro (2026-12-30) such decisions were declared `owner`, so every sentence had to be written into
State 2. Five answers about a restore took the decision about it from 765 words to 3446, and of the nine
contradictions of rounds 6 to 10 each rested on a sentence written that night. Asked twice, the model sent to
States 4 and 5 what is recorded for each document a reconciliation finds, and kept the promises both times.

## What the research reports

`python tools/design_research.py run examples/<case> --state N` asks a model
once and writes `research/state<N>/research-NN.json` and `.md`. It changes no
document of a state and closes nothing.

| Class | Meaning | What the author does |
|---|---|---|
| `invented` | The text states a fact, status, actor or meaning no binding source decides. | Delete it, or ask the owner. |
| `contradicts` | The text disagrees with a binding source. | Repair the text. |
| `later_state` | The sentence is a later state's to decide. | Move it there; do not answer it here. |
| `missing` | A binding source decides something the state must carry and does not. | Write it in. |

It also lists the **questions for the owner**: in the owner's language, each on
one situation of the owner's work, with two or three answers and what the owner
will see for each. The owner's answers are recorded in a source of the case
before the text is changed.

Every quotation is looked up in the texts the model was given. One that is not
there verbatim is kept and marked `verified: false`: read it as a guess.

## Where it stands in the sequence

`authoring.py local <case> next` names `research.run` for the earliest reached
state that declares sources and was never researched, before the round of that
state. `advance --rounds` runs it, at most once for a state, when the graph of
the state (`state0`, `state1`, `state2`, see
[KERNEL_SHADOW_WORKBENCH.md](../../tools/KERNEL_SHADOW_WORKBENCH.md)) names the
same action. It asks a model, so like a round it is run only when the author
says so.

The research is owed once. A text or a source that changed since is reported by
`status` (`text_changed`, `sources_changed`) and owes nothing: a second research
is the author's choice.

## What it is not

- Not a gate of the state: `status` says whether a declared research was run,
  not whether its findings were answered.
- Not a round: it judges no contradiction and takes no disposition.
- Not a source of decisions: a finding is a model's reading. The owner decides,
  and the author verifies a quotation before repairing by it.

## Decision authority inside research.run

The model proposes candidates. The tool splits them into agent_work and
owner_questions in the existing JSON and Markdown report. Read both before
the question round. Keep working on independent topics.

- L1 design covers internal engineering, including numbering and matching rows.
- L2 propose_and_notify covers reversible internal defaults. Explain the impact.
- research means check a primary source and record the evidence before proposing a rule.
- L3 asks for business practice. L4 requires explicit approval before a consequential
  action. Neither a recommendation nor silence grants permission.

Check the model's classification. A linked unverified quotation needs verification,
a removable claim needs review for deletion, and later choices wait. A map gap
may lack a finding. For owner questions give the reason only the owner can settle
it, a recommendation and the consequences of each option. Reuse earlier decisions
unless new evidence changes them. This step neither executes tasks nor changes
the separate question round. Older reports remain readable.
