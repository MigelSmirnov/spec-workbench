from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import design_kernel_shadow
from assembly_workbench import inspect_check
from kernel_workbench import adapter, graphs, service, shadow
from kernel_workbench.model import KernelWorkbenchError, check_result, compare, tree_digest

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "examples" / "cabinet-backend"
FAST = ("language", "identity", "closure_gaps")


def _kernel() -> Path | None:
    try:
        return service.find_kernel_root()
    except KernelWorkbenchError:
        return None


needs_kernel = pytest.mark.skipif(_kernel() is None, reason="no Execution Kernel checkout (private repository)")


def _result(name: str, **changes: object) -> dict[str, object]:
    return {"check": name, "snapshot": "s", "tools": "t", "outcome": "reported", "ready": True, "errors": 0,
            "warnings": 0, "report_sha256": "a", **changes}


def _answer(**changes: object) -> dict[str, object]:
    return {"status": "succeeded", "flow_version_id": "v", "composed_version_id": "v",
            "results": {"language": _result("language"), "notes": _result("notes")}, **changes}


def _codes(answer: dict[str, object]) -> list[str]:
    direct = {"language": _result("language"), "notes": _result("notes")}
    return [item["code"] for item in compare(direct, answer, snapshot="s", tools="t")]


def test_equal_results_agree() -> None:
    assert _codes(_answer()) == []


@pytest.mark.parametrize(("answer", "code"), [
    (_answer(status="failed"), "kernel_run_not_succeeded"),
    (_answer(flow_version_id="older"), "flow_version_mismatch"),
    (_answer(flow_version_id=None, composed_version_id=None), "flow_version_mismatch"),
    (_answer(results={"language": _result("language")}), "missing_result"),
    (_answer(results={"language": _result("language"), "notes": {"ready": True}}), "malformed_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", snapshot="old")}), "stale_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", tools="old")}), "stale_result"),
    (_answer(results={"language": _result("language"), "notes": _result("notes", report_sha256="b")}),
     "result_differs"),
    (_answer(results={**_answer()["results"], "flows": _result("flows")}), "unexpected_result"),
])
def test_anything_short_of_the_full_bound_result_differs(answer: dict[str, object], code: str) -> None:
    assert _codes(answer) == [code]


def test_a_check_that_cannot_run_is_not_a_clean_result(tmp_path: Path) -> None:
    result = check_result(tmp_path / "absent", "language", factory_root=None, snapshot="s", tools="t")
    assert result["outcome"] == "error" and result["ready"] is False


def test_the_digest_follows_names_and_bytes(tmp_path: Path) -> None:
    (tmp_path / "a").write_text("1")
    first = tree_digest(tmp_path)
    (tmp_path / "a").write_text("2")
    second = tree_digest(tmp_path)
    (tmp_path / "a").rename(tmp_path / "b")
    assert len({first, second, tree_digest(tmp_path)}) == 3


def test_an_explicit_kernel_root_is_never_replaced_by_the_sibling(tmp_path: Path) -> None:
    with pytest.raises(KernelWorkbenchError, match="No Execution Kernel checkout"):
        shadow(CASE, checks=FAST, kernel_root=tmp_path)
    assert design_kernel_shadow.main(["--case", str(CASE), "--kernel-root", str(tmp_path)]) == 2


@needs_kernel
def test_the_graph_reproduces_ready_and_blocked_checks(tmp_path: Path) -> None:
    case = tmp_path / "cabinet-backend"
    shutil.copytree(CASE, case)
    before = tree_digest(case)
    report = shadow(case, checks=FAST)
    assert report["agree"] is True and report["differences"] == []
    assert report["authority"] == "direct" and report["complete"] is False
    ready = {item["check"]: item["ready"] for item in report["checks"]}
    assert ready == {name: inspect_check(case, name)["check"]["ready"] for name in FAST}
    assert ready["language"] is True and ready["closure_gaps"] is False and report["ready"] is False
    assert tree_digest(case) == before


