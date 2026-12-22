"""`authoring.py local PROJECT advance`: the steps a tool may take, and where it stops."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import authoring_advance
import design_authoring_next as sequencer
from kernel_workbench import graphs, service
from kernel_workbench.model import KernelWorkbenchError
from test_notes_propagation import SIBLING, V1, V2, _assembled_notes, _commit, _committed_case


def _named(*operations: str | None):
    answers = [{"phase": "state7_notes", "blocked": True, "action": {"operation": name} if name else None}
               for name in operations]
    return lambda: answers.pop(0)


@pytest.fixture
def done(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(authoring_advance, "_perform", lambda case, operation: calls.append(operation) or {})
    return calls


def _graph(monkeypatch, action: str, agree: bool = True) -> None:
    monkeypatch.setattr(service, "shadow", lambda case, **kwargs: {
        "agree": agree, "next": {"action": action}, "run": {"run_id": "r", "flow_version_id": "v"}})


def test_it_performs_what_is_named_and_stops_at_the_first_other_step(done, tmp_path):
    report = authoring_advance.advance(tmp_path, engine="direct",
                                       following=_named("projection.apply", "notes.propagate", None))
    assert done == ["projection.apply", "notes.propagate"]
    assert report["next"]["action"] is None and report["written"] is True


@pytest.mark.parametrize("operation", ["resolve_propagation_findings", "questions.ask", "export"])
def test_an_operation_that_is_not_performable_is_left_to_the_author(done, tmp_path, operation):
    report = authoring_advance.advance(tmp_path, following=_named(operation))
    assert not done and report["next"]["action"]["operation"] == operation and report["written"] is False


def test_a_step_that_did_not_help_is_not_repeated(done, tmp_path):
    with pytest.raises(authoring_advance.AdvanceError, match="named again"):
        authoring_advance.advance(tmp_path, engine="direct", following=_named("notes.propagate", "notes.propagate"))
    assert done == ["notes.propagate"]


def test_the_kernel_confirms_each_step(done, tmp_path, monkeypatch):
    _graph(monkeypatch, "notes.propagate")
    report = authoring_advance.advance(tmp_path, following=_named("notes.propagate", None))
    assert report["performed"][0]["engine"] == "kernel" and report["performed"][0]["run_id"] == "r"


@pytest.mark.parametrize(("action", "agree"), [("author_notes", True), ("notes.propagate", False)])
def test_nothing_is_written_when_the_kernel_answers_otherwise(done, tmp_path, monkeypatch, action, agree):
    _graph(monkeypatch, action, agree)
    with pytest.raises(authoring_advance.AdvanceError, match="written before it: nothing"):
        authoring_advance.advance(tmp_path, following=_named("notes.propagate"))
    assert not done


def test_without_a_kernel_the_direct_rule_decides_and_the_report_says_so(done, tmp_path, monkeypatch):
    def absent(case, **kwargs):
        raise KernelWorkbenchError("No Execution Kernel checkout")
    monkeypatch.setattr(service, "shadow", absent)
    report = authoring_advance.advance(tmp_path, following=_named("notes.propagate", None))
    assert report["performed"][0]["engine"] == "direct" and "No Execution" in report["performed"][0]["why"]
    with pytest.raises(authoring_advance.AdvanceError, match="did not answer"):
        authoring_advance.advance(tmp_path, engine="kernel", following=_named("notes.propagate"))


def _direct(monkeypatch, **changes: dict[str, object]) -> None:
    notes = graphs.GRAPHS["notes"]
    ready = {"ready": True, "outcome": "reported", "errors": 0, "codes": {}}
    monkeypatch.setitem(graphs.GRAPHS, "notes", graphs.Graph(
        notes.flow, notes.purpose, notes.nodes, lambda case, name, **kwargs: {**ready, **changes.get(name, {})},
        notes.served, notes.snapshot, notes.tools, notes.decide))


@pytest.mark.parametrize(("changes", "operation", "arguments"), [
    ({"projection_verify": {"ready": False}, "notes_propagated": {"ready": False}},
     "projection.apply", ["--apply"]),
    ({"notes_propagated": {"ready": False}}, "notes.propagate", ["--propagate", "--base-ref", "last-sync"]),
    ({"notes_propagated": {"ready": False, "errors": 1}}, "resolve_propagation_findings",
     ["--propagate", "--base-ref", "last-sync", "--check", "--json"]),
])
def test_next_names_the_step_that_brings_the_specification_up(tmp_path, monkeypatch, changes, operation, arguments):
    (tmp_path / "global_spec.json").write_text("{}")
    _direct(monkeypatch, **changes)
    step = sequencer._notes_sync_step(sequencer.load_sequence(), tmp_path, "examples/demo")
    assert step["phase"] == "state7_notes" and step["blocked"] is True and step["question_round"] is None
    assert step["action"]["operation"] == operation and step["action"]["args"] == ["examples/demo", *arguments]


@pytest.mark.parametrize("changes", [
    {}, {"projection_verify": {"ready": False, "errors": 1}}, {"projection_verify": {"ready": False, "outcome": "error"}}])
def test_next_keeps_its_answer_when_no_such_step_is_open(tmp_path, monkeypatch, changes):
    assert sequencer._notes_sync_step(sequencer.load_sequence(), tmp_path, "c") is None  # nothing assembled yet
    (tmp_path / "global_spec.json").write_text("{}")
    _direct(monkeypatch, **changes)
    assert sequencer._notes_sync_step(sequencer.load_sequence(), tmp_path, "c") is None


@pytest.mark.parametrize("foreign", [False, True])
def test_several_changed_notes_of_one_key_are_replaced_whole_unless_a_foreign_note_is_lost(
        tmp_path, monkeypatch, foreign):
    from notes_workbench import gate, propagation

    monkeypatch.setattr(gate, "handoff", lambda project: {"ready": True})
    case = _committed_case(tmp_path)
    (case / "80_notes.md").write_text(V1 + "\n" + SIBLING + "\n", encoding="utf-8")
    propagation.propagate(case)
    if foreign:
        spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
        spec["notes"].append("Other.method: [BEHAVIOR] MUST remain untouched.")
        (case / "global_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    _commit(tmp_path, "synced")
    rewritten = [V2, SIBLING.replace("an attempt", "one attempt")]
    (case / "80_notes.md").write_text("\n".join(rewritten) + "\n", encoding="utf-8")
    _commit(tmp_path, "both rewritten")

    report = propagation.propagate(case, base_ref="last-sync")
    if foreign:
        assert report["status"] == "blocked" and "Other.method" in _assembled_notes(case)[-1]
    else:
        assert report["mode"] == "replace_all" and len(report["base_ref"]) == 40
        assert _assembled_notes(case) == rewritten
