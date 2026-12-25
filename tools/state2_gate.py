"""Read-only State 2 delegation check shared by both Kernel execution paths."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import design_lint
import state2_delegation
import state_forms


def repair(case: Path) -> bool:
    return (case / state2_delegation.RECEIPT).exists()


def status(case: Path) -> dict:
    report = {"schema_version": "spec_workbench_state2_gate.v1", "ready": True, "findings": []}
    if not state2_delegation.required(case):
        return report
    try:
        summary = design_lint.lint_project(case, state=2).summary
        if not summary.errors and summary.open_questions:
            report["ready"] = False
            report["findings"].append({"code": "STATE2-OWNER", "severity": "block"})
            return report
        if summary.errors or not summary.decisions or (
                not (case / "global_spec.json").is_file() and state_forms.check(case, 2)):
            report["ready"] = False
    except design_lint.DesignLintError:
        report["ready"] = False
    if not report["ready"]:
        # The adapter distinguishes a missing first draft from a rejected one by severity.
        try:
            state2_delegation.issue(case, repair=repair(case))
        except (ValueError, OSError):
            report["findings"].append({"code": "STATE2-VERIFY", "severity": "block"})
            return report
        if repair(case):
            report["findings"].append({"code": "STATE2-REPAIR", "severity": "error"})
        else:
            report["findings"].append({"code": "STATE2-AUTHOR", "severity": "info"})
    return report


if __name__ == "__main__":
    result = status(Path(sys.argv[1]))
    print(json.dumps(result, sort_keys=True))
    sys.exit(0 if result["ready"] else 1)
