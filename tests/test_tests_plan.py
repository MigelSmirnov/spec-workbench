"""What the tests of a decision have to show, before they are written (tools/tests_plan.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import tests_author
import tests_plan as plan
from kernel_workbench import graphs

RULES = """# State 2 — Rules

## Accepted decision A01 — A loan ends

### Normative rules

1. A loan ends after seven days.
   - counted from the day it began.
2. A borrower is told.

### Formal invariants

```text
loan open => age(loan) < 7 days and not returned(loan)   -- A01-1
```

### Required tests

1. A loan of eight days is refused.
   Shows A01-1.

## Accepted decision A02 — The shop is open

### Normative rules

1. The town keeps the hours.

### Formal invariants

None: the town keeps the hours, no check of the case shows them.
"""


@pytest.fixture
def case(tmp_path: Path) -> Path:
    root = tmp_path / "case"
    root.mkdir()
    (root / "00_product.md").write_text("# State 0 — Loans\n\nThe shop sends no letters.\n", encoding="utf-8")
    (root / "01_models.md").write_text("# State 1 — Models\n\n## Model M01 — Loan\n\nA loan.\n", encoding="utf-8")
    (root / "02_rules.md").write_text(RULES, encoding="utf-8")
    return root


SHOWN = {"coverage": [
    {"item": "rule 1", "covered": "partial", "tests": [1], "cases": ["six days", "seven days"], "gap": "the boundary"},
    {"item": "rule 2", "covered": "none", "tests": [], "gap": "nobody is told in a test"},
    {"item": "A01-1", "covered": "partial", "tests": [1], "gap": ""}]}
CONDITIONS = {"conditions": [{"item": "A01-1", "condition": "age under 7 days", "tests": [1], "alone": True},
                             {"item": "A01-1", "condition": "not returned", "tests": [], "alone": False}],
              "tests": [{"item": "test 1", "verdict": "agrees", "quotes": []}]}
REACH = {"items": [{"item": "rules 1-2 | A01-1", "situation": "a week passes", "verdict": "happens"},
                   {"item": "rule 2 | the letter", "situation": "a letter", "verdict": "cannot_happen",
                    "quotes": ["The shop sends no letters."]},
                   {"item": "test 1", "situation": "eight days", "verdict": "unknown", "note": "who asks?"}]}


class Provider:
    name = "test"

    def __init__(self, **answers) -> None:
        self.answers = {"shown": [SHOWN], "conditions": [CONDITIONS], "reach": [REACH], **answers}
        self.asked: list[str] = []

    def complete(self, instructions: str, text: str):
        question = next(name for name, body in plan.INSTRUCTIONS.items() if body == instructions)
        self.asked.append(question)
        given = self.answers[question]
        return json.dumps(given.pop(0) if len(given) > 1 else given[0]), {}


def _open(case: Path) -> set[str]:
    return {item["key"] for item in plan.status(case)["findings"]}


STOPPED = {"A01 rule 2 unshown", "A01 A01-1 condition", "A01 rule 2 cannot_happen"}


def test_a_decision_is_read_by_its_own_numbers_and_one_kept_outside_is_not_planned(case):
    known = plan.decisions(case)
    assert list(known) == ["A01"]
    assert list(known["A01"]["units"]) == ["rule 1", "rule 2", "A01-1", "test 1"]
    assert "counted from" in known["A01"]["units"]["rule 1"]


def test_the_plan_asks_then_stops_on_what_no_test_can_answer_for(case):
    report = plan.status(case)
    assert not report["ready"] and not report["findings"] and report["summary"]["questions_to_ask"] == 3
    provider = Provider()
    assert plan.check(case, provider) == {"asked": 3, "failed": []}
    assert _open(case) == STOPPED
    assert plan.check(case, provider)["asked"] == 0 and len(provider.asked) == 3


def test_an_entry_closes_a_stop_until_its_text_changes(case):
    plan.check(case, Provider())
    plan.settle(case, sorted(STOPPED - {"A01 A01-1 condition"}), "outside", "the town sends the letters")
    assert _open(case) == {"A01 A01-1 condition"}
    plan.settle(case, ["A01 A01-1 condition"], "code", "seen in the code only")
    assert plan.status(case)["ready"]
    rules = case / "02_rules.md"
    rules.write_text(rules.read_text(encoding="utf-8").replace("is told.", "is told by letter."), encoding="utf-8")
    assert plan.status(case)["summary"]["questions_to_ask"] == 3
    plan.check(case, Provider())
    assert _open(case) == {"A01 rule 2 unshown", "A01 rule 2 cannot_happen"}


def test_an_entry_needs_a_stop_and_a_reason(case):
    plan.check(case, Provider())
    with pytest.raises(plan.PlanError, match="nothing the answers stop on"):
        plan.settle(case, ["A01 rule 1 unshown"], "wrong", "x")
    with pytest.raises(plan.PlanError, match="reason"):
        plan.settle(case, ["A01 rule 2 unshown"], "wrong", " ")


def test_what_is_passed_over_or_misquoted_is_asked_once_more_and_then_stops(case):
    short = {"coverage": SHOWN["coverage"][:2]}
    provider = Provider(shown=[short, SHOWN])
    plan.check(case, provider)
    assert provider.asked.count("shown") == 2 and _open(case) == STOPPED

    (case / plan.FILE).unlink()
    lied = {"items": [REACH["items"][0], {**REACH["items"][1], "quotes": ["Letters are forbidden."]}, REACH["items"][2]]}
    plan.check(case, Provider(shown=[short], reach=[lied]))
    assert _open(case) == {"A01 rule 2 unshown", "A01 A01-1 condition", "A01 A01-1 unanswered", "A01 rule 2 unproven"}


def test_a_passage_gone_elsewhere_asks_only_the_question_that_rested_on_it(case):
    plan.check(case, Provider())
    (case / "00_product.md").write_text("# State 0 — Loans\n\nThe shop sends letters.\n", encoding="utf-8")
    assert plan.pending(case) == [("A01", "reach")]


def test_a_broken_answer_is_reported_and_the_others_are_kept(case):
    done = plan.check(case, Provider(shown=[{"coverage": [{"item": "rule 1", "covered": "maybe"}]}]))
    assert done["asked"] == 3 and len(done["failed"]) == 1 and plan.pending(case) == [("A01", "shown")]


def test_the_authors_get_the_cases_and_what_is_not_theirs_to_show(case):
    with pytest.raises(plan.PlanError, match="not known"):
        plan.brief(case)
    assert plan.part(case, "A01") == []
    plan.check(case, Provider())
    plan.settle(case, ["A01 rule 2 unshown"], "outside", "the town tells them")
    rows = plan.brief(case)["A01"]
    assert rows[0]["cases"] == ["six days", "seven days"] and rows[0]["gap"] == "the boundary"
    assert {"item": "rule 2", "not_to_show": "the town tells them", "kept_by": "outside"} in rows
    assert any(row.get("unsettled") == "eight days" for row in rows)


def test_the_room_has_a_graph_of_its_own(case):
    graph = graphs.GRAPHS["tests"]
    bound = {"snapshot": "s", "tools": "t"}

    def step() -> tuple[str, str]:
        done = {"check": "state2_form", "outcome": "reported", "ready": True, "codes": {}, "errors": 0}
        results = {"state2_form": done, **{name: graph.direct(case, name, factory_root=None, **bound) for name in ("tests_plan", "tests_surface", "tests_author", "run_diagnosis")}}
        decided = graph.decide(results, **bound)
        return decided["step"], decided["action"]

    assert step() == ("tests_plan", "tests.check")
    plan.check(case, Provider())
    assert step() == ("tests_plan", "settle_tests")
    plan.settle(case, sorted(STOPPED), "wrong", "settled")
    assert step() == ("tests_surface", "author_tests_surface")
    (case / "tests/semantic").mkdir(parents=True)
    (case / "tests/semantic/RUNTIME_SURFACE.md").write_text("| call | reaches |\n|---|---|\n| `lend(book)` | |\n", encoding="utf-8")
    assert step() == ("tests_author", "tests.write")
    for key in plan.decisions(case):
        tests_author.without(case, key, "a review")
    assert step() == ("run_diagnosis", "tests.run")  # the room waits for the first assembly
    assert not any("tests_plan" in other.nodes for name, other in graphs.GRAPHS.items() if name != "tests")
    assert graph.served(case, "tests_plan", factory_root=None, **bound)["ready"]


def test_an_invariant_without_a_name_is_asked_about_by_its_place(case):
    rules = (case / "02_rules.md").read_text(encoding="utf-8")
    block = "loan open => age(loan) < 7 days and not returned(loan)   -- A01-1\n"
    assert block in rules
    (case / "02_rules.md").write_text(rules.replace(block, """send(loan) AND open
