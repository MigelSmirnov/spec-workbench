"""workbench_state of the Workbench MCP gives the whole case beside its phase."""

from __future__ import annotations

import pytest

pytest.importorskip("mcp")

import authoring_pipeline  # noqa: E402
from workbench_mcp import server  # noqa: E402


def test_workbench_state_asks_for_the_diagnosis(monkeypatch: pytest.MonkeyPatch) -> None:
    asked = []

    def project_next(repo_root, project, *, with_diagnosis=False):
        asked.append((project, with_diagnosis))
        return {"authoring": {"phase": "imports_closure", "diagnosis": {"outcome": "open"}}}

    monkeypatch.setattr(authoring_pipeline, "project_next", project_next)
    answer = server.workbench_state("portal-deliverer")
    assert asked == [("portal-deliverer", True)]
    assert answer["authoring"]["diagnosis"] == {"outcome": "open"}


def test_workbench_state_names_the_gateway_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(authoring_pipeline, "project_next", lambda *a, **k: {"authoring": {}})
    answer = server.workbench_state("portal-deliverer")
    assert answer["gateway_commit"]


def test_workbench_state_names_a_workers_task_instead_of_enclosing_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(authoring_pipeline, "project_next", lambda *a, **k: {
        "project": {"path": "examples/demo"},
        "authoring": {"delegation": {"operation": "delegate.author", "revision": 1, "brief": "x" * 500_000}}})
    task = server.workbench_state("demo")["authoring"]["delegation"]
    assert "brief" not in task and task["omitted_characters"] > 500_000
    assert task["get"] == "python tools/state2_delegation.py issue examples/demo"
