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
L3 = "data_lint_L3_addressed_enum_correspondence"
DATA, NOT_DATA = {"verdict": "data"}, {"verdict": "not_data"}


def _finding(judgement: object = None, code: str = scenarios.INPUT_FORM_CODE, severity: str = "block") -> dict:
    return {"severity": severity, "code": code, "scope": "read_import", "message": "m",
            **({} if judgement is None else {"judgement": judgement})}


@pytest.mark.parametrize("findings, scenario", [
    ([], "clean"),
    ([_finding(code="r", severity="report")], "clean"),
    ([_finding("missing")], "judge"),
    ([_finding("missing"), _finding(NOT_DATA, severity="report")], "judge"),
    ([_finding(NOT_DATA, severity="report")], "clean"),
    ([_finding(DATA)], "input_form"),
    # the form comes before the notes: they are written again on the new signature
    ([_finding(DATA), _finding(code="invalid_note_shape")], "input_form"),
    # not judged yet: the author's certain work first
    ([_finding("missing"), _finding(code="invalid_note_shape")], "author"),
    ([_finding(DATA, code="data_lint_L3_uncovered_data_signal")], "author"),
    ([_finding({**DATA, "home_kind": "config"}, code=L3)], "author"),
    ([_finding({**DATA, "home_kind": "constant"}, code=L3)], "constant"),
    ([_finding({**DATA, "home_kind": "constant"}, code=L3), _finding({**DATA, "home_kind": "table"}, code=L3)], "table"),
    ([_finding({**DATA, "home_kind": "table"}, code=L3)], "table"),
    ([{**_finding(code=L3), "home_kind": "table"}], "table"),  # certain by its form
    ([_finding({**DATA, "home_kind": "table"}, code=L3), _finding(DATA)], "input_form"),
    ([_finding({**NOT_DATA, "home_kind": "table"}, code=L3, severity="report")], "clean"),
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
    index = SpecIndex.build(spec)
    request.write(case, "imports_", [request.based({
        "need": "each mode takes its own inputs", "value_kind": "input_form", "route": "state6",
        "candidate_values": ["upload: body", "mapping: none"], "blocked_notes": ["read_import: BEHAVIOR"],
        "absence": {"terms": ["mode"], "namespaces": index.absence([])["namespaces"]}, **changes}, index)])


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
    # the signature changed since, and the finding is still there
    {"spec": {**SPEC, "contracts": {"read_import": "(mode: Mode) -> int"}}},
])
def test_only_an_open_request_for_this_input_counts(case, change):
    _ask(case, **change)
    assert _next(case)["action"]["operation"] == "request_input_form"


def test_a_form_made_for_another_callable_leaves_this_request_open(case):
    _ask(case, {**SPEC, "models": {}, "contracts": {**SPEC["contracts"], "other": "() -> int"}})
    assert _next(case)["action"]["operation"] == "make_input_form"


def test_an_input_that_is_a_port_is_split_and_not_formed(case, monkeypatch):
    finding = {**_finding(DATA), "ports": ["body"]}
    monkeypatch.setattr(gate, "_data_lint", lambda project: [finding])
    for ask in (False, True):
        if ask:
            _ask(case)
        assert "read_import takes body, a port" in _next(case)["reason"]


TABLES = {
    **SPEC,
    "models": {**SPEC["models"], "ModeRule": {"kind": "dto", "fields": {"mode": "Mode", "kept": "bool"}}},
    "rules": {"data_provider_backend": {"constants": {"MODE_RULES": {
        "value_type": "record_tuple", "row_model": "ModeRule", "key": ["mode"], "value": []}}}},
}


def test_a_correspondence_becomes_a_table_and_then_its_name_in_the_note(case, monkeypatch):
    import spec_projection_workbench

    finding = {**_finding({**DATA, "home_kind": "table"}, code=L3), "enum": "Mode"}
    monkeypatch.setattr(gate, "_data_lint", lambda project: [finding, finding])
    notes = {"scenario": "table", "findings": [finding], "summary": {"blocks": 1}}

    def step() -> dict:
        return sequencer._notes_scenario_step(sequencer.load_sequence(), case, "examples/demo", notes)

    asked = step()
    assert (asked["action"]["operation"], asked["phase"]) == ("request_table", "state7_notes")
    assert asked["summary"]["scopes"] == ["read_import"] and "tables" not in asked["findings"][0]
    _ask(case, value_kind="mapping")
    made = step()
    assert (made["action"]["operation"], made["phase"]) == ("make_table", "pre_contract_structured_data_closure")
    assert made["action"]["args"] == ["examples/demo", "list"]
    # the table is there, the note still writes the pairs out: not asked for again, named
    monkeypatch.setattr(spec_projection_workbench, "projected_spec", lambda project: TABLES)
    named = step()
    assert (named["action"]["operation"], named["phase"]) == ("name_table", "state7_notes")
    assert named["findings"][0]["tables"] == ["MODE_RULES"] and "MODE_RULES" in named["findings"][0]["message"]


