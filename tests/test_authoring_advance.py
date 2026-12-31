"""`authoring.py local PROJECT advance`: the steps a tool may take, and where it stops."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import authoring_advance
import design_authoring_next as sequencer
from kernel_workbench import graphs, service
from kernel_workbench.model import KernelWorkbenchError
from notes_workbench import scenarios
from test_notes_propagation import SIBLING, V1, V2, _assembled_notes, _commit, _committed_case


def _named(*operations: str | None):
    answers = [{"phase": "state7_notes", "graph": "notes", "blocked": True, "action": {"operation": name} if name else None}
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


# --- steps a model answers ------------------------------------------------------


class Model:
    name = "fake"


def _step(operation: str, state: int | None = None) -> dict:
    return {"phase": "state7_notes", "graph": "notes" if state is None else f"state{state}", "blocked": True,
            "summary": {} if state is None else {"state": state},
            "action": {"operation": operation}}


@pytest.fixture
def asked(monkeypatch):
    calls: list[tuple] = []
    monkeypatch.setattr(authoring_advance, "_ask_model", lambda case, step, provider, factory: calls.append(
        (step["action"]["operation"], step["summary"].get("state"))) or {})
    return calls


@pytest.mark.parametrize("operation", sorted(sequencer.MODEL_STEPS))
def test_no_model_is_asked_unless_the_author_says_so(asked, tmp_path, operation):
    report = authoring_advance.advance(tmp_path, following=lambda: _step(operation))
    assert not asked and "--rounds" in report["stopped"]


def test_a_round_is_asked_once_for_a_state_and_then_left_open(asked, tmp_path):
    answers = [_step("questions.ask", 2), _step("questions.ask", 5), _step("questions.ask", 5)]
    report = authoring_advance.advance(tmp_path, following=lambda: answers.pop(0), provider=Model())
    assert asked == [("questions.ask", 2), ("questions.ask", 5)]
    assert "same run" in report["stopped"] and report["next"]["summary"]["state"] == 5
    assert [item["provider"] for item in report["performed"]] == ["fake", "fake"]


@pytest.mark.parametrize("operation", ["notes.confirm", None])
def test_the_owner_and_the_author_are_never_answered_for(asked, done, tmp_path, operation):
    report = authoring_advance.advance(tmp_path, following=lambda: _step(operation), provider=Model())
    assert not asked and not done and report["stopped"] == "a person decides this step"


def test_a_model_that_fails_stops_the_run_and_names_what_was_done(done, tmp_path, monkeypatch):
    def fails(*args):
        raise RuntimeError("codex exec failed (1)")
    monkeypatch.setattr(authoring_advance, "_ask_model", fails)
    answers = [_step("notes.propagate"), _step("questions.ask", 7)]
    with pytest.raises(authoring_advance.AdvanceError, match=r"codex exec failed.*written before it: notes.propagate"):
        authoring_advance.advance(tmp_path, engine="direct", following=lambda: answers.pop(0), provider=Model())


NOT_DATA = {"verdict": "not_data", "confirmed_at": None}


@pytest.mark.parametrize(("judgements", "operation"), [
    (["missing", "missing"], "notes.judge"),
    (["missing", NOT_DATA], "notes.judge"),
    ([NOT_DATA], "notes.confirm"),
    (["missing", None], None),  # a certain finding: the author changes the text first
    (["missing", {"verdict": "data", "confirmed_at": None}], None),
    ([], None),
])
def test_whose_step_a_blocked_notes_gate_is(judgements, operation, tmp_path):
    findings = [{"severity": "block", "code": "x", **({} if j is None else {"judgement": j})} for j in judgements]
    notes = {"scenario": scenarios.choose(findings), "findings": findings, "summary": {"blocks": len(findings)}}
    named = sequencer._notes_scenario_step(sequencer.load_sequence(), tmp_path, "examples/demo", notes)
    assert (named["action"]["operation"] if named else None) == operation


def _reopened(tmp_path, monkeypatch):
    import test_design_questions_gates as rounds

    case = rounds._closed_as_one_text(tmp_path)
    monkeypatch.setattr(sequencer, "_promoted_states_step", lambda sequence, project, text: None)
    monkeypatch.setattr(sequencer, "_post_state5_step", rounds._assembly_step)
    monkeypatch.setattr(sequencer, "_late_step", lambda sequence, project, text, previous: previous)
    (case / "30_modules.md").write_text(rounds.MODULES.replace("serves the owner.", "serves the owner only."),
                                        encoding="utf-8")
    return rounds, case


def test_a_round_closes_a_reopened_state_and_the_chain_goes_on(tmp_path, monkeypatch):
    rounds, case = _reopened(tmp_path, monkeypatch)
    report = authoring_advance.advance(case, following=lambda: sequencer.next_step(case), provider=rounds.Provider())
    (one,) = report["performed"]
    assert (one["operation"], one["state"], one["scope"], one["closed"]) == (
        "questions.ask", 3, ["30_modules.md:Module surface"], True)
    assert report["next"]["phase"] == "state8_assembly"


def test_a_contradiction_found_by_the_round_is_left_to_the_author(tmp_path, monkeypatch):
    rounds, case = _reopened(tmp_path, monkeypatch)
    provider = rounds.Provider([rounds._point("owner")], contradictions={
        "owner": ["The surface serves the owner only.", "The store keeps every record."]})
    report = authoring_advance.advance(case, following=lambda: sequencer.next_step(case), provider=provider)
    assert len(report["performed"]) == 1 and report["performed"][0]["closed"] is False
    assert report["next"]["phase"] == "state3_module_responsibilities"
    assert report["next"]["action"].get("operation") is None and report["stopped"] == "a person decides this step"


def test_only_checks_whose_material_is_here_are_the_judges_step(tmp_path, monkeypatch):
    def stop(*judgeable):
        findings = [{"severity": "error", "code": "witness_material_not_checked", "judgeable": j} for j in judgeable]
        monkeypatch.setattr(sequencer.transition, "run_phase", lambda project, phase, sequence: {
            "ready": False, "summary": {}, "findings": findings,
            "results": [{"check": "witness_material", "outcome": "not_checked", "from": "own", "findings": findings}]})
        return sequencer._transition_stop(sequencer.load_sequence(), tmp_path, "c", "state7_notes")["action"]
    assert stop(True, True)["operation"] == "questions.judge_checks"
    assert "operation" not in stop(True, False)


@pytest.mark.parametrize("repair", [False, True])
def test_delegation_stops_even_with_rounds(tmp_path, monkeypatch, repair):
    import state2_delegation as delegation

    case = tmp_path / "examples/presupro"
    case.mkdir(parents=True)
    (case / "00_product.md").write_text("# State 0 — Loans\n")
    (case / "01_models.md").write_text("# State 1 — Models\n\n## Model M01 — Tool\n")
    if repair:
        delegation.submit(case, delegation.issue(case), "# State 2 — Rules\n\n## Accepted decision A1 — Return\n",
                          "first")
    before = {path: path.read_bytes() for path in case.iterdir()}
    monkeypatch.setattr(sequencer.cards, "required", lambda case: False)
    real_lint = sequencer.design_lint.lint_project

    def lint(project, *, state, **options):
        from types import SimpleNamespace
        if state == 1:
            return SimpleNamespace(summary=SimpleNamespace(models=1, errors=0))
        return real_lint(project, state=state, **options)

    monkeypatch.setattr(sequencer.design_lint, "lint_project", lint)
    monkeypatch.setattr(sequencer, "_research_step", lambda *args: None)
    monkeypatch.setattr(sequencer, "_rounds_owed", lambda *args: [])
    monkeypatch.setattr(sequencer.accepted_line, "compare", lambda case: None)
    report = authoring_advance.advance(case, following=lambda: sequencer.next_step(case), provider=object())
    assert report["performed"] == [] and not report["written"]
    assert report["next"]["action"]["operation"] == ("delegate.repair" if repair else "delegate.author")
    assert report["next"]["delegation"] == delegation.issue(case, repair=repair)
    assert before == {path: path.read_bytes() for path in case.iterdir()}
