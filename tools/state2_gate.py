"""The steps of delegated State 2, one read-only report each (kernel_workbench/operations.json).

A finding of severity ``info`` says the step was not done, ``error`` or
``block`` that what was done does not hold. The graph names the action; no
step looks at another's result. A case outside the delegation pilot has no such step.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import decision_route
import design_lint
import state2_delegation
import state_forms

SCHEMA = "spec_workbench_state2_step.v1"
QUESTION_STEPS = {"state2_route": "decision.route", "state2_review": "decision.review", "state2_owner": "owner.answer"}


def _finding(code: str, severity: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def receipt(case: Path) -> list[dict[str, str]]:
    """The recorded revisions are intact and the inputs of a handoff can be read."""
    try:
        state2_delegation.inputs(case)
    except (ValueError, OSError) as error:
        return [_finding("STATE2-RECEIPT", "block", str(error))]
    return []


def _written(case: Path, *, current: bool) -> list[dict[str, str]]:
    if not (case / state2_delegation.RECEIPT).exists():
        return [_finding("STATE2-MISSING", "info", "State 2 has no delegated draft.")]
    try:
        lint = design_lint.lint_project(case, state=2, current=current)
    except design_lint.DesignLintError as error:
        return [_finding("STATE2-DRAFT", "error", str(error))]
    questions = lint.summary.open_questions
    # the security review may wait for an open question; a draft without one has no such excuse
    errors = [item for item in lint.findings if item.severity == "error"
              and (current or not questions or item.code != "security_unresolved")]
    found = [_finding("STATE2-DRAFT", "error", f"{item.code}: {item.message}") for item in errors]
    if not lint.summary.decisions:
        found.append(_finding("STATE2-DRAFT", "error", "State 2 holds no indexed accepted decision."))
    if not (case / "global_spec.json").is_file():
        found += [_finding("STATE2-FORM", "error", str(item.get("message") or item.get("code")))
                  for item in state_forms.check(case, 2)]
    if current and questions:
        found.append(_finding("STATE2-SETTLED", "error", f"{questions} settled question(s) still stand open in the draft."))
    return found


def draft(case: Path) -> list[dict[str, str]]:
    """The draft is sound enough for its questions to be asked, whether or not its inputs changed since."""
    return _written(case, current=False)


def route(case: Path) -> list[dict[str, str]]:
    return [_finding("DECISION-UNROUTED", "info", key) for key in decision_route.classified(case)[1]]


def review(case: Path) -> list[dict[str, str]]:
    _, unjudged, held = decision_route.reviewed(case)
    if unjudged:
        return [_finding("DECISION-DISPUTED", "info", key) for key in unjudged]
    return [_finding("DECISION-HELD", "block", key) for key in held]


def owner(case: Path) -> list[dict[str, str]]:
    return [_finding("DECISION-PENDING", "info", item["key"]) for item in decision_route.owner_questions(case)]


def delegation(case: Path) -> list[dict[str, str]]:
    """The draft was written on the current inputs, answers included, and leaves no question open."""
    return _written(case, current=True)


STEPS = {"state2_receipt": receipt, "state2_draft": draft, "state2_route": route, "state2_review": review,
         "state2_owner": owner, "state2_delegation": delegation}


def status(case: Path, step: str) -> dict[str, Any]:
    findings = STEPS[step](case) if state2_delegation.required(case) else []
    return {"schema_version": SCHEMA, "step": step, "ready": not findings, "findings": findings}


def open_question_step(case: Path) -> str | None:
    """The question step a revision has to wait for: none while the draft itself is broken."""
    if draft(case):
        return None
    return next((action for step, action in QUESTION_STEPS.items() if STEPS[step](case)), None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--step", choices=STEPS, required=True)
    args = parser.parse_args(argv)
    report = status(args.case, args.step)
    print(json.dumps(report, sort_keys=True, ensure_ascii=False))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
