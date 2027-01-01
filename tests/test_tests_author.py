"""One file of tests a decision, its judge and its one correction (tools/tests_author.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import tests_author as author

RULES = """# State 2 — Rules

## Accepted decision A01 — a book is lent for a week

Accepted.

### Normative rules

1. A book is lent for one to seven days.

### Formal invariants

```text
lent => 1 <= days <= 7   -- A01-1
```

### Required tests

- Witness: a book lent for eight days is refused. [witness: verification:shop_a01_eight_days_refused]

### Consequence

None.
"""
LIST = """| call | reaches |
|---|---|
| `lend(book, days=…)` | `serve` |
"""
FIRST = '''import pytest


@pytest.mark.parametrize("days", [1, 7], ids=["one", "seven"])
def test_lent(semantic_runtime, days):
    assert semantic_runtime.lend("b", days=days) == "lent"


def test_eight_days_refused(semantic_runtime):
    assert semantic_runtime.lend("b", days=8) == "refused"


# UNSETTLED: nothing shows the clock.
'''
ZERO = '''

def test_zero_refused(semantic_runtime):
    assert semantic_runtime.lend("b", days=0) == "refused"
'''
JUDGED = {"expectations": [], "faults": [{"item": "rule 1", "fault": "zero days are lent", "why": "never asked"}],
          "misuse": [], "not_showable": ["the shelf"]}


class Model:
    name = "stand-in"

    def __init__(self, **answers):
        self.answers = {"write": [FIRST], "judge": [json.dumps(JUDGED)], "correct": [], **answers}
        self.asked: list[tuple[str, str]] = []

    def complete(self, instructions, text):
        kind = {author.WRITE: "write", author.JUDGE: "judge", author.CORRECT: "correct", author.REVIEW: "review"}[instructions]
        self.asked.append((kind, text))
        return self.answers[kind].pop(0), {}


def _answer(text, findings, **changed):
    return f"{text}\n{author.MARK}\n" + json.dumps({"findings": findings, "changed": changed})


@pytest.fixture
def case(tmp_path: Path) -> Path:
    (tmp_path / "tests/semantic").mkdir(parents=True)
    (tmp_path / author.tests_surface.SURFACE).write_text(LIST, encoding="utf-8")
    (tmp_path / "02_rules.md").write_text(RULES, encoding="utf-8")
    (tmp_path / "70_notes.md").write_text("A note nobody shows the author.\n", encoding="utf-8")
    return tmp_path


def _codes(case):
    return sorted(item["code"] for item in author.status(case)["findings"])


def _text(case):
    return (case / "tests/semantic/test_a01.py").read_text(encoding="utf-8")


def test_a_decision_is_written_judged_and_corrected_once(case):
    model = Model(correct=[_answer(FIRST + ZERO, {"F1": {"tests": ["test_zero_refused"]}})])
    assert author.status(case)["summary"] == {"decisions": 1, "waiting": {"A01": "write"}, "questions_to_ask": 4, "asked": 0}
    assert author.run(case, model, steps=2) == {"done": {"A01": ["write", "judge"]}, "failed": [], "asked": 2}
    assert _codes(case) == ["AUTHOR-FINDING", "AUTHOR-UNSETTLED", "AUTHOR-UNSETTLED"]
    assert author.run(case, model, steps=3)["done"] == {"A01": ["correct"]}
    report = author.status(case)
    assert report["ready"] and "test_zero_refused" in _text(case)
    assert not author.tests_surface.status(case)["findings"]  # written against the list as it stands
    assert not any("A note nobody shows" in text for _, text in model.asked)
    assert "zero days are lent" in model.asked[-1][1]


@pytest.mark.parametrize(("answer", "why"), [
    (_answer(FIRST.replace("[1, 7], ids=[\"one\", \"seven\"]", "[1], ids=[\"one\"]") + ZERO, {"F1": {"tests": ["test_zero_refused"]}}), "test_lent[seven] is gone"),
    (_answer(FIRST.replace("[1, 7]", "[1, 6]") + ZERO, {"F1": {"tests": ["test_zero_refused"]}}), "test_lent changed"),
    (_answer(FIRST.replace('days=8) == "refused"', 'days=8)') + ZERO, {"F1": {"tests": ["test_zero_refused"]}}), "test_eight_days_refused changed"),
    (_answer(FIRST, {"F1": {"tests": ["test_zero_refused"]}}), "not in the file"),
    (_answer(FIRST, {}), "neither shown by a test nor declined"),
    (FIRST, "JSON object are needed"),
], ids=["lost-case", "changed-value", "changed-test", "no-such-test", "unanswered", "no-list"])
def test_a_correction_that_loses_or_skips_something_stays_outside(case, answer, why):
    model = Model(correct=[answer, answer])
    author.run(case, model, steps=2)
    failed = author.run(case, model)["failed"]
    assert len(failed) == 1 and why in failed[0] and author.status(case)["summary"]["asked"] == 4
    assert _text(case) == FIRST and "AUTHOR-REJECTED" in _codes(case)
    assert why in model.asked[-1][1]  # the second time it was told


def test_a_loss_that_is_said_is_taken(case):
    less = FIRST.replace("[1, 7], ids=[\"one\", \"seven\"]", "[1], ids=[\"one\"]")
    model = Model(correct=[_answer(less, {"F1": {"declined": "no call", "because": "no_call"}}, **{"test_lent[seven]": "the same as one"})])
    author.run(case, model, steps=2)
    assert author.run(case, model)["failed"] == [] and author.status(case)["summary"]["waiting"] == {"A01": "review"}


@pytest.mark.parametrize(("old", "new", "why"), [
    ('.lend("b", days=8)', '.take("b")', "in no table"),
    ("test_eight_days_refused", "test_other", "no test is named test_eight_days_refused"),
    (', ids=["one", "seven"]', "", "literal name"),
    ('"seven"]', '"' + "x" * 61 + '"]', "literal name"),
    ("import pytest", "import pytest, time\ntime.sleep(1)", "not allowed"),
], ids=["unlisted", "witness", "no-ids", "long-id", "sleep"])
def test_a_file_that_breaks_a_rule_never_reaches_the_case(case, old, new, why):
    bad = FIRST.replace(old, new)
    failed = author.run(case, Model(write=[bad, bad]))["failed"]
    assert why in failed[0] and not (case / "tests/semantic/test_a01.py").exists()
    assert author.run(case, Model(write=[bad, FIRST])) == {"done": {"A01": ["write"]}, "failed": [], "asked": 2}


def test_names_are_those_pytest_gives():
    found, said = author.cases('''import pytest
ROWS = [pytest.param(1, id="a"), pytest.param(2, id="b")]


@pytest.mark.parametrize("y", ["p"])
@pytest.mark.parametrize("x", ROWS)
def test_x(x, y):
    pass
''')
    assert list(found) == ["test_x[a-p]", "test_x[b-p]"] and not said


def test_a_file_from_before_and_one_changed_by_hand_are_adopted(case):
    path = case / "tests/semantic/test_a01_books.py"
    path.write_text(FIRST, encoding="utf-8")
    assert _codes(case) == ["AUTHOR-NOT-ADOPTED"]
    author.adopt(case, "A01", "written before the room")
    assert author.status(case)["summary"]["waiting"] == {"A01": "judge"}
    path.write_text(FIRST.replace("[1, 7], ids=[\"one\", \"seven\"]", "[1], ids=[\"one\"]"), encoding="utf-8")
    assert "AUTHOR-CHANGED" in _codes(case)
    assert "changed by hand" in author.run(case, Model())["failed"][0]
    assert author.adopt(case, "A01", "seven is A02's")["changed"] == {"test_lent[seven]": "seven is A02's"}


def test_a_finding_is_closed_by_hand_and_a_changed_decision_opens_one(case):
    author.run(case, Model(), steps=2)
    with pytest.raises(author.AuthorError, match="no such test"):
        author.close(case, "A01", ["F1"], ["test_none"], "")
    author.close(case, "A01", ["F1"], ["test_lent[one]"], "")
    assert author.status(case)["ready"]
    (case / "02_rules.md").write_text(RULES.replace("one to seven", "two to seven"), encoding="utf-8")
    assert author.status(case)["summary"]["waiting"] == {"A01": "correct"}
    name = next(item["key"] for item in author.status(case)["findings"] if item["code"] == "AUTHOR-FINDING").split()[1]
    author.close(case, "A01", [name], [], "the witnesses hold")
    assert author.status(case)["ready"]


def test_only_a_cause_that_is_the_tests_comes_back_to_the_author(case, monkeypatch):
    author.run(case, Model(), steps=2)
    author.close(case, "A01", ["F1"], [], "no call")
    rows = [{"key": f"failed tests.semantic.{name}::test_lent", "owner": "factory", "note": "the order is not given", "quotes": []}
            for name in ("test_a01", "test_a02")]
    rows.append({"key": "survived loans.lend +4: boundary > made >=", "owner": "factory", "note": "seven days are not asked",
                 "quotes": []})
    monkeypatch.setattr(author.run_diagnosis, "corrections", lambda case: rows)
    assert author.status(case)["ready"]
    rows[2]["owner"], rows[2]["quotes"] = "tests", ["A book is lent for one to seven days."]  # a fault nobody noticed names no test: its rule does
    assert author.status(case)["summary"]["waiting"] == {"A01": "correct"}
    rows[0]["owner"], rows[2]["quotes"] = "tests", []
    assert author.status(case)["summary"]["waiting"] == {"A01": "correct"}


def test_a_correction_that_reaches_no_author_is_a_stop(case, monkeypatch):
    author.run(case, Model(), steps=2)
    author.close(case, "A01", ["F1"], [], "no call")
    row = {"key": "survived loans.lend +4: x", "owner": "tests", "note": "n", "quotes": ["what State 6 says of the days"]}
    monkeypatch.setattr(author.run_diagnosis, "corrections", lambda case: [row])
    report = author.status(case)
    assert not report["ready"] and not report["summary"]["waiting"]
    assert [(item["code"], item["key"]) for item in report["findings"] if item["severity"] == "block"] == [("AUTHOR-HOMELESS", row["key"])]
    row["kept"] = "nobody is going to ask that"
    assert author.status(case)["ready"]


def test_a_correction_of_a_decision_without_tests_is_a_stop(case, monkeypatch):
    author.without(case, "A01", "a review")
    row = {"key": "survived loans.lend +4: x", "owner": "tests", "note": "n", "quotes": ["A book is lent for one to seven days."]}
    monkeypatch.setattr(author.run_diagnosis, "corrections", lambda case: [row])
    assert _codes(case) == ["AUTHOR-HOMELESS"]


def test_a_decision_without_tests_holds_while_its_text_does(case):
    author.without(case, "A01", "a review")
    assert author.status(case)["ready"]
    (case / "02_rules.md").write_text(RULES.replace("one to seven", "two to seven"), encoding="utf-8")
    assert author.status(case)["summary"]["waiting"] == {"A01": "write"}


def test_the_plan_goes_to_the_author_and_not_to_the_judge(case, monkeypatch):
    monkeypatch.setattr(author.tests_plan, "part", lambda case, key: [{"item": "rule 1", "cases": ["eight days"]}])
    model = Model(correct=[_answer(FIRST + ZERO, {"F1": {"tests": ["test_zero_refused"]}})])
    author.run(case, model, steps=3)
    assert ["THE PLAN OF ITS TESTS" in text for _, text in model.asked] == [True, False, True]


def test_nobody_is_asked_while_the_list_gives_a_call_that_cannot_be_read(case):
    path = case / author.tests_surface.SURFACE
    path.write_text(LIST + "| `back(book)` gives it back | `serve` |\n", encoding="utf-8")
    model = Model()
    with pytest.raises(author.AuthorError, match="back"):
        author.run(case, model)
    assert not model.asked
    assert "SURFACE-UNREAD-CALL" in [item["code"] for item in author.tests_surface.status(case)["findings"]]


def test_a_test_that_only_says_it_otherwise_has_not_changed():
    said = FIRST.replace("(semantic_runtime):\n    assert", '(semantic_runtime):\n    """Eight."""\n    assert')
    assert said != FIRST and author.cases(said) == author.cases(FIRST)


def test_a_kept_answer_is_held_again_without_asking(case):
    path = case / author.tests_surface.SURFACE
    answer = _answer(FIRST + ZERO.replace("days=0", "days=0, late=True"), {"F1": {"tests": ["test_zero_refused"]}})
    model = Model(correct=[answer, answer])
    author.run(case, model, steps=3)
    with pytest.raises(author.AuthorError, match="other parameters"):
        author.take(case, "A01")
    path.write_text(LIST.replace("days=…", "days=…, late=…"), encoding="utf-8")
    assert author.take(case, "A01") == "correct" and len(model.asked) == 4
    assert author.status(case)["ready"] and "late=True" in _text(case)
    with pytest.raises(author.AuthorError, match="no answer"):
        author.take(case, "A01")


def test_a_kept_first_answer_is_taken_too(case):
    path = case / author.tests_surface.SURFACE
    path.write_text(LIST.replace("lend", "give"), encoding="utf-8")
    author.run(case, Model(write=[FIRST, FIRST]))
    path.write_text(LIST, encoding="utf-8")
    assert author.take(case, "A01") == "write" and _text(case) == FIRST


def test_that_a_test_notices_a_fault_is_shown_by_a_run_and_not_by_a_word(case, monkeypatch):
    fault = "loans.lend +4: boundary > made >="
    rows = [{"key": f"survived {fault}", "owner": "tests", "note": "seven days are not asked",
             "quotes": ["A book is lent for one to seven days."]}]
    monkeypatch.setattr(author.run_diagnosis, "corrections", lambda case: rows)
    author.run(case, Model(), steps=2)
    author.close(case, "A01", ["F1"], [], "no call")
    name = next(item["key"] for item in author.status(case)["findings"] if item["code"] == "AUTHOR-FINDING").split()[1]

    def run(noticed, text=None):
        return {"tests": {"tests/semantic/test_a01.py": author._digest(text or _text(case))}, "faults": {fault: noticed}}

    author.close(case, "A01", [name], ["test_lent[seven]"], "")
    report = author.status(case)
    assert not report["ready"] and not report["summary"]["waiting"] and "AUTHOR-UNSHOWN" in _codes(case)  # no model is asked
    for other in (run(["x"], "another text"), {**run([]), "faults": {}}):
        assert author.prove(case, other)["not_run"] == [f"A01 {name}"]
    assert author.prove(case, run([]))["open_again"] == [f"A01 {name}"]
    model = Model(correct=[_answer(FIRST + ZERO, {name: {"tests": ["test_zero_refused"]}})])
    assert author.run(case, model)["done"] == {"A01": ["correct"]}
    assert "test_lent[seven] was said to notice it" in model.asked[0][1]
    assert author.prove(case, run(["tests.semantic.test_a01::test_zero_refused"]))["shown"] == [f"A01 {name}"]
    assert author.status(case)["ready"]
    path = case / "tests/semantic/test_a01.py"
    path.write_text(_text(case) + "\n# a helper changed, say\n", encoding="utf-8")
    author.adopt(case, "A01", "by hand")
    assert "AUTHOR-UNSHOWN" in _codes(case)  # another text: the run says nothing of it


def test_a_declined_fault_needs_no_run(case, monkeypatch):
    rows = [{"key": "survived loans.lend +4: x", "owner": "tests", "note": "n", "quotes": ["A book is lent for one to seven days."]}]
    monkeypatch.setattr(author.run_diagnosis, "corrections", lambda case: rows)
    author.run(case, Model(), steps=2)
    names = [item["key"].split()[1] for item in author.status(case)["findings"] if item["code"] == "AUTHOR-FINDING"]
    author.close(case, "A01", names, [], "no listed call can show it")
    assert author.status(case)["ready"]
    with pytest.raises(author.AuthorError, match="must carry"):
        author.prove(case, {})


@pytest.mark.parametrize(("told", "why"), [
    ({}, "because of what"),
    ({"because": "document"}, "quotes none"),
    ({"because": "document", "quotes": ["A book is lent for a year."]}, "do not carry"),
    ({"because": "conflict", "quotes": ["A book is lent for one", "A book is lent for one"]}, "two passages that differ"),
    ({"because": "conflict", "quotes": ["lent for one to seven days"]}, "two passages that differ"),
    ({"because": "conflict", "quotes": ["A book is lent for one to seven days.", "a book lent for eight days is refused"]}, "`between`"),
    ({"because": "conflict", "quotes": ["A book is lent for one to seven days.", "a book lent for eight days is refused"],
      "between": ["lent for", "lent for"]}, "`between`"),
], ids=["bare", "no-quote", "invented", "same-twice", "one-side", "unnamed", "same-word"])
def test_a_finding_is_not_declined_on_a_word_about_the_documents(case, told, why):
    answer = _answer(FIRST, {"F1": {"declined": "the names conflict", **told}})
    author.run(case, Model(), steps=2)
    failed = author.run(case, Model(correct=[answer, answer]))["failed"]
    assert len(failed) == 1 and why in failed[0]


def test_a_conflict_with_both_its_passages_is_taken(case):
    quotes = ["A book is lent for one to seven days.", "a book lent for eight days is refused"]
    answer = _answer(FIRST, {"F1": {"declined": "they differ", "because": "conflict", "quotes": quotes,
                                    "between": ["one to seven days", "eight days"]}})
    assert author.run(case, Model(correct=[answer]), steps=3)["failed"] == []


def _word(upheld, *calls):
    return json.dumps({"findings": {"F1": {"upheld": upheld, "calls": list(calls), "why": "it can be lent for none"}}})


DECLINED = _answer(FIRST, {"F1": {"declined": "nothing asks for zero days", "because": "no_call"}})


def test_the_judge_reads_what_the_author_declined(case):
    model = Model(correct=[DECLINED], review=[_word(True)])
    assert author.run(case, model, steps=9)["done"] == {"A01": ["write", "judge", "correct", "review"]}
    assert "nothing asks for zero days" in model.asked[-1][1] and "zero days are lent" in model.asked[-1][1]
    assert author.status(case)["ready"]


def test_what_the_judge_does_not_uphold_goes_back_once_and_is_then_disputed(case):
    model = Model(correct=[DECLINED, DECLINED], review=[_word(False, "`lend(book, days=0)`")] * 2)
    steps = ["write", "judge", "correct", "review", "correct", "review"]
    assert author.run(case, model, steps=9)["done"] == {"A01": steps}
    assert "it can be lent for none" in model.asked[4][1]
    report = author.status(case)
    assert not report["ready"] and not report["summary"]["waiting"] and "AUTHOR-DISPUTED" in _codes(case)
    author.close(case, "A01", ["F1"], [], "the shop has no such form")
    assert author.status(case)["ready"]


@pytest.mark.parametrize(("answer", "why"), [
    (_word(False), "names no call of the list"), (_word(False, "borrow"), "names no call of the list"),
    ('{"findings": {}}', "neither upheld nor sent back"), ("Yes.", "not the JSON"),
], ids=["no-call", "unlisted-call", "passed-over", "prose"])
def test_a_reading_that_cannot_be_held_leaves_the_decline_waiting(case, answer, why):
    failed = author.run(case, Model(correct=[DECLINED], review=[answer, answer]), steps=9)["failed"]
    assert len(failed) == 1 and why in failed[0]
    assert author.status(case)["summary"]["waiting"] == {"A01": "review"}


HELPED = FIRST.replace("import pytest\n", """import pytest

