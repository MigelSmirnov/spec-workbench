"""The scenarios of State 7: which one the notes gate calls for, and the way of a missing input form."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import design_authoring_next as sequencer
from kernel_workbench import adapter, graphs, service
from kernel_workbench.model import KernelWorkbenchError
from notes_authoring import request
from notes_authoring.index import SpecIndex
from notes_workbench import gate, scenarios

SPEC = {
    "models": {"Mode": {"kind": "enum", "values": ["upload", "mapping"]}},
    "contracts": {"read_import": "(mode: Mode, body: bytes | None) -> int"},
    "module_functions": {"imports_": ["read_import"]},
}
DATA, NOT_DATA = {"verdict": "data"}, {"verdict": "not_data", "confirmed_at": None}


def _finding(judgement: object = None, code: str = scenarios.INPUT_FORM_CODE, severity: str = "block") -> dict:
    return {"severity": severity, "code": code, "scope": "read_import", "message": "m",
            **({} if judgement is None else {"judgement": judgement})}


@pytest.mark.parametrize("findings, scenario", [
    ([], "clean"),
    ([_finding(code="r", severity="report")], "clean"),
    ([_finding("missing")], "judge"),
    ([_finding("missing"), _finding(NOT_DATA)], "judge"),
    ([_finding(NOT_DATA)], "confirm"),
    ([_finding(DATA)], "input_form"),
    # the form comes before the notes: they are written again on the new signature
    ([_finding(DATA), _finding(code="invalid_note_shape")], "input_form"),
    # not judged yet: the author's certain work first
    ([_finding("missing"), _finding(code="invalid_note_shape")], "author"),
    ([_finding(DATA, code="data_lint_L3_uncovered_data_signal")], "author"),
])
def test_the_scenario_follows_the_recorded_facts(findings, scenario):
    assert scenarios.choose(findings) == scenario
    assert set(scenarios.SCENARIOS) == set(adapter.load_operations()["notes_gate"]["branch"]["actions"])


@pytest.fixture
def case(tmp_path: Path, monkeypatch) -> Path:
    import spec_projection_workbench

    monkeypatch.setattr(spec_projection_workbench, "projected_spec", lambda project: SPEC)
    monkeypatch.setattr(gate, "_data_lint", lambda project: [_finding(DATA)])
    return tmp_path


def _ask(case: Path, spec: dict = SPEC, **changes: object) -> None:
    request.write(case, "imports_", [{
        "need": "each mode takes its own inputs", "value_kind": "input_form", "route": "state6",
        "candidate_values": ["upload: body", "mapping: none"], "blocked_notes": ["read_import: BEHAVIOR"],
        "absence": {"terms": ["mode"], "namespaces": SpecIndex.build(spec).absence([])["namespaces"]}, **changes}])


def _next(case: Path) -> dict:
    notes = {"scenario": "input_form", "findings": [_finding(DATA)], "summary": {"blocks": 1}}
    return sequencer._notes_scenario_step(sequencer.load_sequence(), case, "examples/demo", notes)


def test_a_missing_form_is_asked_for_and_then_made_in_state_6(case):
    asked = _next(case)
    assert (asked["action"]["operation"], asked["phase"]) == ("request_input_form", "state7_notes")
    assert asked["action"]["args"] == ["examples/demo", "--module", "imports_", "--author-prompt"]
    _ask(case)
    made = _next(case)
    assert (made["action"]["operation"], made["phase"]) == ("make_input_form", "pre_contract_structured_data_closure")
    assert "each mode takes its own inputs" in made["findings"][0]["message"] and made["graph"] == "notes"


@pytest.mark.parametrize("change", [
    {"value_kind": "threshold"}, {"blocked_notes": ["another: BEHAVIOR"]},
    {"spec": {**SPEC, "models": {}}},  # the models changed since, and the finding is still there
])
def test_only_an_open_request_for_this_input_counts(case, change):
    _ask(case, **change)
    assert _next(case)["action"]["operation"] == "request_input_form"


def _gate_result(branch: str) -> dict:
    return {"check": "notes_gate", "outcome": "reported", "ready": branch == "clean", "errors": 1, "codes": {},
            "branch": branch}


@pytest.mark.parametrize("branch, action", [
    ("judge", "notes.judge"), ("confirm", "notes.confirm"), ("author", "author_notes"), ("input_form", "input_form")])
def test_the_graph_answers_by_the_branch(branch, action):
    graph = graphs.GRAPHS["notes"]
    ready = {"ready": True, "outcome": "reported", "errors": 0, "codes": {}}
    results = {"projection_verify": ready, "notes_gate": _gate_result(branch), "notes_propagated": ready}
    decision = graph.decide(results, snapshot="s", tools="t")
    assert decision["action"] == action
    assert set(graph.entered(results)) == ({"input_form"} if branch == "input_form" else set())
    inner = {"step": "input_form_made", "action": "make_input_form"}
    assert graphs.answered(decision, {"input_form": inner}) is (inner if branch == "input_form" else decision)


def test_a_scenario_the_graph_has_no_edge_for_is_no_verdict():
    operation = adapter.load_operations()["notes_gate"]
    report = {"schema_version": operation["schema_version"], "summary": {"handoff_ready": False}, "findings": []}
    for scenario, outcome in (("author", "reported"), ("another", "error"), (None, "error")):
        found = adapter.reduce_report("notes_gate", operation, {**report, "scenario": scenario}, snapshot="s", tools="t")
        assert found["outcome"] == outcome


def _kernel() -> bool:
    try:
        return bool(service.find_kernel_root())
    except KernelWorkbenchError:
        return False


@pytest.mark.skipif(not _kernel(), reason="no Execution Kernel checkout (private repository)")
@pytest.mark.parametrize("branch", ["input_form", "judge", None])
def test_the_kernel_runs_the_scenario_on_its_branch_alone(tmp_path, branch):
    """The real kernel over canned results: which nodes ran is what is asked. None: the gate's command failed."""
    import subprocess
    import sys

    source = """
import sys
from kernel_workbench import graphs, worker
real = graphs.GRAPHS["notes"]
branch = {branch!r}
def served(case, name, **bound):
    found = {{"check": name, "outcome": "reported", "ready": name != "notes_gate", "errors": 0, "codes": {{}}, **bound}}
    if name == "notes_gate":
        found.update({{"branch": branch}} if branch else {{"outcome": "error"}})
    return found
for name in ("notes", "notes_input_form"):
    graph = graphs.GRAPHS[name]
    graphs.GRAPHS[name] = graphs.Graph(graph.flow, graph.purpose, graph.nodes, served, served,
                                       lambda case: "s", lambda: "t", graph.decide, graph.scenarios)
sys.exit(worker.main())
""".format(branch=branch)
    asked = {"graph": "notes", "case": str(tmp_path), "checks": list(graphs.NOTES_ORDER), "snapshot": "s", "tools": "t",
             "factory_root": None, "kernel_package": str(service.find_kernel_root() / "projects/cabinet_kernel")}
    proc = subprocess.run([sys.executable, "-B", "-c", source], input=json.dumps(asked), text=True,
                          capture_output=True, cwd=service.TOOLS_ROOT)
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)
    outside = {*graphs.NOTES_ORDER, "next"}
    inside = {*graphs.INPUT_FORM_ORDER, "input_form_next"} if branch == "input_form" else set()
    assert answer["status"] == "succeeded" and set(answer["results"]) == outside | inside
    assert answer["results"]["next"]["action"] == {"input_form": "input_form", "judge": "notes.judge",
                                                    None: "repair_tool_run"}[branch]
