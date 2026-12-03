from __future__ import annotations

import json

import pytest

import design_questions
from questions_workbench import service, units

RULES = """# State 2 — Demo rules

Preamble of the rules.

## Accepted decision A01 — first

Rule one.

## Accepted decision A02 — second

Rule two.

## Carried to later states

Nothing.
"""


class UnitProvider:
    """Reviews from a script; groups points by subject; judges a topic blocking
    exactly when its subject is in `blocking` (as a quoted gap)."""

    name = "fake"

    def __init__(self, reviews: list[list[dict]], blocking: set[str] = frozenset()):
        self.reviews = list(reviews)
        self.blocking = set(blocking)
        self.instructions: list[str] = []

    def complete(self, instruction: str, text: str):
        if instruction.startswith("You judge the topics"):
            listing = text.split("=== TOPICS TO JUDGE ===")[1].splitlines()
            judgements = []
            for line in listing:
                if line[:1] == "T":
                    tid, subject = line.split(": ", 1)
                    if subject in self.blocking:
                        judgements.append({"id": tid, "kind": "consequential_gap", "quotes": ["Rule one."],
                                           "divergence": "a or b; the owner notices"})
                    else:
                        judgements.append({"id": tid, "kind": "indifferent", "why": "no one acts on it"})
            return json.dumps({"judgements": judgements}), {}
        if instruction.startswith("You receive the open points"):
            groups: dict[str, list[str]] = {}
            for line in text.splitlines():
                key, rest = line.split(": ", 1)
                groups.setdefault(rest[1:rest.index("]")], []).append(key)
            return json.dumps({"groups": [{"topic": s, "members": m} for s, m in groups.items()]}), {}
        self.instructions.append(instruction)
        return json.dumps({"open_points": self.reviews.pop(0)}), {}


def _point(subject: str, unit: str | None) -> dict:
    point = {"subject": subject, "kind": "gap", "text": "x", "question": f"what about {subject}?",
             "options": [], "default_guess": "y"}
    if unit is not None:
        point["unit"] = unit
    return point


def _case(tmp_path):
    case = tmp_path / "demo"
    case.mkdir()
    (case / "00_product.md").write_text("# State 0 — Demo\n\nA product.\n", encoding="utf-8")
    (case / "01_models.md").write_text("# State 1 — Demo models\n\n## Model M01 — Thing\n", encoding="utf-8")
    (case / "02_rules.md").write_text(RULES, encoding="utf-8")
    return case


def _ask(case, points=None, blocking=()):
    reviews = [list(points or []), list(points or []), []]
    provider = UnitProvider(reviews, set(blocking))
    return service.ask_round(case, 2, provider), provider


def test_a_state_with_decisions_is_cut_into_decision_section_preamble_and_context_units(tmp_path):
    case = _case(tmp_path)
    texts = [(0, "00_product.md", "# State 0\n"), (2, "02_rules.md", RULES)]
    found = units.units(texts, 2)
    assert list(found) == ["02_rules.md:preamble", "A01", "A02", "02_rules.md:Carried to later states", "context"]


def test_a_state_without_decisions_is_cut_into_its_sections_too():
    texts = [(0, "00_product.md", "# State 0\n"),
             (3, "30_modules.md", "# State 3 — Modules\n\nWhy.\n\n## Module store\n\nKeeps.\n\n"
                                  "## Module surface\n\nServes.\n\n## Module store\n\nAgain.\n")]
    found = units.units(texts, 3)
    assert list(found) == ["30_modules.md:preamble", "30_modules.md:Module store", "30_modules.md:Module surface",
                           "30_modules.md:Module store #2", "context"]
    assert found["30_modules.md:Module surface"]["text"] == "## Module surface\n\nServes.\n\n"
    assert list(units.units([(0, "00_product.md", "# State 0\n\n## Goal\n")], 0)) == [
        "00_product.md:preamble", "00_product.md:Goal"]


def test_the_first_round_reviews_every_unit_and_asks_each_point_to_name_one(tmp_path):
    case = _case(tmp_path)
    summary, provider = _ask(case)
    assert summary["scope"] == ["02_rules.md:preamble", "A01", "A02", "02_rules.md:Carried to later states", "context"]
    assert "these units are under review" in provider.instructions[0]
    assert "- A01: Accepted decision A01" in provider.instructions[0]


