from __future__ import annotations

from pathlib import Path

import pytest

import design_state0
from test_authoring_pipeline_core import FRAME


def _codes(tmp_path: Path, text: str, name: str = "00_product.md") -> list[str]:
    (tmp_path / name).write_text(text, encoding="utf-8")
    return [item["code"] for item in design_state0.check(tmp_path)["findings"]]


def test_a_frame_written_as_one_is_ready(tmp_path: Path) -> None:
    assert _codes(tmp_path, FRAME) == []
    assert design_state0.check(tmp_path)["ready"] is True


def test_a_case_without_a_frame_says_so(tmp_path: Path) -> None:
    assert [item["code"] for item in design_state0.check(tmp_path)["findings"]] == ["S0-NO-FRAME"]


def test_a_working_paper_named_as_state0_is_refused(tmp_path: Path) -> None:
    (tmp_path / "00_product.md").write_text(FRAME, encoding="utf-8")
    assert _codes(tmp_path, "# Boundary review\n", "00_review.md") == ["S0-HEADING"]


@pytest.mark.parametrize("old, new, code", [
    ("# State 0 — Product frame", "# Product. Stage 0", "S0-HEADING"),
    ("## Actors and trust boundaries", "## Participants", "S0-SECTION"),
    ("| action | who | output | failure |", "| action | who | output |", "S0-ACTIONS-COLUMNS"),
    ("| an unknown thing is refused |", "| |", "S0-ACTION-INCOMPLETE"),
    ("### R0-01 — The total is kept between runs", "### The total is kept between runs", "S0-DECISION-ID"),
    ("### R0-01 — The total is kept between runs", "The total is kept.", "S0-NO-DECISION"),
    ("None.", "- What does the owner count?", "S0-QUESTION-ID"),
    ("None.", "", "S0-QUESTIONS-EMPTY"),
    ("The product counts things", "`core/counter.py` counts things", "S0-CODE-STRUCTURE"),
    ("The product counts things", "count(thing: str) -> int counts things", "S0-CODE-STRUCTURE"),
])
def test_each_rule_of_form_is_found(tmp_path: Path, old: str, new: str, code: str) -> None:
    assert old in FRAME
    assert _codes(tmp_path, FRAME.replace(old, new)) == [code]


def test_open_questions_carry_their_ids(tmp_path: Path) -> None:
    text = FRAME.replace("None.", "- OQ-01 What does the owner count?\n- OQ-01 And how often?")
    assert _codes(tmp_path, text) == ["S0-QUESTION-DUPLICATE"]
    assert _codes(tmp_path, FRAME.replace("None.", "### OQ-01 — What does the owner count?\n\nNobody said.")) == []


def test_the_round_report_is_open_until_a_round_closes_the_frame(tmp_path: Path) -> None:
    (tmp_path / "00_product.md").write_text(FRAME, encoding="utf-8")
    report = design_state0.round_report(tmp_path)
    assert report["schema_version"] == design_state0.ROUND_SCHEMA
    assert report["closed"] is False and report["findings"] == []


def test_the_command_answers_not_ready_with_one(tmp_path: Path) -> None:
    assert design_state0.main([str(tmp_path), "--json"]) == 1
    (tmp_path / "00_product.md").write_text(FRAME, encoding="utf-8")
    assert design_state0.main([str(tmp_path), "--json"]) == 0
