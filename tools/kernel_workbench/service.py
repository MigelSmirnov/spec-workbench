"""Run the assembly checks directly and through an Execution Kernel graph, and compare."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Sequence

from assembly_workbench.checks import _factory_root
from assembly_workbench.model import CHECK_ORDER
from kernel_workbench.model import SHADOW_SCHEMA, KernelWorkbenchError, check_result, compare, tree_digest

TOOLS_ROOT = Path(__file__).resolve().parents[1]
KERNEL_ENV = "SPEC_WORKBENCH_KERNEL_ROOT"
PRODUCT = "execution-kernel"
WORKER_TIMEOUT_S = 1200


def find_kernel_root(explicit: Path | None = None) -> Path:
    """The named Execution Kernel checkout, or the one beside this repository.

    An explicit root is the only one read: no other checkout stands in for it.
    """
    named = explicit or (Path(os.environ[KERNEL_ENV]) if os.environ.get(KERNEL_ENV) else None)
    repository = TOOLS_ROOT.parent
    candidates = [named] if named else [repository.parent / PRODUCT, repository.parent.parent / PRODUCT]
    for candidate in candidates:
        try:
            origin = json.loads((candidate / "origin.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(origin, dict) and origin.get("product") == PRODUCT:
            return candidate.resolve()
    raise KernelWorkbenchError(
        f"No Execution Kernel checkout at {', '.join(map(str, candidates))}: pass --kernel-root or {KERNEL_ENV}.")


def _revision(root: Path) -> dict[str, Any]:
    def git(*args: str) -> str:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
        if proc.returncode:
            raise KernelWorkbenchError(f"git {args[0]} failed in {root}: {proc.stderr.strip()}")
        return proc.stdout.strip()

    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def shadow(case: Path, *, checks: Sequence[str] = (), kernel_root: Path | None = None,
           factory_root: Path | None = None) -> dict[str, Any]:
    """Compare both executions of ``checks`` (all registered ones by default) on one snapshot.

    Diagnostic only. ``ready`` is the direct result; the graph can neither
    grant nor withhold a phase. ``agree`` says whether it reproduced it.
    """
    if not case.is_dir():
        raise KernelWorkbenchError(f"Project directory not found: {case}")
    unknown = sorted(set(checks) - set(CHECK_ORDER))
    if unknown:
        raise KernelWorkbenchError(f"Unknown assembly check: {', '.join(unknown)}")
    names = [name for name in CHECK_ORDER if not checks or name in checks]
    case, kernel = case.resolve(), find_kernel_root(kernel_root)
    # one Factory for both sides: some checks would otherwise look beside the case, which may be a temporary worktree
    factory_root = factory_root or _factory_root()
    factory_root = factory_root.resolve() if factory_root else None
    snapshot, tools = tree_digest(case), tree_digest(TOOLS_ROOT, "*.py")
    request = {"case": str(case), "checks": names, "snapshot": snapshot, "tools": tools,
               "tools_root": str(TOOLS_ROOT), "factory_root": str(factory_root) if factory_root else None,
               "kernel_package": str(kernel / "projects/cabinet_kernel")}
    env = {**os.environ, "PYTHONPATH": str(TOOLS_ROOT), "PYTHONDONTWRITEBYTECODE": "1"}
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
            direct[name] = check_result(case, name, factory_root=factory_root, snapshot=snapshot, tools=tools)
            seconds[name] = round(time.monotonic() - started, 1)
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
    if tree_digest(case) != snapshot or tree_digest(TOOLS_ROOT, "*.py") != tools:
        raise KernelWorkbenchError("The case or the tools changed during the run; nothing was compared.")
    answer = json.loads(out)
    differences = compare(direct, answer, snapshot=snapshot, tools=tools)
    return {
        "schema_version": SHADOW_SCHEMA, "authority": "direct", "agree": not differences,
        "ready": all(item["ready"] for item in direct.values()), "complete": len(names) == len(CHECK_ORDER),
        "snapshot": snapshot, "tools": tools, "kernel": _revision(kernel),
        "factory": _revision(factory_root) if factory_root else None,
        "run": {key: answer[key] for key in ("status", "run_id", "flow_version_id")},
        "differences": differences,
        "checks": [{**{key: direct[name][key] for key in ("check", "outcome", "ready", "errors", "warnings")},
                    "seconds": seconds[name]} for name in names],
    }