@needs_kernel
def test_a_request_for_another_snapshot_yields_no_result() -> None:
    request = {"graph": "assembly", "case": str(CASE), "checks": ["language"], "snapshot": "0" * 64,
               "tools": tree_digest(ROOT / "tools", "*.py"), "factory_root": None,
               "kernel_package": str(_kernel() / "projects/cabinet_kernel")}
    proc = subprocess.run([sys.executable, "-m", "kernel_workbench.worker"], input=json.dumps(request), text=True,
                          capture_output=True, env={**os.environ, "PYTHONPATH": str(ROOT / "tools"),
                                                    "PYTHONDONTWRITEBYTECODE": "1"})
    assert proc.returncode == 0, proc.stderr
    answer = json.loads(proc.stdout)
    assert answer["status"] == "failed" and answer["results"] == {}


OPERATION = {"argv": [], "schema_version": "x.v1", "exit_codes": {"0": True, "1": False},
             "ready_when": {"summary.ok": True}, "action": "do", "action_on_findings": "fix"}
REPORT = {"schema_version": "x.v1", "summary": {"ok": False}, "findings": [{"code": "a", "severity": "block"}]}


def _operate(tmp_path: Path, source: str, timeout_s: float = 20) -> dict[str, object]:
    script = tmp_path / "tool.py"
    script.write_text("import json, sys, time\n" + source)
    return adapter.run_operation(tmp_path, "op", {**OPERATION, "argv": [str(script), "{case}"]}, factory_root=None,
                                 snapshot="s", tools="t", timeout_s=timeout_s)


def _printing(report: object, code: int) -> str:
    return f"print(json.dumps({report!r}))\nsys.exit({code})"


def test_a_not_ready_verdict_is_delivered_with_its_codes(tmp_path: Path) -> None:
    result = _operate(tmp_path, _printing(REPORT, 1))
    assert (result["outcome"], result["ready"], result["errors"], result["codes"]) == ("reported", False, 1, {"a": 1})


@pytest.mark.parametrize(("source", "code"), [
    ("raise RuntimeError('crash')", "no_report"),
    ("time.sleep(30)", "timeout"),
    (_printing({**REPORT, "schema_version": "x.v2"}, 1), "unexpected_report"),
    (_printing({**REPORT, "summary": {}}, 1), "unexpected_report"),
    (_printing([], 0), "unexpected_report"),
    (_printing(REPORT, 0), "exit_contradicts_report"),
    (_printing({**REPORT, "summary": {"ok": True}}, 1), "exit_contradicts_report"),
    (_printing(REPORT, 3), "exit_contradicts_report"),
])
def test_a_command_that_failed_is_never_a_verdict(tmp_path: Path, source: str, code: str) -> None:
    result = _operate(tmp_path, source, timeout_s=1 if "sleep" in source else 20)
    assert (result["outcome"], result["ready"], result["codes"]) == ("error", False, {code: 1})


def _steps(**changes: dict[str, object]) -> dict[str, dict[str, object]]:
    return {name: _result(name, codes={}, **changes.get(name, {})) for name in graphs.NOTES_ORDER}


@pytest.mark.parametrize(("changes", "step", "action"), [
    ({}, "", "none"),
    ({"projection_verify": {"ready": False}, "notes_propagated": {"ready": False}},
     "projection_verify", "projection.apply"),
    ({"projection_verify": {"ready": False, "errors": 2}}, "projection_verify", "close_blocking_phases"),
    ({"notes_gate": {"ready": False, "errors": 1}, "notes_propagated": {"ready": False}},
     "notes_gate", "author_notes"),
    ({"notes_propagated": {"ready": False}}, "notes_propagated", "notes.propagate"),
    ({"notes_propagated": {"ready": False, "errors": 1}}, "notes_propagated", "resolve_propagation_findings"),
    ({"notes_gate": {"ready": False, "outcome": "error"}}, "notes_gate", "repair_tool_run"),
])
def test_the_decision_names_the_first_open_step(changes: dict, step: str, action: str) -> None:
    decision = graphs.GRAPHS["notes"].decide(_steps(**changes), snapshot="s", tools="t")
    assert (decision["step"], decision["action"], decision["ready"]) == (step, action, not step)


def test_the_described_commands_answer_as_their_functions() -> None:
    graph = graphs.GRAPHS["notes"]
    described = {name for key in ("notes", *graphs.GRAPHS["notes"].scenarios.values(), "design", "tests", "claims") for name in graphs.GRAPHS[key].nodes}
    assert described == set(adapter.load_operations())
    for name in graph.nodes:
        bound = {"factory_root": None, "snapshot": "s", "tools": "t"}
        served = graph.served(CASE, name, **bound)
        assert served["outcome"] == "reported" and served == graph.direct(CASE, name, **bound)