BOOK = "b"


def _lend(rt, days):
    return rt.lend(BOOK, days=days)
""").replace('semantic_runtime.lend("b", days=days)', "_lend(semantic_runtime, days)")


@pytest.mark.parametrize(("old", "new", "name"), [
    ("return rt.lend(BOOK, days=days)", "return rt.lend(BOOK, days=days + 0)", "_lend"),
    ('BOOK = "b"', 'BOOK = "c"', "BOOK"),
], ids=["helper", "constant-behind-it"])
def test_what_earlier_tests_share_does_not_change_unsaid(case, old, new, name):
    text, closed = HELPED.replace(old, new) + ZERO, {"F1": {"tests": ["test_zero_refused"]}}
    author.run(case, Model(write=[HELPED]), steps=2)
    silent = _answer(text, closed)
    failed = author.run(case, Model(correct=[silent, silent]))["failed"]
    assert len(failed) == 1 and f"{name}, which 1 tests of the file use, changed" in failed[0]
    assert author.run(case, Model(correct=[_answer(text, closed, **{name: "the list gives it so"})]))["failed"] == []


def test_a_new_helper_or_another_docstring_is_no_change(case):
    said = HELPED.replace("def _lend(rt, days):\n", 'def _lend(rt, days):\n    """Lend."""\n')
    author.run(case, Model(write=[HELPED]), steps=2)
    answer = _answer(said + "\n\ndef _new():\n    return 0\n" + ZERO, {"F1": {"tests": ["test_zero_refused"]}})
    assert author.run(case, Model(correct=[answer]))["failed"] == []


TWO = json.dumps({**JUDGED, "faults": [*JUDGED["faults"], {"item": "rule 1", "fault": "a year is lent", "why": "never asked"}]})


def test_a_decline_that_cannot_be_taken_does_not_cost_the_whole_correction(case):
    bad = {"declined": "no", "because": "document", "quotes": ["No such words."]}
    answer = _answer(FIRST + ZERO, {"F1": {"tests": ["test_zero_refused"]}, "F2": bad})
    model = Model(judge=[TWO], correct=[answer, answer])
    assert author.run(case, model, steps=3)["failed"] == []
    assert [kind for kind, _ in model.asked].count("correct") == 2  # it was told once
    report = author.status(case)
    assert "test_zero_refused" in _text(case) and report["summary"]["waiting"] == {"A01": "correct"}
    assert [item["key"] for item in report["findings"] if item["code"] == "AUTHOR-FINDING"] == ["A01 F2"]


def test_what_else_keeps_a_correction_out_still_does(case):
    bad = {"declined": "no", "because": "document", "quotes": ["No such words."]}
    answer = _answer(FIRST.replace("[1, 7]", "[1, 6]") + ZERO, {"F1": {"tests": ["test_zero_refused"]}, "F2": bad})
    failed = author.run(case, Model(judge=[TWO], correct=[answer, answer]), steps=3)["failed"]
    assert len(failed) == 1 and "test_lent changed" in failed[0] and _text(case) == FIRST


def test_a_name_the_documents_carry_as_the_file_writes_it_is_no_misuse(case):
    (case / "02_rules.md").write_text(RULES + "\nThe shelf is `shelf_id`.\n", encoding="utf-8")
    rows = [{"test": "test_lent", "why": "days is spelled days", "name": {"file": "`days`", "documents": "`days`"}},
            {"test": "test_lent", "why": "the list has another", "name": {"file": "lend", "documents": "shelf_id"}},
            {"test": "test_lent", "why": "no such name anywhere", "name": {"file": "parametrize", "documents": "seven_days"}},
            {"test": "test_lent", "why": "nobody listed it", "name": {"file": "", "documents": "shelf_id"}},
            {"test": "test_lent", "why": "the shop may be shut", "name": {"file": "", "documents": ""}},
            {"test": "test_lent", "why": "another word", "name": {"file": "parametrize", "documents": "shelf_id"}}]
    author.run(case, Model(judge=[json.dumps({**JUDGED, "misuse": rows, "expectations": rows[:1]})]), steps=2)
    judge = json.loads((case / author.FILE).read_text(encoding="utf-8"))["decisions"]["A01"]["judge"]
    assert [judge["findings"][name]["why"] for name in ("F1", "M1", "M2")] == ["never asked", "the shop may be shut", "another word"]
    assert "M3" not in judge["findings"] and "E1" not in judge["findings"]
    assert [row["why"] for row in judge["not_taken"]] == [row["why"] for row in rows[:1] + rows[:4]]


OWED = "a book lent for no day at all is refused"


@pytest.fixture
def owing(case) -> str:
    """The plan of the tests hands the author one case; its name."""
    plan = author.tests_plan
    decision = plan.decisions(case)["A01"]
    rows = {"shown": [{"list": "coverage", "units": [unit], "covered": "full"} for unit in ("rule 1", "A01-1")],
            "conditions": [{"list": "conditions", "units": ["A01-1"], "condition": "at least one day", "alone": False},
                           {"list": "tests", "units": ["test 1"], "verdict": "differs", "quotes": ["A book is lent for one to seven days."]}],
            "reach": []}
    plan._write(case, {**plan.load(case), "answers": {
        f"A01 {name}": {"sha256": decision["sha256"], "provider": "stand-in", "rows": found} for name, found in rows.items()}})
    plan.settle(case, ["A01 A01-1 condition"], "author", "no test lends for no day", [OWED])
    return next(iter(plan.owed(case, "A01")))


class Reader(Model):
    def __init__(self, **answers):
        super().__init__(**{"judge": [json.dumps({**JUDGED, "faults": []})], "confirm": [], **answers})

    def complete(self, instructions, text):
        if instructions == author.CONFIRM:
            self.asked.append(("confirm", text))
            return self.answers["confirm"].pop(0), {}
        return super().complete(instructions, text)


def _seen(name, *tests, why=""):
    return json.dumps({"cases": {name: {"shown": bool(tests), "tests": list(tests), "why": why}}})


def test_an_owed_case_goes_to_the_author_and_is_closed_by_the_test_the_judge_names(case, owing):
    model = Reader(confirm=[_seen(owing, why="zero days are never lent"), _seen(owing, "test_zero_refused")],
                   correct=[_answer(FIRST + ZERO, {owing: {"tests": ["test_zero_refused"]}})])
    assert author.status(case)["summary"]["questions_to_ask"] == 6
    assert author.run(case, model, steps=3)["done"] == {"A01": ["write", "judge", "confirm"]}
    report = author.status(case)
    assert not report["ready"] and OWED in next(item["message"] for item in report["findings"] if item["code"] == "AUTHOR-OWED")
    assert author.run(case, model)["done"] == {"A01": ["correct"]}
    assert not author.status(case)["ready"]  # the author's word does not close it
    assert author.run(case, model)["done"] == {"A01": ["confirm"]} and author.status(case)["ready"]
    asked = dict(model.asked)
    assert OWED in asked["write"] and OWED not in asked["judge"] and "zero days are never lent" in asked["correct"]
    assert model.asked[2][0] == "confirm" and OWED in model.asked[2][1]


def test_a_case_not_found_twice_waits_for_a_person_and_no_hand_closes_it(case, owing):
    model = Reader(confirm=[_seen(owing, why="not there"), _seen(owing, why="still not there"), _seen(owing, "test_zero_refused")],
                   correct=[_answer(FIRST + ZERO, {owing: {"tests": ["test_zero_refused"]}})])
    author.run(case, model, steps=6)
    report = author.status(case)
    assert not report["ready"] and report["summary"]["waiting"] == {}
    assert "still not there" in next(item["message"] for item in report["findings"] if item["code"] == "AUTHOR-OWED")
    with pytest.raises(author.AuthorError):
        author.close(case, "A01", [owing], ["test_zero_refused"], "")
    path = case / "tests/semantic/test_a01.py"
    path.write_text(_text(case).replace('days=0) == "refused"', 'days=0) != "lent"'), encoding="utf-8")
    author.adopt(case, "A01", "mended by hand")
    assert author.status(case)["summary"]["waiting"] == {"A01": "confirm"}
    author.run(case, model)
    assert author.status(case)["ready"]


def test_an_owed_case_declined_and_upheld_still_holds_the_tests(case, owing):
    model = Reader(confirm=[_seen(owing, why="not there")],
                   correct=[_answer(FIRST, {owing: {"declined": "no call lends for no day", "because": "no_call"}})],
                   review=[json.dumps({"findings": {owing: {"upheld": True, "calls": [], "why": "so it is"}}})])
    author.run(case, model, steps=6)
    report = author.status(case)
    assert not report["ready"] and report["summary"]["waiting"] == {}
    assert "no call lends for no day" in next(item["message"] for item in report["findings"] if item["code"] == "AUTHOR-OWED")
    author.tests_plan.settle(case, ["A01 A01-1 condition"], "code", "the form of the request keeps it")
    assert author.status(case)["ready"]


def test_any_change_of_the_file_asks_for_the_confirmation_again(case, owing):
    model = Reader(write=[FIRST + ZERO], confirm=[_seen(owing, "test_zero_refused")])
    author.run(case, model, steps=3)
    assert author.status(case)["ready"]
    path = case / "tests/semantic/test_a01.py"
    path.write_text(_text(case) + "\n# a word\n", encoding="utf-8")
    author.adopt(case, "A01", "a word")
    assert author.status(case)["summary"]["waiting"] == {"A01": "confirm"}


@pytest.mark.parametrize(("answer", "why"), [
    ('{"cases": {}}', "neither shown nor missing"),
    ("CASE:test_nowhere", "not in the file"),
    ("CASE:", "does not say what is missing"),
    ("none", "not the JSON"),
], ids=["skipped", "no-such-test", "no-reason", "no-json"])
def test_a_confirmation_that_names_no_test_of_the_file_is_not_taken(case, owing, answer, why):
    given = _seen(owing, *filter(None, [answer[5:]])) if answer.startswith("CASE:") else answer
    model = Reader(confirm=[given, given])
    author.run(case, model, steps=2)
    failed = author.run(case, model)["failed"]
    assert len(failed) == 1 and why in failed[0] and author.status(case)["summary"]["waiting"] == {"A01": "confirm"}


def test_a_decision_with_an_owed_case_cannot_go_without_tests(case, owing):
    with pytest.raises(author.AuthorError, match="needs tests"):
        author.without(case, "A01", "a review")


def test_a_decision_said_to_need_no_tests_asks_for_them_once_a_case_is_owed(case):
    author.without(case, "A01", "a review")
    assert author.status(case)["ready"]
    record = author.load(case)
    plan = author.tests_plan
    decision = plan.decisions(case)["A01"]
    plan._write(case, {**plan.load(case), "answers": {"A01 conditions": {"sha256": decision["sha256"], "provider": "stand-in", "rows": [
        {"list": "conditions", "units": ["A01-1"], "condition": "at least one day", "alone": False}]}}})
    plan.settle(case, ["A01 A01-1 condition"], "author", "no test lends for no day", [OWED])
    assert author.load(case) == record and author.status(case)["summary"]["waiting"] == {"A01": "write"}
