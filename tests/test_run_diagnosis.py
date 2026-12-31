"""What the first run of an application left to explain (tools/run_diagnosis.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import run_diagnosis as diagnosis

CODE = '''from app.clock import now


def lend(book, days):
    if days > 7:
        return "refused"
    if book is None:
        raise TypeError("book")
    if days == 0:
        return "today"
    return "lent"
'''
RISK = {"functions": [{"module": "loans", "function": "lend", "crap": 40.0, "uncovered": "6,8,10"},
                      {"module": "loans", "function": "whole", "crap": 1.0, "uncovered": ""}]}
JUNIT = """<testsuites><testsuite><testcase classname="tests.test_a01" name="test_told"><failure message="x"/></testcase>
<testcase classname="tests.test_a01" name="test_fine"/></testsuite></testsuites>"""


@pytest.fixture
def case(tmp_path: Path) -> Path:
    root = tmp_path / "case"
    root.mkdir()
    (root / "02_rules.md").write_text("# State 2 — Rules\n\n1. A loan of more than\n   seven days is `refused`.\n", encoding="utf-8")
    (root / "80_notes.md").write_text("# State 7 — Notes\n\n## loans\nlend: A loan of more than seven days is refused. "
                                      "A loan of no days ends today.\n\n## other\nsecret of another module\n", encoding="utf-8")
    return root


@pytest.fixture
def app(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    (root / "loans.py").write_text(CODE, encoding="utf-8")
    (root / "api.py").write_text("from app.loans import lend\n\nanswer = lend(BOOK, 3)\n", encoding="utf-8")
    return root


def _rows(*rows) -> dict:
    return {"causes": [dict(zip(("places", "cause", "quotes", "note"), row)) for row in rows]}


GOOD = _rows((["L6"], "rule_without_test", ["A loan of more than seven days is refused."], "no test lends for eight days"),
             (["L8"], "not_reachable", ["answer = lend(BOOK, 3)"], "the only caller gives a book"),
             (["L10"], "rule_without_test", ["A loan of no days ends today."], "only the note says so"))


class Provider:
    name = "test"

    def __init__(self, *answers) -> None:
        self.answers, self.texts = list(answers), []

    def complete(self, instructions: str, text: str):
        self.texts.append(text)
        return json.dumps(self.answers.pop(0)), {}


def _codes(case: Path) -> list[str]:
    return sorted(item["code"] for item in diagnosis.status(case)["findings"])


def test_a_run_not_taken_is_awaited_and_one_that_left_nothing_is_ready(case, app):
    report = diagnosis.status(case)
    assert not report["ready"] and not report["findings"]
    diagnosis.take(case, "b1", app, {"functions": []})
    assert diagnosis.status(case)["ready"]


def test_the_owner_is_the_earliest_state_that_carries_the_passage(case, app):
    assert diagnosis.take(case, "b1", app, RISK) == {"unreached": 1, "failed": 0, "survived": 0}
    assert _codes(case) == ["RUN-UNEXPLAINED"]
    provider = Provider(GOOD)
    assert diagnosis.check(case, app, provider) == {"asked": 1, "failed": []}
    assert ">>     6" in provider.texts[0] and "secret of another module" not in provider.texts[0]
    owners = {row["lines"]: row["owner"] for row in diagnosis.corrections(case)}
    assert owners == {"6": "state 2", "8": None, "10": "state 7"}
    assert diagnosis.status(case)["summary"]["corrections"] == {"state 2": 1, "state 7": 1}
    assert "lend(BOOK" not in (case / diagnosis.FILE).read_text()  # the case may be public, the application is not


def test_a_passage_nobody_wrote_and_a_place_passed_over_stop(case, app):
    diagnosis.take(case, "b1", app, RISK)
    diagnosis.check(case, app, Provider(_rows((["L6"], "code_against_spec", ["Loans are free."], "?"),
                                              (["L8"], "rule_without_test", [], "?"))))
    assert _codes(case) == ["RUN-UNEXPLAINED", "RUN-UNPROVEN", "RUN-UNPROVEN"]
    provider = Provider(_rows((["L6", "L10"], "code_invented", [], "looked in the rules")))
    diagnosis.check(case, app, provider)
    assert "Places to cover: 10\n" in provider.texts[0]
    assert {row["lines"]: row["owner"] for row in diagnosis.corrections(case)}["10"] == "state 2"


def test_that_nobody_imports_the_module_is_shown_by_the_application(case, app):
    (app / "api.py").unlink()
    diagnosis.take(case, "b1", app, RISK)
    diagnosis.check(case, app, Provider(_rows((["L6,8,10"], "not_reachable", ["=== who imports the module ===\nnobody"], ""))))
    assert diagnosis.status(case)["ready"]


def test_a_passage_that_left_the_documents_opens_the_cause_again(case, app):
    diagnosis.take(case, "b1", app, RISK)
    diagnosis.check(case, app, Provider(GOOD))
    notes = case / "80_notes.md"
    notes.write_text(notes.read_text().replace("ends today", "is refused"), encoding="utf-8")
    assert _codes(case) == ["RUN-CORRECT", "RUN-UNPROVEN"]


def test_a_new_run_keeps_the_causes_of_an_unchanged_function_only(case, app):
    diagnosis.take(case, "b1", app, RISK)
    diagnosis.check(case, app, Provider(GOOD))
    (app / "loans.py").write_text("import os\n" + CODE, encoding="utf-8")  # it moved, and a test reaches line 6 now
    moved = {"functions": [{**RISK["functions"][0], "uncovered": "9,11"}]}
    diagnosis.take(case, "b2", app, moved)
    assert {row["lines"]: row["cause"] for row in diagnosis.corrections(case)} == {"9": "not_reachable", "11": "rule_without_test"}
    (app / "loans.py").write_text("import os\n" + CODE.replace("today", "now"), encoding="utf-8")
    diagnosis.take(case, "b3", app, moved)
    assert _codes(case) == ["RUN-UNEXPLAINED"]


def test_another_application_than_the_measured_one_is_refused(case, app):
    diagnosis.take(case, "b1", app, RISK)
    (app / "loans.py").write_text(CODE.replace("today", "now"), encoding="utf-8")
    done = diagnosis.check(case, app, Provider())
    assert "take the run again" in done["failed"][0]
    with pytest.raises(diagnosis.DiagnosisError, match="is it the one"):
        diagnosis.take(case, "b1", app, {"functions": [{"module": "loans", "function": "gone", "crap": 9, "uncovered": "1"}]})


def test_a_failed_test_and_an_unnoticed_fault_need_a_cause_with_a_passage(case, app, tmp_path):
    junit = tmp_path / "j.xml"
    junit.write_text(JUNIT, encoding="utf-8")
    diagnosis.take(case, "b1", app, {"functions": []}, junit, ["eight days are lent"])
    failed, survived = "failed tests.test_a01::test_told", "survived eight days are lent"
    assert set(diagnosis.load(case)["observed"]) == {failed, survived}
    for quote, message in (("", "no cause"), ("Loans are free.", "do not carry")):
        with pytest.raises(diagnosis.DiagnosisError, match=message):
            diagnosis.settle(case, failed, "code_against_spec", quote, "the code lends")
    with pytest.raises(diagnosis.DiagnosisError, match="before it can be left"):
        diagnosis.keep(case, failed, "later")
    diagnosis.settle(case, failed, "code_against_spec", "seven days is refused.", "the code lends")
    diagnosis.settle(case, survived, "rule_without_test", "seven days is refused.", "no test lends for eight days")
    assert diagnosis.status(case)["summary"]["corrections"] == {"factory": 1, "state 2": 1}
    diagnosis.keep(case, failed, "next release")
    diagnosis.keep(case, survived, "next release")
    assert diagnosis.status(case)["ready"]


def test_a_cause_entered_by_hand_replaces_the_answer_for_its_lines(case, app):
    diagnosis.take(case, "b1", app, RISK)
    diagnosis.check(case, app, Provider(GOOD))
    key = "unreached loans.lend"
    diagnosis.settle(case, key, "not_reachable", "", "the form offers no such days", "10")
    assert {row["lines"]: row["owner"] for row in diagnosis.corrections(case)} == {"6": "state 2", "8": None, "10": None}
    with pytest.raises(diagnosis.DiagnosisError, match="not among"):
        diagnosis.settle(case, key, "not_reachable", "", "x", "7")


def test_a_row_of_the_surface_carries_its_owners_cause_and_the_tests_but_no_demand(case, app, tmp_path, capsys):
    (case / "tests/semantic").mkdir(parents=True)
    (case / diagnosis.SURFACE).write_text("| `lend(book)` | the book in the raw form |\n", encoding="utf-8")
    junit = tmp_path / "j.xml"
    junit.write_text(JUNIT, encoding="utf-8")
    diagnosis.take(case, "b1", app, {"functions": []}, junit, ["one", "other"])
    quote = "the book in the raw form"
    for cause in ("rule_without_test", "code_against_spec"):
        with pytest.raises(diagnosis.DiagnosisError, match="do not carry"):
            diagnosis.settle(case, "survived one", cause, quote, "n")
    assert diagnosis.main(["set", str(case), "failed *", "surface_unclear", "--quote", quote, "--note", "whose form"]) == 0
    assert diagnosis.main(["set", str(case), "survived *", "test_against_spec", "--quote", quote, "--note", "n"]) == 0
    assert diagnosis.main(["set", str(case), "nothing *", "surface_unclear", "--quote", quote, "--note", "n"]) == 2
    assert diagnosis.status(case)["summary"] == {"unexplained": 0, "corrections": {"surface": 1, "tests": 2}}
    (case / diagnosis.SURFACE).write_text("| `lend(book)` | the book as the model has it |\n", encoding="utf-8")
    assert {item["code"] for item in diagnosis.status(case)["findings"]} == {"RUN-UNPROVEN"}
