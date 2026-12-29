"""What became of every decision and requirement the owner gave (tools/source_ledger.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import authoring_advance
import design_authoring_next as sequencer
import source_check
import source_ledger as ledger
import state2_delegation
from kernel_workbench import graphs
from research_workbench import service as research

OWNER = "# Decisions\n\n### OR-01 — A tool is lent for a week\n\nSeven days.\n\n### OR-02 — No fines\n\nNever.\n"
BRIEF = """# Brief

A paragraph marked **Решение** binds.

## Loans
**Решение владельца.** A loan has:
- a borrower;

- a day.

**Вопрос.** Who counts?

**Инвариант INV-1.** One loan.

**Инвариант INV-2.** One day.
**Решение. Late return.** It is shown.
"""
MATRIX = """# Matrix

| # | Need | Where | Status |
|---|---|---|---|
| P1 | erase a borrower | A1 | ok |
| PP-R02 | tell a borrower | | see R0-1 |

| Rows | Note |
|---|---|
| P1 | compared with A1 |
"""
FRAME = "# State 0 — Loans\n\n### R0-1 — Tools are lent\n\nYes.\n"
MODELS = "# State 1 — Models\n\n## Model M01 — Loan\n\nFrom R0-1; lent for a week (OR-01).\n"
RULES = "# State 2 — Rules\n\n## Accepted decision A1 — Return\n\n### Required tests\n\n1. A late return is shown.\n- INV-01: one loan.\n"


def _case(tmp_path: Path, sources: dict[str, tuple[str, dict]], **texts: str) -> Path:
    case = tmp_path / "case"
    (case / "sources").mkdir(parents=True)
    for name, text in texts.items():
        (case / f"{name}.md").write_text(text, encoding="utf-8")
    for name, (text, _) in sources.items():
        (case / "sources" / name).write_text(text, encoding="utf-8")
    _declare(case, [{"path": f"sources/{name}", "note": "n", **entry} for name, (_, entry) in sources.items()])
    return case


def _declare(case: Path, sources: list[dict], **more: str) -> None:
    (case / research.SOURCES_FILE).write_text(json.dumps(
        {"schema_version": research.SOURCES_SCHEMA, "sources": sources, **more}), encoding="utf-8")


def _due(case: Path, state: int) -> list[str]:
    report = ledger.status(case, state)
    return [item.get("key") or item["code"] for item in report["findings"]] or \
        [f"unchecked {report['summary'].get('unchecked')}"] * (not report["ready"])


class Model:
    """Answers with the rows of the first decision whose words are in the question."""
    name = "fake"

    def __init__(self, **answers: list) -> None:
        self.answers, self.asked = answers, []

    def complete(self, instruction: str, text: str) -> tuple[str, dict]:
        decision = text.split("=== THE DECISION")[1]
        key = next(key for key in self.answers if key.replace("_", "-") in decision)
        self.asked.append(key)
        return json.dumps({"statements": [dict(zip(("statement", "verdict", "quote", "state"), row))
                                          for row in self.answers[key]]}), {}


WEEK = [("A tool is lent for a week", "carried", "lent for a week"), ("Seven days.", "background")]
FINES = [("No fines", "absent"), ("Never.", "background")]


OWNED = {"owner.md": (OWNER, {"authority": "owner"})}


def test_a_case_says_what_its_sources_are_or_that_it_has_none(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME)
    (case / "sources" / "gdpr.md").write_text("Needs.\n")
    assert _due(case, 0) == ["SOURCE-UNDECLARED"]
    assert "sources/gdpr.md" in ledger.status(case, 0)["findings"][0]["message"]
    (case / research.SOURCES_FILE).unlink()
    assert _due(case, 0) == ["SOURCE-UNDECLARED"]
    (case / "sources" / "gdpr.md").unlink()
    (case / "sources" / "owner.md").unlink()
    _declare(case, [])
    assert _due(case, 0) == ["SOURCE-INVALID"]
    _declare(case, [], none="the owner speaks in the frame")
    assert ledger.status(case, 0)["ready"] and not research.status(case, 0)["declared"]


@pytest.mark.parametrize("entry", ({"authority": "requirements"}, {"authority": "owner"}, {"authority": "marked"},
                                   {"authority": "marked", "mark": "Decision"}))
def test_a_source_nothing_is_read_from_is_said_not_passed(tmp_path: Path, entry: dict) -> None:
    case = _case(tmp_path, {"prose.md": ("# Needs\n\nThe service must erase.\n", entry)}, frame=FRAME)
    assert _due(case, 0) == ["SOURCE-UNDECLARED"]


def test_every_marked_passage_of_a_brief_is_an_item_with_all_its_text(tmp_path: Path) -> None:
    case = _case(tmp_path, {"brief.md": (BRIEF, {"authority": "marked", "mark": "Решение"})}, frame=FRAME)
    assert "Инвариант" in ledger.status(case, 0)["findings"][0]["message"]
    said = {"path": "sources/brief.md", "authority": "marked", "note": "n"}
    _declare(case, [{**said, "mark": "Решение, Инвариант"}])
    assert len([item for item in ledger.items(case) if item["authority"] == "marked"]) == 4
    _declare(case, [{**said, "mark": "Решение", "note": "an «Инвариант» does not bind"}])
    assert _due(case, 0) == ["unchecked 2"]
    found = [item for item in ledger.items(case) if item["authority"] == "marked"]
    assert [item["title"][:18] for item in found] == ["Решение владельца.", "Решение. Late retu"]
    assert "a day" in found[0]["text"] and "Who counts" not in found[0]["text"]


def test_a_requirement_is_cited_only_in_the_column_that_says_so(tmp_path: Path) -> None:
    source = {"matrix.md": (MATRIX, {"authority": "requirements", "answered_in": "Where"})}
    case = _case(tmp_path, source, frame=FRAME, models=MODELS, rules=RULES)
    cited = lambda: [row["key"] for row in ledger.fates(case) if row["cited"] and row["authority"] == "requirements"]
    assert cited() == ["matrix:P1"] and [item["key"] for item in ledger.owed(case, 2)] == ["matrix:PP-R02"]
    _declare(case, [{"path": "sources/matrix.md", "authority": "requirements"}])
    assert not cited()


def test_the_last_state_written_answers(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME)
    assert _due(case, 0) == ["unchecked 2"]  # the frame's own R0-1 waits for States 1-2
    ledger.settle(case, "owner:OR-01", {"fate": "later", "state": 1})
    ledger.settle(case, "owner:OR-02", {"fate": "later", "state": 2})
    assert not _due(case, 0) and [item["key"] for item in ledger.owed(case, 1)] == ["owner:OR-01"]
    assert "Seven days." in ledger.owed(case, 1)[0]["text"]
    (case / "models.md").write_text(MODELS)
    (case / "rules.md").write_text(RULES)
    assert not _due(case, 0) and not _due(case, 1)
    assert _due(case, 2) == ["unchecked 2"]
    ledger.settle(case, "owner:OR-01", {"fate": "recorded", "at": ["M01"]})
    ledger.settle(case, "owner:OR-02", {"fate": "recorded", "at": ["A1"], "tests": ["A1 test 1", "A1 INV-01"]})
    assert ledger.status(case, 2)["ready"]
    assert ledger.to_show(case) == [{"key": "owner:OR-02", "title": "No fines", "decisions": ["A1"],
                                     "tests": ["A1 test 1", "A1 INV-01"]}]


@pytest.mark.parametrize("entry, why", [
    ({"fate": "recorded"}, "--at"), ({"fate": "recorded", "at": ["A9"]}, "A9"),
    ({"fate": "recorded", "at": ["A1"], "tests": ["A1 test 7"]}, "A1 test 7"), ({"fate": "later"}, "--state"),
    ({"fate": "deferred", "at": ["R0-1"]}, "--release"), ({"fate": "outside"}, "--reason"),
    ({"fate": "question"}, "--reason"), ({"fate": "forgotten"}, "a fate is"),
])
def test_a_fate_rests_on_something_that_exists(tmp_path: Path, entry: dict, why: str) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS, rules=RULES)
    with pytest.raises(ledger.LedgerError, match=why):
        ledger.settle(case, "owner:OR-02", entry)
    assert not (case / ledger.FILE).exists()


def test_a_changed_decision_a_begun_release_and_an_unanswered_question_are_open(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS, rules=RULES)
    ledger.settle(case, "owner:OR-01", {"fate": "recorded", "at": ["M01"]})
    ledger.settle(case, "owner:OR-02", {"fate": "deferred", "release": "second", "at": ["R0-1"]})
    assert ledger.status(case, 2)["ready"]
    assert ledger.main(["begin", str(case), "--release", "second"]) == 0
    assert _due(case, 2) == ["unchecked 1"]
    with pytest.raises(ledger.LedgerError, match="wait for itself"):
        ledger.settle(case, "owner:OR-02", {"fate": "deferred", "release": "second", "at": ["R0-1"]})
    ledger.settle(case, "owner:OR-02", {"fate": "question", "reason": "never at all?"})
    assert _due(case, 2) == ["owner:OR-02"]
    ledger.settle(case, "owner:OR-02", {"fate": "outside", "reason": "the shop keeps it"})
    assert ledger.status(case, 2)["ready"]
    path = case / "sources" / "owner.md"
    path.write_text(path.read_text().replace("Never.", "Never,\nunless lost."))
    assert _due(case, 2) == ["unchecked 1"]


def test_an_assembled_case_owes_nothing_until_a_change_begins_its_ledger(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS, rules=RULES)
    (case / "global_spec.json").write_text("{}")
    assert ledger.status(case, 2)["ready"] and not ledger.owed(case, 2)
    ledger.main(["begin", str(case), "--release", "second"])
    assert _due(case, 2) == ["unchecked 2"]


def test_the_chain_the_graph_and_the_author_are_told(tmp_path: Path) -> None:
    case, sequence = _case(tmp_path, OWNED, frame=FRAME, models=MODELS), sequencer.load_sequence()
    folder = case / "research" / "state0"
    folder.mkdir(parents=True)
    (folder / "research-01.json").write_text(json.dumps(
        {"findings": [], "owner_questions": [], "digests": {"texts": "", "sources": ""}}))
    step = sequencer._research_step(sequence, case, "case", {"phase": "state2_rules_decisions", "blocked": True})
    assert (step["phase"], step["action"]["operation"], step["blocked"]) == ("state1_models", "sources.check", True)
    assert len(step["owner_sources"]["due"]) == 1 and "OR-02" in step["owner_sources"]["due"][0]
    results = {name: {"ready": name != "state1_sources", "errors": 0, "outcome": "reported", "codes": {}}
               for name in graphs.GRAPHS["state1"].nodes}
    assert graphs.GRAPHS["state1"].decide(results, snapshot="s", tools="t")["action"] == "sources.check"
    bound = {"factory_root": None, "snapshot": "s", "tools": "t"}
    assert graphs.GRAPHS["state1"].served(case, "state1_sources", **bound) == \
        graphs.GRAPHS["state1"].direct(case, "state1_sources", **bound)
    advanced = authoring_advance.advance(case, following=lambda: sequencer._research_step(
        sequence, case, "case", {"phase": "state2_rules_decisions", "blocked": True}),
        engine="direct", provider=Model(OR_01=WEEK, OR_02=FINES))
    assert [item["operation"] for item in advanced["performed"]] == ["sources.check"]
    assert advanced["next"]["action"]["operation"] == "settle_sources"
    ticket = state2_delegation.issue(case)
    assert [item["key"] for item in ticket["owner_decisions_due"]] == ["owner:OR-02"]
    assert "owner_decisions_due" not in ticket["brief"]


def test_a_decision_is_carried_by_what_the_texts_say_not_by_its_number(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS + "\nOR-02 stands.\n")
    model = Model(OR_01=WEEK, OR_02=FINES)
    assert ledger.check(case, 1, model) == {"state": 1, "asked": 2, "failed": []}
    row = {row["key"]: row for row in ledger.fates(case)}
    assert (row["owner:OR-01"]["fate"], row["owner:OR-01"]["at"]) == ("recorded", ["M01"])
    assert _due(case, 1) == ["owner:OR-02"] and "No fines" in row["owner:OR-02"]["open"]
    # the author writes it: only the decision with the gap is asked again
    (case / "models.md").write_text(MODELS + "\nNobody pays a fine.\n")
    assert _due(case, 1) == ["unchecked 1"]
    model.answers["OR_02"], model.asked = [("No fines", "carried", "Nobody pays a fine."), FINES[1]], []
    ledger.check(case, 1, model)
    assert model.asked == ["OR_02"] and ledger.status(case, 1)["ready"]
    # a later state leaves both standing; a quotation that goes takes its decision with it
    (case / "rules.md").write_text(RULES)
    assert ledger.status(case, 2)["summary"].get("unchecked") is None
    (case / "models.md").write_text(MODELS)
    assert ledger.status(case, 2)["summary"]["unchecked"] == 1


def test_what_the_check_leaves_to_a_later_state_is_asked_there(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS)
    ledger.check(case, 1, Model(OR_01=WEEK, OR_02=[("No fines", "later", "", "State 2"), FINES[1]]))
    assert ledger.status(case, 1)["ready"]
    assert [item["key"] for item in ledger.owed(case, 2)] == ["owner:OR-02"]  # told to the author before State 2 is written
    (case / "rules.md").write_text(RULES)
    assert _due(case, 2) == ["unchecked 1"]


@pytest.mark.parametrize("rows, verdict", [
    ([("A tool is lent for a week", "carried", "a week or so"), WEEK[1]], "unproven"),
    ([("Tools are lent.", "carried", "lent for a week"), WEEK[1]], "unjudged"),
    ([("A tool is lent for a week", "later", "", 1), WEEK[1]], "absent"),
])
def test_an_answer_is_held_to_the_texts_and_asked_once_more(tmp_path: Path, rows: list, verdict: str) -> None:
    text = "# Decisions\n\n### OR-01 — Lending\n\nA tool is lent for a week. Seven days.\n"
    case = _case(tmp_path, {"owner.md": (text, {"authority": "owner"})}, frame=FRAME, models=MODELS)
    model = Model(OR_01=rows)
    ledger.check(case, 1, model)
    assert len(model.asked) == (1 if verdict == "absent" else 2)
    assert source_check.gaps(source_check.load(case)["owner:OR-01"])[0]["verdict"] == verdict
    assert _due(case, 1) == ["owner:OR-01"]


def test_an_answer_that_fails_leaves_the_others_kept(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNED, frame=FRAME, models=MODELS)
    done = ledger.check(case, 1, Model(OR_01=WEEK, OR_02=[("No fines", "perhaps")]))
    assert len(done["failed"]) == 1 and list(source_check.load(case)) == ["owner:OR-01"]
    with pytest.raises(ledger.LedgerError, match="State 1 is the last"):
        ledger.check(case, 0, Model())
