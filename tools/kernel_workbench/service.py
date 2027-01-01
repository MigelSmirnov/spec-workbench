"""Run the checks of a graph directly and through an Execution Kernel graph, and compare."""
from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterator, Sequence

from assembly_workbench.checks import _factory_root
from kernel_workbench.graphs import DECISION, GRAPHS, answered, scenario_decision
from kernel_workbench.model import SHADOW_SCHEMA, KernelWorkbenchError, compare

TOOLS_ROOT = Path(__file__).resolve().parents[1]
FACTORY_ENV = "SPEC_WORKBENCH_FACTORY_ROOT"
KERNEL_ENV = "SPEC_WORKBENCH_KERNEL_ROOT"
PRODUCT = "execution-kernel"
WORKER_TIMEOUT_S = 1200


def _main_repository(repository: Path) -> Path | None:
    """The checkout that owns the git directory of ``repository``, itself when it is no linked worktree."""
    proc = subprocess.run(["git", "-C", str(repository), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                          capture_output=True, text=True)
    common = Path(proc.stdout.strip())
    return common.parent if proc.returncode == 0 and common.name == ".git" else None


def find_kernel_root(explicit: Path | None = None) -> Path:
    """The named Execution Kernel checkout, or the one beside this repository.

    An explicit root is the only one read: no other checkout stands in for it. A linked worktree may lie anywhere
    (`.claude/worktrees/<name>`, a temporary directory), so its main repository's neighbour is looked at too.
    """
    named = explicit or (Path(os.environ[KERNEL_ENV]) if os.environ.get(KERNEL_ENV) else None)
    repository = TOOLS_ROOT.parent
    candidates = [named] if named else [repository.parent / PRODUCT, repository.parent.parent / PRODUCT]
    if not named and (main := _main_repository(repository)) and main.parent / PRODUCT not in candidates:
        candidates.append(main.parent / PRODUCT)
    for candidate in candidates:
        try:
            origin = json.loads((candidate / "origin.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(origin, dict) and origin.get("product") == PRODUCT:
            return candidate.resolve()
    raise KernelWorkbenchError(
        f"No Execution Kernel checkout at {', '.join(map(str, candidates))}: pass --kernel-root or {KERNEL_ENV}.")


def revision(root: Path) -> dict[str, Any]:
    def git(*args: str) -> str:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        if proc.returncode:
            raise KernelWorkbenchError(f"git {args[0]} failed in {root}: {proc.stderr.strip()}")
        return proc.stdout.strip()

    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


@contextlib.contextmanager
def _factory_named(root: Path | None) -> Iterator[None]:
    """The notes tools find the Factory by its variable; the direct side must read the one the graph reads."""
    before = os.environ.get(FACTORY_ENV)
    if root:
        os.environ[FACTORY_ENV] = str(root)
    try:
        yield
    finally:
        os.environ.pop(FACTORY_ENV, None)
        if before is not None:
            os.environ[FACTORY_ENV] = before


def shadow(case: Path, *, graph: str = "assembly", checks: Sequence[str] = (), kernel_root: Path | None = None,
           factory_root: Path | None = None) -> dict[str, Any]:
    """Compare both executions of ``checks`` (all nodes of ``graph`` by default) on one snapshot.

    Diagnostic only. ``ready`` is the direct result; the graph can neither
    grant nor withhold a phase. ``agree`` says whether it reproduced it.
    """
    if not case.is_dir():
        raise KernelWorkbenchError(f"Project directory not found: {case}")
    chosen = GRAPHS[graph]
    unknown = sorted(set(checks) - set(chosen.nodes))
    if unknown:
        raise KernelWorkbenchError(f"Unknown {graph} check: {', '.join(unknown)}")
    if checks and chosen.decide:
        raise KernelWorkbenchError(f"The {graph} graph decides on all its checks; it is not run in part.")
    names = [name for name in chosen.nodes if not checks or name in checks]
    case, kernel = case.resolve(), find_kernel_root(kernel_root)
    # one Factory for both sides: some checks would otherwise look beside the case, which may be a temporary worktree
    factory_root = factory_root or _factory_root()
    factory_root = factory_root.resolve() if factory_root else None
    snapshot, tools = chosen.snapshot(case), chosen.tools()
    request = {"graph": graph, "case": str(case), "checks": names, "snapshot": snapshot, "tools": tools,
               "factory_root": str(factory_root) if factory_root else None,
               "kernel_package": str(kernel / "projects/cabinet_kernel")}
    env = {**os.environ, "PYTHONPATH": str(TOOLS_ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
    if factory_root:
        env[FACTORY_ENV] = str(factory_root)
    worker = subprocess.Popen([sys.executable, "-m", "kernel_workbench.worker"], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=TOOLS_ROOT.parent)
    try:
        # the worker starts on the request while this process makes the direct calls
        worker.stdin.write(json.dumps(request))
        worker.stdin.close()
        worker.stdin = None
        direct, seconds = {}, {}
        for name in names:
            started = time.monotonic()
            with _factory_named(factory_root):
                direct[name] = chosen.direct(case, name, factory_root=factory_root, snapshot=snapshot, tools=tools)
            seconds[name] = round(time.monotonic() - started, 1)
        decision = chosen.decide(direct, snapshot=snapshot, tools=tools) if chosen.decide else None
        inner, entered = {}, {}
        for branch, scenario in chosen.entered(direct).items():
            taken = {}
            for name in scenario.nodes:
                started = time.monotonic()
                with _factory_named(factory_root):
                    taken[name] = scenario.direct(case, name, factory_root=factory_root, snapshot=snapshot, tools=tools)
                seconds[name] = round(time.monotonic() - started, 1)
            entered[branch] = scenario.decide(taken, snapshot=snapshot, tools=tools)
            inner.update({**taken, scenario_decision(branch): entered[branch]})
        out, err = worker.communicate(timeout=WORKER_TIMEOUT_S)
    except subprocess.TimeoutExpired as error:
        raise KernelWorkbenchError(f"The kernel run exceeded {WORKER_TIMEOUT_S} s.") from error
    except BrokenPipeError as error:
        raise KernelWorkbenchError("The kernel worker ended before it read the request.") from error
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.communicate()
    if worker.returncode:
        raise KernelWorkbenchError("The kernel worker failed: " + (err.strip().splitlines() or ["no output"])[-1])
    if chosen.snapshot(case) != snapshot or chosen.tools() != tools:
        raise KernelWorkbenchError("The case or the tools changed during the run; nothing was compared.")
    answer = json.loads(out)
    expected = {**direct, **({DECISION: decision} if decision else {}), **inner}
    following = answered(decision, entered) if decision else None
    differences = compare(expected, answer, snapshot=snapshot, tools=tools)
    return {
        "schema_version": SHADOW_SCHEMA, "graph": graph, "authority": "direct", "agree": not differences,
        "ready": all(item["ready"] for item in direct.values()), "complete": len(names) == len(chosen.nodes),
        "snapshot": snapshot, "tools": tools, "kernel": revision(kernel),
        "factory": revision(factory_root) if factory_root else None,
        "run": {key: answer[key] for key in ("status", "run_id", "flow_version_id")},
        "differences": differences,
        "next": {key: following[key] for key in ("step", "action", "codes")} if following else None,
        "scenarios": sorted(entered),
        "checks": [{**{key: item[key] for key in ("check", "outcome", "ready", "errors", "warnings")},
                    "seconds": seconds[name]} for name, item in {**direct, **inner}.items() if name in seconds],
    }
