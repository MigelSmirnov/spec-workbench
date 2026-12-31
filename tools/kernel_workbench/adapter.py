"""Read operations of the Workbench described as data and run as commands.

A Workbench command answers "not ready" with a nonzero exit code, and a crash
of Python answers 1 as well. The code alone is therefore never a verdict: a
result is reported only when the command printed the report its description
names and the report says the same as the code. Anything else is an error.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from kernel_workbench.model import KernelWorkbenchError, encode

TOOLS_ROOT = Path(__file__).resolve().parents[1]
DESCRIPTIONS = Path(__file__).with_name("operations.json")
FIELDS = frozenset({"argv", "schema_version", "exit_codes", "ready_when", "action", "action_on_findings"})
BRANCH = "branch"  # optional: the report field that names a scenario, and the action of each scenario
TIMEOUT_S = 50  # the kernel bounds one service call by 60 s


def load_operations(path: Path = DESCRIPTIONS) -> dict[str, dict[str, Any]]:
    operations = json.loads(path.read_text(encoding="utf-8"))
    for name, operation in operations.items():
        if set(operation) - {BRANCH} != FIELDS:
            raise KernelWorkbenchError(f"{name}: an operation is described by exactly {', '.join(sorted(FIELDS))}")
        if BRANCH in operation and (set(operation[BRANCH]) != {"field", "actions"} or not operation[BRANCH]["actions"]):
            raise KernelWorkbenchError(f"{name}: a branch names the field of the report and the action of each scenario")
        argv, codes = operation["argv"], operation["exit_codes"]
        if argv.count("{case}") != 1 or not (TOOLS_ROOT.parent / argv[0]).is_file():
            raise KernelWorkbenchError(f"{name}: argv names a tool of this repository and the case once")
        if not operation["ready_when"] or not all(isinstance(ready, bool) for ready in codes.values()):
            raise KernelWorkbenchError(f"{name}: exit_codes say ready or not, ready_when names report fields")
    return operations


def _field(report: Any, path: str) -> Any:
    for key in path.split("."):
        report = report.get(key) if isinstance(report, dict) else None
    return report


def reduce_report(name: str, operation: dict[str, Any], report: Any, *, snapshot: str, tools: str) -> dict[str, Any]:
    """The comparable result of one report; a report of another shape is an error, not a verdict."""
    known = isinstance(report, dict) and report.get("schema_version") == operation["schema_version"] \
        and isinstance(report.get("findings"), list) \
        and all(_field(report, path) is not None for path in operation["ready_when"])
    branch = operation.get(BRANCH)
    # a scenario the description does not list is another shape: the graph has no edge for it
    known = known and (branch is None or _field(report, branch["field"]) in branch["actions"])
    if not known:
        return failure(name, "unexpected_report", snapshot=snapshot, tools=tools)
    severities = Counter(str(item.get("severity", "block")) for item in report["findings"])
    codes = Counter(str(item.get("code")) for item in report["findings"])
    blocks = severities["block"] + severities["error"]
    return {"check": name, "snapshot": snapshot, "tools": tools, "outcome": "reported",
            "ready": all(_field(report, path) == value for path, value in operation["ready_when"].items()),
            "errors": blocks, "warnings": severities.total() - blocks, "codes": dict(codes),
            "report_sha256": hashlib.sha256(encode(report)).hexdigest(),
            **({BRANCH: _field(report, branch["field"])} if branch else {})}


def failure(name: str, code: str, *, snapshot: str, tools: str) -> dict[str, Any]:
    return {"check": name, "snapshot": snapshot, "tools": tools, "outcome": "error", "ready": False,
            "errors": 0, "warnings": 0, "codes": {code: 1}, "report_sha256": ""}


def run_operation(case: Path, name: str, operation: dict[str, Any], *, factory_root: Path | None, snapshot: str,
                  tools: str, timeout_s: float = TIMEOUT_S) -> dict[str, Any]:
    bound = {"snapshot": snapshot, "tools": tools}
    argv = [str(case) if item == "{case}" else item for item in operation["argv"]]
    env = {key: os.environ[key] for key in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR") if key in os.environ}
    if factory_root:
        env["SPEC_WORKBENCH_FACTORY_ROOT"] = str(factory_root)
    try:
        proc = subprocess.run([sys.executable, "-B", *argv], cwd=TOOLS_ROOT.parent, env=env, capture_output=True,
                              text=True, stdin=subprocess.DEVNULL, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        return failure(name, "timeout", **bound)
    try:
        report = json.loads(proc.stdout)
    except ValueError:
        print(f"{name}: exit {proc.returncode}: {proc.stderr.strip()[-500:]}", file=sys.stderr)
        return failure(name, "no_report", **bound)
    result = reduce_report(name, operation, report, **bound)
    if result["outcome"] == "reported" and operation["exit_codes"].get(str(proc.returncode)) is not result["ready"]:
        return failure(name, "exit_contradicts_report", **bound)
    return result
