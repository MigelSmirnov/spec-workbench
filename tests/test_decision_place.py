"""A decision the orchestrator took is written in only as far as it belongs to States 0-2 (tools/decision_place.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import decision_answer
import decision_place as place
import design_authoring_next as sequencer
import source_ledger as ledger
import state2_delegation
import state01_revision
from questions_workbench import service
from test_source_ledger import FRAME, MODELS, RULES, _case, _due

DECISION = ("# Taken\n\n### OD-01 — After a restore\n\nNothing is sent before the comparison ends. "
            "A found loan is recorded as confirmed.\n")
PROMISE, STEP = "Nothing is sent before the comparison ends.", "A found loan is recorded as confirmed."
PLACED = [(PROMISE, "here"), (STEP, "later", 4, PROMISE)]


class Placer:
    name = "fake"

    def __init__(self, *answers: list) -> None:
        self.answers = list(answers)

    def complete(self, instruction: str, text: str) -> tuple[str, dict]:
        answer = self.answers.pop(0)
        return answer if isinstance(answer, str) else json.dumps({"statements": [
            dict(zip(("statement", "place", "state", "kept_by"), row)) for row in answer]}), {}


@pytest.fixture
def case(tmp_path: Path) -> Path:
    return _case(tmp_path, {"taken.md": (DECISION, {"authority": "delegated"})}, **{"00_frame": FRAME, "01_models": MODELS, "02_rules": RULES})


def test_nothing_goes_on_before_the_decision_is_placed(case: Path) -> None:
    for state in ledger.STATES:  # said at the first state, so before any revision
        assert ledger.status(case, state)["findings"][0]["code"] == "SOURCE-UNPLACED"
    assert ledger.owed(case, 2) == []
    with pytest.raises(ledger.LedgerError, match="place"):
        ledger.check(case, 2, Placer())
    with pytest.raises(ledger.LedgerError, match="place"):
        state01_revision.issue(case, ["OD-01"], state=2)


def test_the_promise_is_written_and_the_step_is_carried(case: Path) -> None:
    done = ledger.place(case, Placer(PLACED))
    assert done["failed"] == [] and done["placed"]["taken:OD-01"] == {"here": 1, "later": 1, "background": 0, "unplaced": 0}
    assert _due(case, 2) == ["unchecked 1"]
    (due,) = ledger.owed(case, 2)
    assert PROMISE in due["text"] and STEP not in due["text"]
    ticket = state01_revision.issue(case, ["OD-01"], state=2)
    assert STEP not in json.dumps(ticket) and PROMISE in ticket["decisions"]["OD-01"]["text"]
    (carried,) = service.carried_items(case, to=4)
    assert (carried["topic"], carried["what"], carried["keeps"]) == ("taken:OD-01", STEP, [PROMISE])
    assert service.carried_items(case, to=5) == []
    phase = next(item for item in sequencer.load_sequence()["phases"] if item.get("semantic_state") == 4)
    assert STEP in json.dumps(sequencer._carried_dispositions(case, phase))


def test_the_worker_of_a_delegated_state_is_not_shown_the_step(case: Path) -> None:
    (case / "02_rules.md").unlink()
    ledger.place(case, Placer(PLACED))
    shown = json.dumps(state2_delegation.issue(case))
    assert STEP not in shown and PROMISE in shown and "not the owner's words" in shown


def test_the_check_looks_only_for_the_promise(case: Path) -> None:
    ledger.place(case, Placer(PLACED))
    (case / "02_rules.md").write_text(RULES + f"\n{PROMISE}\n")
    asked: list[str] = []

    class Checker:
        name = "fake"

        def complete(self, instruction: str, text: str) -> tuple[str, dict]:
            asked.append(text.split("=== THE DECISION")[1])
            return json.dumps({"statements": [{"statement": PROMISE, "verdict": "carried", "quote": PROMISE}]}), {}

    ledger.check(case, 2, Checker())
    assert len(asked) == 1 and STEP not in asked[0]
    assert ledger.status(case, 2)["ready"]


@pytest.mark.parametrize("rows, why", [
    ([(PROMISE, "here")], "passes it over"),
    ([(PROMISE, "here"), (STEP, "later", 2, PROMISE)], "no later state"),
    ([(PROMISE, "here"), (STEP, "later", 4, "A promise nobody made.")], "quoted from nowhere"),
])
def test_what_is_not_placed_is_asked_once_more_and_stops(case: Path, rows: list, why: str) -> None:
    model = Placer(rows, rows)
    ledger.place(case, model)
    assert model.answers == [] and why in ledger.status(case, 2)["findings"][0]["message"]


def test_an_unreadable_answer_is_asked_again_and_a_second_one_is_named(case: Path) -> None:
    assert ledger.place(case, Placer("no", "no"))["failed"][0].startswith("taken:OD-01")
    assert ledger.place(case, Placer("no", PLACED))["failed"] == []


def test_a_changed_decision_is_placed_again_and_a_replaced_one_is_not(case: Path) -> None:
    ledger.place(case, Placer(PLACED))
    path = case / "sources" / "taken.md"
    path.write_text(DECISION.replace("confirmed", "open"))
    assert "changed" in ledger.status(case, 2)["findings"][0]["message"]
    ledger.settle(case, "taken:OD-01", {"fate": "replaced", "at": ["R0-1"]})
    assert ledger.status(case, 2)["ready"] and service.carried_items(case) == []


def test_a_decision_that_is_all_steps_is_a_later_states(case: Path) -> None:
    (case / "02_rules.md").write_text(RULES + f"\n{PROMISE}\n")
    ledger.place(case, Placer([(PROMISE, "background"), (STEP, "later", 4, PROMISE)]))
    assert ledger.status(case, 2)["ready"] and ledger.owed(case, 2) == []
    assert service.carried_items(case, to=4)


def test_a_delegated_decision_answers_a_question(case: Path) -> None:
    assert decision_answer.record(case, {"OQ-1": "When?"}, "OQ-1", ["OD-01"])[0]["id"] == "OD-01"