def test_a_gap_keeps_only_its_unit_open_and_is_not_asked_again_on_the_same_text(tmp_path):
    case = _case(tmp_path)
    summary, _ = _ask(case, [_point("first", "A01")], blocking={"first"})
    assert summary["blocked_units"] == ["A01"] and summary["clear"] is False
    assert summary["open_units"] == ["A01"] and summary["awaiting_disposition"] == ["T1"]
    # one round per change: the same text is not asked again, the topic waits for its disposition
    with pytest.raises(service.QuestionRoundError, match="disposition"):
        _ask(case)
    (case / "02_rules.md").write_text(RULES.replace("Rule one.", "Rule one, decided."), encoding="utf-8")
    summary, provider = _ask(case)
    assert summary["scope"] == ["A01"] and summary["closed"] is True
    assert "- A02" not in provider.instructions[0]


def test_one_clear_round_closes_a_unit_and_the_state_with_its_last_unit(tmp_path):
    case = _case(tmp_path)
    summary, _ = _ask(case, [_point("first", "A01")], blocking={"first"})
    assert service.status(case, 2)["open_units"] == ["A01"]
    service.dispose(case, 2, "T1", "accepted", reason="the owner keeps rule one as it stands")
    result = service.status(case, 2)
    assert result["closed"] is True and result["open_units"] == []
    with pytest.raises(service.QuestionRoundError, match="nothing to ask"):
        _ask(case)


def _close_all(case):
    _ask(case)
    assert service.status(case, 2)["closed"] is True


def test_editing_one_decision_reopens_only_that_decision(tmp_path):
    case = _case(tmp_path)
    _close_all(case)
    (case / "02_rules.md").write_text(RULES.replace("Rule two.", "Rule two, sharper."), encoding="utf-8")
    assert service.status(case, 2)["open_units"] == ["A02"]
    summary, _ = _ask(case)
    assert summary["scope"] == ["A02"]


def test_a_unit_restored_to_its_closed_text_is_closed_again(tmp_path):
    """client-portal State 7, 2026-12-02: a prompt edited, reviewed (round-48)
    and reverted to the text round-44 had closed was asked again (round-49)."""
    case = _case(tmp_path)
    _close_all(case)
    (case / "02_rules.md").write_text(RULES.replace("Rule two.", "Rule two, sharper."), encoding="utf-8")
    summary, _ = _ask(case)
    assert summary["scope"] == ["A02"] and service.status(case, 2)["closed"] is True
    (case / "02_rules.md").write_text(RULES, encoding="utf-8")
    status = service.status(case, 2)
    assert status["closed"] is True and status["open_units"] == []
    assert status["closed_by"]["single_round"] == len(service.state_texts(case, 2).units)
    with pytest.raises(service.QuestionRoundError, match="nothing to ask"):
        _ask(case)
    # a real change of the text, which no review saw, still reopens the unit
    (case / "02_rules.md").write_text(RULES.replace("Rule two.", "Rule two, other."), encoding="utf-8")
    assert service.status(case, 2)["open_units"] == ["A02"]


def test_a_restored_text_its_own_review_left_open_stays_open(tmp_path):
    case = _case(tmp_path)
    summary, _ = _ask(case, [_point("first", "A01")], blocking={"first"})
    assert summary["open_units"] == ["A01"]
    (case / "02_rules.md").write_text(RULES.replace("Rule one.", "Rule one, decided."), encoding="utf-8")
    _ask(case)
    assert service.status(case, 2)["closed"] is True
    (case / "02_rules.md").write_text(RULES, encoding="utf-8")
    result = service.status(case, 2)
    assert result["open_units"] == ["A01"] and result["closed"] is False


def test_editing_an_earlier_state_reopens_only_the_context_unit(tmp_path):
    case = _case(tmp_path)
    _close_all(case)
    (case / "00_product.md").write_text("# State 0 — Demo\n\nA changed product.\n", encoding="utf-8")
    assert service.status(case, 2)["open_units"] == ["context"]


def _review_with_set_aside(case, summary):
    """A kept review that set a point aside (reviews run in parallel, so which one is not fixed)."""
    reviews = [json.loads(p.read_text()) for p in (case / "questions" / "state2" / summary["round"]).glob("review-*.json")]
    return next(r for r in reviews if r["set_aside"])