def test_a_table_that_is_there_already_is_shown_before_one_is_asked_for(case, monkeypatch):
    import spec_projection_workbench

    monkeypatch.setattr(spec_projection_workbench, "projected_spec", lambda project: TABLES)
    monkeypatch.setattr(gate, "_data_lint", lambda project: [
        {**_finding({**DATA, "home_kind": "table"}, code=L3), "enum": "Mode"}])
    [found] = scenarios.report(case, "table_requested")["findings"]
    assert found["tables"] == ["MODE_RULES"]


def test_a_module_that_lacks_a_table_and_a_constant_gets_both_and_ends(case, monkeypatch):
    """The author may not hand the module in while anything of it is lacking, and one answer replaces another."""
    import spec_projection_workbench

    def lack(home: str, scope: str) -> dict:
        return {**_finding({**DATA, "home_kind": home}, code=L3), "scope": scope}

    spec = {**SPEC, "contracts": {"a": "() -> int", "b": "() -> int"}, "module_functions": {"imports_": ["a", "b"]}}
    current = {"spec": spec}
    monkeypatch.setattr(spec_projection_workbench, "projected_spec", lambda project: current["spec"])
    findings = [lack("table", "a"), lack("constant", "b")]
    monkeypatch.setattr(gate, "_data_lint", lambda project: findings)

    def step() -> str:
        notes = {"scenario": scenarios.choose(findings, case), "findings": findings, "summary": {"blocks": 2}}
        return sequencer._notes_scenario_step(sequencer.load_sequence(), case, "c", notes)["action"]["operation"]

    def change(value: int) -> None:
        current["spec"] = {**spec, "config": {"value": value}}

    assert step() == "request_table"
    _ask(case, spec, value_kind="mapping", blocked_notes=["a: BEHAVIOR"])
    assert step() == "make_table"
    change(1)  # the table is made
    assert step() == "name_table"
    # the note of b still has no home for its value: the author asks for it, and the answer replaces the first one
    _ask(case, current["spec"], value_kind="threshold", blocked_notes=["b: BEHAVIOR"])
    assert step() == "make_constant"  # and not request_table, which the author could not answer
    change(2)
    assert step() == "request_table"  # nothing is open: the author names both and hands the module in


def _gate_result(branch: str) -> dict:
    return {"check": "notes_gate", "outcome": "reported", "ready": branch == "clean", "errors": 1, "codes": {},
            "branch": branch}


@pytest.mark.parametrize("branch, action", [
    ("judge", "notes.judge"), ("author", "author_notes"),
    ("input_form", "input_form"), ("table", "table"), ("constant", "constant")])
def test_the_graph_answers_by_the_branch(branch, action):
    graph = graphs.GRAPHS["notes"]
    ready = {"ready": True, "outcome": "reported", "errors": 0, "codes": {}}
    results = {"projection_verify": ready, "notes_gate": _gate_result(branch), "notes_propagated": ready}
    decision = graph.decide(results, snapshot="s", tools="t")
    assert decision["action"] == action
    assert set(graph.entered(results)) == ({branch} & set(scenarios.WITH_STEPS))
    inner = {"step": "s", "action": "a"}
    entered = dict.fromkeys(graph.entered(results), inner)
    assert graphs.answered(decision, entered) is (inner if entered else decision)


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
@pytest.mark.parametrize("branch", ["input_form", "table", "constant", "judge", None])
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
for name in ("notes", *graphs.GRAPHS["notes"].scenarios.values()):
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
    inside = {*scenarios.WITH_STEPS[branch].steps, f"{branch}_next"} if branch in scenarios.WITH_STEPS else set()
    assert answer["status"] == "succeeded" and set(answer["results"]) == outside | inside
    assert answer["results"]["next"]["action"] == {"judge": "notes.judge", None: "repair_tool_run"}.get(branch, branch)
