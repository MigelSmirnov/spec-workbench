"""What one shadow run is bound to, and the rule that compares its two sides."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

SHADOW_SCHEMA = "spec_workbench_kernel_shadow.v1"
RESULT_FIELDS = frozenset({"check", "snapshot", "tools", "outcome", "ready", "errors", "warnings", "report_sha256"})


class KernelWorkbenchError(RuntimeError):
    """The shadow run could not be carried out; it says nothing about the case."""


def encode(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def tree_digest(root: Path, pattern: str = "*") -> str:
    """One digest over the relative paths and bytes of the files below ``root``."""
    digest = hashlib.sha256()
    for path in sorted(root.rglob(pattern)):
        if "__pycache__" in path.parts or not path.is_file():
            continue
        name = path.relative_to(root).as_posix().encode("utf-8")
        content = path.read_bytes()
        digest.update(b"%d:%s%d:" % (len(name), name, len(content)))
        digest.update(content)
    return digest.hexdigest()


def check_result(case: Path, name: str, *, factory_root: Path | None, snapshot: str, tools: str) -> dict[str, Any]:
    """Run one registered assembly check and reduce its report to a comparable result.

    Both sides call this function: the direct side in the CLI process, the
    kernel side behind the operation the graph invokes. A check that cannot run
    is a result of its own (``outcome: error``), never an empty clean report.
    """
    from assembly_workbench import inspect_check
    from assembly_workbench.model import AssemblyWorkbenchError

    try:
        report = inspect_check(case, name, factory_root=factory_root)
        check = report["check"]
        outcome, ready = "reported", bool(check["ready"])
        errors, warnings = int(check["errors"]), int(check["warnings"])
    except AssemblyWorkbenchError as error:
        report = {"error": str(error)}
        outcome, ready, errors, warnings = "error", False, 0, 0
    return {"check": name, "snapshot": snapshot, "tools": tools, "outcome": outcome, "ready": ready,
            "errors": errors, "warnings": warnings, "report_sha256": hashlib.sha256(encode(report)).hexdigest()}


def compare(direct: dict[str, dict[str, Any]], kernel: dict[str, Any], *, snapshot: str,
            tools: str) -> list[dict[str, str]]:
    """Every reason the graph does not confirm the direct results; empty means they agree.

    A finished run is not a result: the run must have succeeded, on the version
    composed for exactly these checks, with every output produced and bound to
    this snapshot and these tools.
    """
    found: list[dict[str, str]] = []

    def differ(code: str, message: str, check: str = "") -> None:
        found.append({"code": code, "check": check, "message": message})

    if kernel.get("status") != "succeeded":
        differ("kernel_run_not_succeeded", f"The kernel run ended as {kernel.get('status')!r}.")
    if not kernel.get("flow_version_id") or kernel.get("flow_version_id") != kernel.get("composed_version_id"):
        differ("flow_version_mismatch", "The run was not executed on the flow version composed for these checks.")
    results = kernel.get("results") or {}
    for name in sorted(set(results) - set(direct)):
        differ("unexpected_result", "The graph returned a check that was not asked for.", name)
    for name, expected in direct.items():
        actual = results.get(name)
        if actual is None:
            differ("missing_result", "The graph produced no result for this check.", name)
        elif not isinstance(actual, dict) or set(actual) != RESULT_FIELDS:
            differ("malformed_result", "The graph result does not have the agreed fields.", name)
        elif actual["snapshot"] != snapshot or actual["tools"] != tools:
            differ("stale_result", "The graph result is bound to another snapshot or other tools.", name)
        elif actual != expected:
            fields = sorted(key for key in RESULT_FIELDS if actual[key] != expected[key])
            differ("result_differs", "Direct call and graph disagree on: " + ", ".join(fields), name)
    return found