def test_a_point_about_a_closed_unit_is_set_aside(tmp_path):
    case = _case(tmp_path)
    _close_all(case)
    (case / "02_rules.md").write_text(RULES.replace("Rule one.", "Rule one, sharper."), encoding="utf-8")
    summary, _ = _ask(case, [_point("second", "A02")], blocking={"second"})
    assert sorted(summary["set_aside"]) == [0, 1, 1] and summary["topics"] == []
    review = _review_with_set_aside(case, summary)
    assert review["set_aside"][0]["unit"] == "A02"


def test_a_blocking_point_that_names_no_unit_blocks_as_itself_not_every_reviewed_unit(tmp_path):
    case = _case(tmp_path)
    summary, _ = _ask(case, [_point("loose", None)], blocking={"loose"})
    assert summary["blocked_units"] == [units.NO_UNIT]
    assert summary["topics"][0]["units"] == [units.UNKNOWN]
    assert not set(summary["open_units"]) & set(summary["scope"])


def test_rounds_kept_before_units_do_not_close_a_unit(tmp_path):
    case = _case(tmp_path)
    directory = case / "questions" / "state2" / "round-01"
    directory.mkdir(parents=True)
    (directory / "summary.json").write_text(json.dumps({"round": "round-01", "documents": {}, "clear": True,
                                                        "closed": True, "topics": []}), encoding="utf-8")
    assert len(service.status(case, 2)["open_units"]) == 5
    summary, _ = _ask(case)
    assert len(summary["scope"]) == 5


def test_the_human_round_names_units(tmp_path, capsys):
    case = _case(tmp_path)
    summary, _ = _ask(case, [_point("first", "A01")], blocking={"first"})
    text = design_questions._human_round(summary)
    assert "units: reviewed=5 blocked=['A01']" in text and "(A01)" in text


LONG_RULES = """# State 2 — Demo rules

## Accepted decision A01 — first

Rule one.

## Accepted decision A02 — second

1. The first rule of the second decision stays as it was.
2. Filler line one.
3. Filler line two.
4. Filler line three.
5. Filler line four.
6. Filler line five.
7. The last rule of the second decision is about the spool size.
"""


def _git(case, *args):
    import subprocess
    subprocess.run(["git", "-C", str(case), *args], check=True, capture_output=True)


def _git_case(tmp_path):
    case = _case(tmp_path)
    (case / "02_rules.md").write_text(LONG_RULES, encoding="utf-8")
    _git(case, "init", "-q")
    _git(case, "-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    _git(case, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "closed texts")
    _close_all(case)
    return case


def test_a_closed_unit_edited_later_is_reviewed_for_its_change_only(tmp_path):
    case = _git_case(tmp_path)
    edited = LONG_RULES.replace("about the spool size.", "about the spool size, now bounded.")
    (case / "02_rules.md").write_text(edited, encoding="utf-8")
    summary, provider = _ask(case)
    assert summary["scope"] == ["A02"] and summary["changed_units"] == ["A02"]
    instruction = provider.instructions[0]
    assert "changed since its latest review" in instruction and "+7. The last rule of the second decision is about the spool size, now bounded." in instruction


def test_a_point_on_an_unchanged_passage_of_a_changed_unit_is_set_aside(tmp_path):
    case = _git_case(tmp_path)
    edited = LONG_RULES.replace("about the spool size.", "about the spool size, now bounded.")
    (case / "02_rules.md").write_text(edited, encoding="utf-8")
    old_point = {**_point("old", "A02"), "text": "The first rule of the second decision stays as it was."}
    new_point = {**_point("new", "A02"), "text": "is about the spool size, now bounded."}
    summary, _ = _ask(case, [old_point, new_point], blocking={"old", "new"})
    assert sorted(summary["set_aside"]) == [0, 1, 1]
    assert [t["topic"] for t in summary["topics"]] == ["new"] and summary["blocked_units"] == ["A02"]
    review = _review_with_set_aside(case, summary)
    assert review["set_aside"][0]["set_aside_because"].startswith("an unchanged passage")


def test_without_the_closed_text_in_git_a_changed_unit_is_reviewed_whole(tmp_path):
    case = _case(tmp_path)
    _close_all(case)
    (case / "02_rules.md").write_text(RULES.replace("Rule two.", "Rule two, sharper."), encoding="utf-8")
    summary, provider = _ask(case)
    assert summary["changed_units"] == [] and "changed since its latest review" not in provider.instructions[0]
