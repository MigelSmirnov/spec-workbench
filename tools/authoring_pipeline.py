"""Transport-neutral Spec Workbench authoring pipeline API.

CLI and future MCP transports must call this module. It resolves a logical
project through PROJECT_INDEX.json, materializes its canonical ref read-only in
a temporary git worktree, and delegates phase selection to design_authoring_next.
"""
from __future__ import annotations

import contextlib
import json
import re
import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Iterator

import design_authoring_next
import project_navigation


class AuthoringPipelineError(RuntimeError):
    pass


# next_step is read whole at the start of a session: it names how much it leaves out, never drops it silently
STEP_FINDINGS = 10
STEP_FIELDS = ("phase", "blocked", "graph", "reason", "purpose", "action", "repair_action", "question_round",
               "rounds_owed", "accepted_line_warning", "read")


def _git(repo_root: Path, *args: str, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and proc.returncode != 0:
        detail = proc.stderr.strip() or proc.stdout.strip()
        raise AuthoringPipelineError(f"git {' '.join(args)} failed: {detail}")
    return proc.stdout


def find_repo_root(start: Path | None = None) -> Path:
    start = (start or Path.cwd()).resolve()
    return Path(_git(start, "rev-parse", "--show-toplevel").strip()).resolve()


def sequence() -> dict[str, Any]:
    return design_authoring_next.load_sequence()


def _materialize(repo_root: Path, ref: str, target: Path) -> None:
    _git(repo_root, "worktree", "add", "--detach", "--quiet", str(target), ref)


def _remove_worktree(repo_root: Path, target: Path) -> None:
    _git(repo_root, "worktree", "remove", "--force", str(target), check=False)
    _git(repo_root, "worktree", "prune", check=False)


@contextlib.contextmanager
def materialized_project(
    repo_root: Path, project_or_query: Any
) -> Iterator[tuple[project_navigation.ProjectView, Path]]:
    """Yield (view, case_root) on a temporary read-only worktree of the canonical ref.

    Every transport answers from the project's canonical ref, never from
    whatever branch a working checkout happens to sit on. The worktree is
    removed when the context exits; callers must not write into it or hand its
    paths out beyond the context.
    """
    repo_root = repo_root.resolve()
    view = project_navigation.project_view(repo_root, project_or_query)
    with tempfile.TemporaryDirectory(prefix="spec-workbench-authoring-") as tmp:
        target = Path(tmp) / "repo"
        _materialize(repo_root, view.resolved_ref, target)
        try:
            yield view, target / view.path
        finally:
            _remove_worktree(repo_root, target)


def brief_delegation(payload: dict[str, Any], case_path: str) -> dict[str, Any]:
    """``payload`` with the worker's task named instead of enclosed.

    The task carries the whole State 1 and State 2 text: on presupro it made workbench_state 600 000 characters
    long, and the client answered the agent with an error instead of the state (2026-12-31).
    """
    task = payload.get("delegation")
    if not isinstance(task, dict):
        return payload
    repair = ["--repair"] if task.get("operation") == "delegate.repair" else []
    return {**payload, "delegation": {
        **{key: task.get(key) for key in ("operation", "revision", "base_sha256")},
        "omitted_characters": len(json.dumps(task, ensure_ascii=False)),
        "get": shlex.join(["python", "tools/state2_delegation.py", "issue", case_path, *repair]),
        "where": "in a checkout of the project's canonical ref; send its output to a separate worker unchanged",
    }}


def _state_of(name: str) -> str | None:
    """The design state a phase or a graph step belongs to by its name; the notes are State 7."""
    found = re.match(r"state(\d)_", name)
    return found.group(1) if found else "7" if name.startswith("notes_") else None


def _compared(step: dict[str, Any], report: dict[str, Any] | None, details: str) -> dict[str, Any]:
    """What the kernel run says of the step the direct rule names. Equal check reports are not yet an equal step.

    A step a person writes carries no operation name; it is held to the state the graph stops in.
    """
    phase = step["phase"]
    if report is None:
        return {"status": "no_graph", "agree": None,
                "message": f"The phase {phase} has no kernel graph yet; the step is the direct rule's."}
    if not report["agree"]:
        codes = ", ".join(sorted({item["code"] for item in report["differences"]}))
        raise AuthoringPipelineError(f"The kernel graph and the direct checks disagree ({codes}), so no step is "
                                     f"named. Report it; details: {details}")
    named = report["next"] or {}
    answer = {"agree": True, "run_id": report["run"]["run_id"], "ready": report["ready"],
              "step": named.get("step"), "action": named.get("action")}
    if not named:
        return {**answer, "status": "not_compared", "message": "This graph names no step; only its checks agree."}
    if not named["step"]:
        return {**answer, "status": "graph_closed",
                "message": "Every step of the graph is closed; the step after it is the direct rule's."}
    operation = (step.get("action") or {}).get("operation")
    ours, kernels = (operation, named["action"]) if operation else (_state_of(phase), _state_of(named["step"]))
    if not (ours and kernels):
        return {**answer, "status": "not_compared",
                "message": f"The direct step of {phase} has no operation name to compare; the checks agree."}
    if ours != kernels:
        raise AuthoringPipelineError(
            f"The kernel stops at {named['step']} ({named['action']}), the direct rule at {phase} "
            f"({operation or 'a step a person writes'}), so no step is named. Report it; details: {details}")
    return {**answer, "status": "confirmed", "matched_by": "operation" if operation else "state"}


def project_step(repo_root: Path, project_query: str, *, kernel_root: Path | None = None) -> dict[str, Any]:
    """The next step of a project, confirmed by an Execution Kernel run: where a session starts.

    Both sides read one checkout of the canonical ref. A kernel that is missing, fails, or disagrees is an error
    without a step: there is no answer to go on with beside the kernel. A phase that has no graph yet says so.
    """
    from kernel_workbench import service
    from kernel_workbench.model import KernelWorkbenchError

    try:
        kernel = service.find_kernel_root(kernel_root)
        with materialized_project(repo_root, project_query) as (view, case_root):
            step = design_authoring_next.next_step(case_root, display_path=view.path)
            graph = step.get("graph")
            report = service.shadow(case_root, graph=graph, kernel_root=kernel) if graph else None
        confirmed: dict[str, Any] = {"root": str(kernel), **service.revision(kernel), "graph": graph}
    except KernelWorkbenchError as error:
        raise AuthoringPipelineError(f"The kernel did not answer, so no step is named: {error}") from error
    confirmed.update(_compared(step, report, f"python tools/design_kernel_shadow.py {view.id} --graph {graph}"))

    authoring = brief_delegation(step, view.path)
    findings = step.get("findings") or []
    action = authoring.get("action")
    if action is not None:
        # the checkout the command was rendered for is gone
        authoring = {**authoring, "action": {**action, "execution": "pipeline_managed_project_checkout",
                                             "command": None}}
    return {
        "schema_version": "spec_workbench_project_step.v1",
        "project": {"id": view.id, "canonical_ref": view.canonical_ref, "resolved_ref": view.resolved_ref,
                    "path": view.path},
        "kernel": confirmed,
        "step": {**{key: authoring[key] for key in STEP_FIELDS if authoring.get(key) is not None},
                 **({"delegation": authoring["delegation"]} if authoring.get("delegation") else {}),
                 "findings": findings[:STEP_FINDINGS], "findings_total": len(findings)},
    }


def project_next(repo_root: Path, project_query: str, *, with_diagnosis: bool = False) -> dict[str, Any]:
    """Resolve one logical project and return its next authoring phase.

    The materialized project checkout is read-only from the pipeline's point of
    view: the sequencer only inspects it. Authoring mutations remain an
    explicit user/agent action on the canonical project branch.
    """
    with materialized_project(repo_root, project_query) as (view, case_root):
        payload = design_authoring_next.next_step(
            case_root,
            display_path=view.path,
            with_diagnosis=with_diagnosis,
        )

    action = payload.get("action")
    if action is not None:
        # Low-level tool metadata is useful to agents/MCP, but its shell command
        # assumes a materialized project checkout. The top-level pipeline owns
        # that checkout, so transports must not execute the rendered command
        # blindly after this call returns.
        action["execution"] = "pipeline_managed_project_checkout"
        action["command"] = None

    return {
        "schema_version": "spec_workbench_project_authoring.v1",
        "project": {
            "id": view.id,
            "title": view.title,
            "canonical_ref": view.canonical_ref,
            "resolved_ref": view.resolved_ref,
            "path": view.path,
        },
        "authoring": payload,
    }