-> (told(borrower))
   OR (closed(shop))
told_at_most_once
silence -/> change
"""), encoding="utf-8")
    units = plan.decisions(case)["A01"]["units"]
    assert units["A01-1"].splitlines()[1:] == ["-> (told(borrower))", "   OR (closed(shop))"]
    assert (units["A01-2"], units["A01-3"]) == ("told_at_most_once", "silence -/> change")
    assert "A01-4" not in units


def test_a_misquoted_passage_nothing_rests_on_does_not_ask_again(case):
    reach = {"items": [{**REACH["items"][0], "quotes": ["No such words.", "The shop sends no letters."]}, *REACH["items"][1:]]}
    provider = Provider(reach=[reach])
    plan.check(case, provider)
    assert len(provider.asked) == 3
    assert plan.pending(case) == []
    assert plan.load(case)["answers"]["A01 reach"]["rows"][0]["quotes"] == ["The shop sends no letters."]


SOURCED = RULES.replace("2. A borrower is told.\n", "2. A borrower is told.\n\nSources:\n\n- the brief, section 2;\n- OR-07.\n", 1)


def test_a_list_of_sources_under_numbered_rules_is_no_rule(case):
    (case / "02_rules.md").write_text(SOURCED, encoding="utf-8")
    units = plan.decisions(case)["A01"]["units"]
    assert [name for name in units if name.startswith("rule ")] == ["rule 1", "rule 2"]
    assert units["rule 2"].endswith("- OR-07.")


def test_a_list_without_numbers_is_still_counted_by_place():
    assert list(plan._numbered("- one\n- two\n  - inside\n")) == ["1", "2"]


def test_a_kept_answer_about_a_unit_that_is_none_does_not_stop(case):
    decision = plan.decisions(case)["A01"]
    row = {"list": "coverage", "item": "rule 3", "units": ["rule 3"], "covered": "none", "gap": "no such rule", "quotes": []}
    plan._write(case, {**plan.load(case), "answers": {
        "A01 shown": {"sha256": decision["sha256"], "provider": "fake", "rows": [row, {**row, "units": ["rule 2"]}]}}})
    assert [gap["unit"] for gap in plan.gaps(case)] == ["rule 2"]


MISSING = "A01 A01-1 condition"


def test_a_missing_case_is_handed_to_the_author_and_does_not_hold_the_room(case):
    graph, bound = graphs.GRAPHS["tests"], {"snapshot": "s", "tools": "t"}

    def step() -> str:
        done = {"check": "state2_form", "outcome": "reported", "ready": True, "codes": {}, "errors": 0}
        names = ("tests_plan", "tests_surface", "tests_author", "run_diagnosis")
        return graph.decide({"state2_form": done, **{name: graph.direct(case, name, factory_root=None, **bound) for name in names}}, **bound)["step"]

    plan.check(case, Provider())
    plan.settle(case, sorted(STOPPED - {MISSING}), "outside", "the town tells them")
    assert step() == "tests_plan"  # the rule is clear, only a case is missing, and the room stands on it
    plan.settle(case, [MISSING], "author", "no test returns a book", ["a book returned on day two is not open"])
    assert plan.status(case)["ready"] and step() == "tests_surface"
    owed = plan.owed(case, "A01")
    assert [(one["item"], one["case"]) for one in owed.values()] == [("A01-1", "a book returned on day two is not open")]
    row = next(row for row in plan.brief(case)["A01"] if "must_show" in row)
    assert row["item"] == "A01-1" and row["must_show"] == {name: one["case"] for name, one in owed.items()}
    assert not any(row.get("kept_by") == "author" for row in plan.brief(case)["A01"])


def test_only_a_missing_case_goes_to_the_author_alone_and_with_its_text(case):
    differs = {**CONDITIONS, "tests": [{"item": "test 1", "verdict": "differs", "quotes": ["A borrower is told."]}]}
    plan.check(case, Provider(conditions=[differs]))
    for key in ("A01 test 1 test", "A01 rule 2 cannot_happen"):
        with pytest.raises(plan.PlanError, match="no missing case"):
            plan.settle(case, [key], "author", "x", ["a case"])
    for keys, cases in (([MISSING], []), ([MISSING], [" "]), ([MISSING, "A01 rule 2 unshown"], ["a case"])):
        with pytest.raises(plan.PlanError, match="one stop at a time"):
            plan.settle(case, keys, "author", "x", cases)
    with pytest.raises(plan.PlanError, match="only the fate `author`"):
        plan.settle(case, [MISSING], "code", "x", ["a case"])
    record = plan.load(case)  # nor does an entry written by hand pass
    sha = {gap["key"]: gap["sha256"] for gap in plan.gaps(case)}
    record["settled"] = {"A01 test 1 test": {"fate": "author", "reason": "x", "sha256": sha["A01 test 1 test"], "cases": ["a case"]},
                         MISSING: {"fate": "author", "reason": "x", "sha256": sha[MISSING]}}
    plan._write(case, record)
    assert {"A01 test 1 test", MISSING} <= _open(case) and plan.owed(case, "A01") == {}


def test_a_case_handed_over_grows_old_with_its_rule(case):
    plan.check(case, Provider())
    plan.settle(case, [MISSING], "author", "no test returns a book", ["a returned book"])
    rules = case / "02_rules.md"
    rules.write_text(rules.read_text(encoding="utf-8").replace("< 7 days", "< 8 days"), encoding="utf-8")
    assert plan.status(case)["summary"]["questions_to_ask"] == 3
    plan.check(case, Provider())
    assert MISSING in _open(case) and plan.owed(case, "A01") == {}
