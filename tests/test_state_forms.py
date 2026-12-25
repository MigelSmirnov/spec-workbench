"""The form of States 0-5: the examples pass the gates, and a text the tools do not see is said to be so."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import authoring
import design_authoring_next as sequencer
import state_forms

FILES = {0: "00_product.md", **{state: form["file"] for state, form in state_forms.FORMS.items()}}
PHASES = ["state0_product_frame", "state2_rules_decisions", "state3_module_responsibilities", "state4_reviewed_flows",
          "state5_public_module_operations"]
PROSE = "# Расчёт\n\n## Итоги\n\nНалог считается от общей базы.\n"


def _case(root: Path, upto: int) -> Path:
    """The example product, authored up to a state."""
    case = root / "tools"
    case.mkdir()
    for state in range(upto + 1):
        shutil.copy(state_forms.EXAMPLES / f"state{state}.md", case / FILES[state])
    if upto >= 3:
        (case / "30_trace.json").write_text(json.dumps({
            "schema_version": sequencer.design_trace.TRACE_SCHEMA, "decisions": {"A1": {"primary_owner": "module:loans"}}}))
    return case


@pytest.mark.parametrize("upto", range(5))
def test_an_example_passes_its_gate_and_the_next_state_is_named(tmp_path, upto):
    step = sequencer.next_step(_case(tmp_path, upto))
    assert (step["phase"], step["blocked"], step["findings"]) == (PHASES[upto], False, [])


def test_the_last_example_passes_too(tmp_path):
    case = _case(tmp_path, 5)
    assert sequencer.design_stage5.lint(case)["summary"]["errors"] == 0
    assert all(state_forms.check(case, state) == [] for state in state_forms.FORMS)


@pytest.mark.parametrize("state", state_forms.FORMS)
@pytest.mark.parametrize("title", ["", "# State {state} — Shop\n\n"])
def test_a_text_the_tools_do_not_see_blocks_its_state(tmp_path, state, title):
    case = _case(tmp_path, state - 1)
    (case / FILES[state]).write_text(title.format(state=state) + PROSE, encoding="utf-8")
    step = sequencer.next_step(case)
    assert step["blocked"] and sequencer._phase(sequencer.load_sequence(), step["phase"])["semantic_state"] == state
    assert "STATE-NO-ITEM" in [item["code"] for item in step["findings"]] and step["question_round"] is None


@pytest.mark.parametrize(("state", "heading"), [
    (1, "## Model Shelf"), (1, "## M02 — Shelf"), (2, "## A2 — Shelves"), (3, "## return_desk"),
    (3, "## `module:shelf`"), (4, "## flow:return_tool"), (5, "## `public_op:return_tool`")])
def test_one_item_that_is_not_read_blocks_beside_those_that_are(tmp_path, state, heading):
    case = _case(tmp_path, state)
    path = case / FILES[state]
    path.write_text(path.read_text(encoding="utf-8") + f"\n{heading}\n\nText.\n", encoding="utf-8")
    assert [item["code"] for item in state_forms.check(case, state)] == ["STATE-ITEM-UNREAD"]
    step = sequencer.next_step(case)
    assert step["blocked"] and step["findings"][0]["code"] == "STATE-ITEM-UNREAD"


def test_an_assembled_case_is_not_sent_back_for_a_heading(tmp_path):
    case = _case(tmp_path, 1)
    (case / "global_spec.json").write_text("{}")
    path = case / FILES[1]
    path.write_text(path.read_text(encoding="utf-8") + "\n## Model repair rule\n\nText.\n", encoding="utf-8")
    assert sequencer.next_step(case)["phase"] == "state2_rules_decisions"


def test_a_frame_that_mentions_state_1_is_still_at_state_0(tmp_path):
    case = _case(tmp_path, 0)
    path = case / FILES[0]
    path.write_text(path.read_text(encoding="utf-8").replace("who holds what.", "who holds what (carried to State 1)."))
    assert sequencer.next_step(case)["phase"] == "state0_product_frame"


@pytest.mark.parametrize(("rounds", "says", "asks"), [
    ({"closed": False}, "asked by its question round", True),
    ({"closed": True}, "The owner accepts it", False),
    ({"closed": False, "awaiting_disposition": {"00_product.md": ["T1"]}}, "left topics to the author", False)])
def test_state_0_names_the_round_the_topics_and_the_owner_in_turn(tmp_path, monkeypatch, rounds, says, asks):
    from questions_workbench import service
    monkeypatch.setattr(service, "status", lambda case, state: rounds)
    step = sequencer.next_step(_case(tmp_path, 0))
    assert says in step["reason"] and bool(step["question_round"]) is asks


def test_the_printed_answer_carries_the_form_the_limits_and_the_findings(tmp_path, capsys):
    case = _case(tmp_path, 2)
    (case / FILES[3]).write_text("# State 3 — Shop\n\n" + PROSE, encoding="utf-8")
    authoring._print_next({"project": {"title": "T", "id": "t", "canonical_ref": "r", "path": "p"},
                           "authoring": sequencer.next_step(case)})
    printed = capsys.readouterr().out
    assert "Finding: 30_modules.md:1: STATE-NO-ITEM" in printed and "  | ## `loans`" in printed
    assert "Not here: the steps of a flow — State 4" in printed and "Round:" not in printed


def test_an_earlier_state_whose_round_is_open_is_named_and_does_not_stop_the_work(tmp_path):
    step = sequencer.next_step(_case(tmp_path, 1))
    assert step["phase"] == "state2_rules_decisions" and step["rounds_owed"] == [0, 1] and not step["blocked"]


def test_state_0_says_how_state_1_is_started(tmp_path):
    step = sequencer.next_step(_case(tmp_path, 0))
    assert "01_models.md" in step["then"] and "rounds_owed" not in step


def test_an_open_question_of_the_example_frame_can_be_named_later(tmp_path):
    case = _case(tmp_path, 1)
    path = case / FILES[1]
    path.write_text(path.read_text(encoding="utf-8").replace("None.", "OQ-01 may add a fact."), encoding="utf-8")
    assert sequencer.next_step(case)["phase"] == "state2_rules_decisions"


@pytest.mark.parametrize("state", range(6))
def test_draft_follows_the_checked_example_without_its_product_facts(state):
    form = state_forms.example(state)
    prefix = "### " if state else "## "
    def sections(text):
        return [line for line in text.splitlines() if line.startswith(prefix)]

    assert sections(form["draft"]) == sections(form["text"])
    assert "neighbour" not in form["draft"]
    if state:
        assert state_forms.FORMS[state]["item"] in form["draft"]
    else:
        assert "| Action | Actor | Observable output | Failure |" in form["draft"]
    if state < 3:
        entry = json.loads(state_forms._MAP.read_text(encoding="utf-8"))["states"][str(state)]
        for item in entry["items"]:
            assert form["draft"].count(f"> {item['id']} {item['question']}") == 1


def test_model_draft_reaches_author_before_first_model(tmp_path, capsys):
    step = sequencer.next_step(_case(tmp_path, 0))
    assert "S1-04" in step["then_form"]["draft"]
    sequencer.print_drafts(step)
    printed = capsys.readouterr().out
    assert "Only after owner acceptance" in printed and "S1-13" in printed
    assert state_forms.example(6) is None and state_forms.example(7) is None