def test_a_description_with_another_field_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "operations.json"
    path.write_text(json.dumps({"op": {**OPERATION, "argv": ["tools/design_notes.py", "{case}"], "shell": True}}))
    with pytest.raises(KernelWorkbenchError, match="described by exactly"):
        adapter.load_operations(path)


def test_the_notes_graph_is_not_run_in_part() -> None:
    with pytest.raises(KernelWorkbenchError, match="not run in part"):
        shadow(CASE, graph="notes", checks=["notes_gate"])


@needs_kernel
def test_the_notes_graph_names_the_next_action() -> None:
    report = shadow(CASE, graph="notes")
    assert report["agree"] is True and report["complete"] is True and report["ready"] is False
    assert (report["next"]["step"], report["next"]["action"]) == ("projection_verify", "close_blocking_phases")


@pytest.mark.parametrize("changes, step, action", [
    ({}, "", "none"),
    ({"state0_frame": {"ready": False, "errors": 2}}, "state0_frame", "author_product_frame"),
    ({"state0_round": {"ready": False}}, "state0_round", "questions.ask"),
    ({"state0_round": {"ready": False, "errors": 1}}, "state0_round", "dispose_topics"),
    ({"state0_frame": {"ready": False, "errors": 1}, "state0_round": {"ready": False}},
     "state0_frame", "author_product_frame"),
])
def test_the_state0_decision_names_the_first_open_step(changes: dict, step: str, action: str) -> None:
    results = {name: {"ready": True, "errors": 0, "outcome": "reported", "codes": {}, **changes.get(name, {})}
               for name in graphs.STATE0_ORDER}
    decision = graphs.GRAPHS["state0"].decide(results, snapshot="s", tools="t")
    assert (decision["step"], decision["action"], decision["ready"]) == (step, action, not step)


MODEL = "# State 1\n\n## Model M01 — Room\n\nA room of a project.\n"
DECISION = ("# State 2\n\n## Accepted decision A01 — One room\n\n### Normative rules\n\n1. A room has one name.\n\n"
            "### Formal invariants\n\n- A01-1: a room has exactly one name.\n\n### Required tests\n\n"
            "1. A second name is refused. Shows {shown}.\n")


@pytest.mark.parametrize("state, name, text, code", [
    (1, "01_models.md", None, "STATE-MISSING"),
    (2, "02_rules.md", None, "STATE-MISSING"),
    (2, "02_rules.md", DECISION.format(shown="nothing"), "STATE-"),
])
def test_a_state_not_in_its_form_is_named_before_its_research_and_rounds(tmp_path, state, name, text, code) -> None:
    (tmp_path / "00_product.md").write_text("# Product\n", encoding="utf-8")
    if text:
        (tmp_path / name).write_text(text, encoding="utf-8")
    graph = graphs.GRAPHS[f"state{state}"]
    bound = {"factory_root": None, "snapshot": "s", "tools": "t"}
    results = {step: graph.direct(tmp_path, step, **bound) for step in graph.nodes}
    assert results[f"state{state}_form"] == graph.served(tmp_path, f"state{state}_form", **bound)
    assert any(found.startswith(code) for found in results[f"state{state}_form"]["codes"])
    decision = graph.decide(results, snapshot="s", tools="t")
    assert (decision["step"], decision["action"]) == (f"state{state}_form", "author_state")


def test_the_state0_commands_answer_as_their_functions(tmp_path: Path) -> None:
    (tmp_path / "00_product.md").write_text("# Product\n", encoding="utf-8")
    (tmp_path / "research_sources.json").write_text(json.dumps({
        "schema_version": "spec_workbench_research_sources.v1", "sources": [], "none": "a test"}), encoding="utf-8")
    graph = graphs.GRAPHS["state0"]
    for name in graph.nodes:
        bound = {"factory_root": None, "snapshot": "s", "tools": "t"}
        served = graph.served(tmp_path, name, **bound)
        assert served["outcome"] == "reported" and served == graph.direct(tmp_path, name, **bound)
        # a case that says it has no sources owes neither their place nor a research
        assert served["ready"] is (name in ("state0_sources", "state0_research"))
