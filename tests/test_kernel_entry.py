"""The way a new session starts: one MCP call that names the step and shows that the kernel ran."""
from __future__ import annotations

import asyncio
import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import authoring_pipeline as pipeline
import design_authoring_next
from kernel_workbench import service
from kernel_workbench.model import KernelWorkbenchError

ROOT = Path(__file__).resolve().parents[1]
ANSWER_LIMIT = 20_000  # characters; a client refuses an answer that is too long and the agent is left without a step


def _kernel(path: Path) -> Path:
    path.mkdir(parents=True)
    (path / "origin.json").write_text('{"product": "execution-kernel"}')
    return path


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True,
                   capture_output=True)


@pytest.mark.parametrize("place", ["workbench/.claude/worktrees/x", "elsewhere/deep/down/x"])
def test_the_kernel_beside_the_main_repository_is_found_from_any_worktree(tmp_path, monkeypatch, place):
    monkeypatch.delenv(service.KERNEL_ENV, raising=False)
    kernel, main = _kernel(tmp_path / "execution-kernel"), tmp_path / "workbench"
    main.mkdir()
    _git(main, "init", "-q")
    _git(main, "commit", "-q", "--allow-empty", "-m", "first")
    _git(main, "worktree", "add", "-q", "--detach", str(tmp_path / place))
    monkeypatch.setattr(service, "TOOLS_ROOT", tmp_path / place / "tools")
    assert service.find_kernel_root() == kernel.resolve()
    monkeypatch.setenv(service.KERNEL_ENV, str(tmp_path / "absent"))  # a named root is never replaced
    with pytest.raises(KernelWorkbenchError):
        service.find_kernel_root()


@pytest.fixture
def step(monkeypatch, tmp_path):
    """project_step on a given direct step and a given kernel report."""
    view = SimpleNamespace(id="demo", path="examples/demo", canonical_ref="agent/demo", resolved_ref="origin/agent/demo")
    monkeypatch.setattr(pipeline, "materialized_project",
                        lambda *args: contextlib.nullcontext((view, tmp_path)))
    monkeypatch.setattr(service, "find_kernel_root", lambda explicit=None: tmp_path)
    monkeypatch.setattr(service, "revision", lambda root: {"commit": "c", "dirty": False})

    def ask(direct: dict, following: dict | None = None, *, agree: bool = True) -> dict:
        monkeypatch.setattr(design_authoring_next, "next_step", lambda *args, **kwargs: direct)
        monkeypatch.setattr(service, "shadow", lambda case, **kwargs: {
            "agree": agree, "ready": False, "differences": [] if agree else [{"code": "result_differs"}],
            "run": {"run_id": "r"}, "next": following})
        return pipeline.project_step(tmp_path, "demo")
    return ask


def _direct(phase: str, operation: str | None = None, graph: str | None = "state2", **more) -> dict:
    return {"phase": phase, "graph": graph, "blocked": True, "reason": "why",
            "action": {"tool": "t", "args": [], "command": "c", **({"operation": operation} if operation else {})}, **more}


def test_the_same_operation_or_the_same_state_confirms_the_step(step):
    answer = step(_direct("state2_rules_decisions", "delegate.repair"),
                  {"step": "state2_delegation", "action": "delegate.repair"})
    assert (answer["kernel"]["status"], answer["kernel"]["matched_by"]) == ("confirmed", "operation")
    assert answer["step"]["action"]["command"] is None
    answer = step(_direct("state7_notes", graph="notes"), {"step": "notes_gate", "action": "author_notes"})
    assert (answer["kernel"]["status"], answer["kernel"]["matched_by"]) == ("confirmed", "state")


@pytest.mark.parametrize(("direct", "following"), [
    (_direct("state0_product_frame", "questions.ask"), {"step": "state0_frame", "action": "author_product_frame"}),
    (_direct("state4_reviewed_flows"), {"step": "state0_frame", "action": "author_product_frame"}),
])
def test_equal_reports_with_another_step_name_no_step(step, direct, following):
    with pytest.raises(pipeline.AuthoringPipelineError, match="The kernel stops at state0_frame"):
        step(direct, following)


def test_differing_reports_name_no_step(step):
    with pytest.raises(pipeline.AuthoringPipelineError, match="result_differs"):
        step(_direct("state2_rules_decisions"), {"step": "state2_form", "action": "author_state"}, agree=False)


@pytest.mark.parametrize(("direct", "following", "status"), [
    (_direct("decision_witness_resolution", graph=None), None, "no_graph"),
    (_direct("state7_notes", "questions.ask"), {"step": "", "action": "none"}, "graph_closed"),
    (_direct("state8_assembly"), None, "not_compared"),
    (_direct("imports_closure"), {"step": "notes_gate", "action": "author_notes"}, "not_compared"),
])
def test_a_step_the_kernel_did_not_name_is_not_called_confirmed(step, direct, following, status):
    kernel = step(direct, following)["kernel"]
    assert kernel["status"] == status and kernel["message"]


def test_a_long_task_and_long_findings_do_not_make_the_answer_long(step):
    task = {"operation": "delegate.repair", "revision": 2, "base_sha256": "b", "brief": "x" * 500_000}
    answer = step(_direct("state2_rules_decisions", "delegate.repair", delegation=task,
                          findings=[{"code": str(n)} for n in range(75)]),
                  {"step": "state2_delegation", "action": "delegate.repair"})
    assert len(json.dumps(answer)) < ANSWER_LIMIT
    assert answer["step"]["findings_total"] == 75 and len(answer["step"]["findings"]) == pipeline.STEP_FINDINGS
    brief = answer["step"]["delegation"]
    assert brief["omitted_characters"] > 500_000
    assert brief["get"] == "python tools/state2_delegation.py issue examples/demo --repair"


def _session(project: str, **environment: str) -> tuple[str, list[str], dict, str]:
    """What a client gets from the server started as a session starts it."""
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def talk():
        server = StdioServerParameters(command=sys.executable, args=[str(ROOT / "tools/workbench_mcp/server.py")],
                                       env={**os.environ, **environment}, cwd=str(ROOT))
        async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
            hello = await session.initialize()
            tools = [tool.name for tool in (await session.list_tools()).tools]
            text = (await session.call_tool("next_step", {"project": project})).content[0].text
            return hello.instructions, tools, json.loads(text), text
    return asyncio.run(talk())


def test_a_session_without_the_kernel_is_told_so_and_gets_no_step(tmp_path):
    instructions, tools, answer, _ = _session("presupro", **{service.KERNEL_ENV: str(tmp_path)})
    assert "next_step(project)" in instructions.splitlines()[0] and "next_step" in tools
    assert "The kernel did not answer" in answer["error"] and "step" not in answer


def test_a_session_gets_an_answer_of_the_kernel_it_can_read():
    try:
        kernel = service.find_kernel_root()
    except KernelWorkbenchError:
        pytest.skip("no Execution Kernel checkout (private repository)")
    _, _, answer, text = _session("presupro")
    assert len(text) < ANSWER_LIMIT
    if "error" in answer:  # the case is live: the two sides may differ on it, but the kernel must have run
        assert "The kernel stops at" in answer["error"] or "disagree" in answer["error"], answer["error"]
    else:
        assert answer["kernel"]["root"] == str(kernel) and answer["kernel"]["commit"] and answer["step"]["phase"]
