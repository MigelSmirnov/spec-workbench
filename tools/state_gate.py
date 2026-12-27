"""Whether one of States 1 to 6 stands in its written form, as one read-only report (kernel_workbench/operations.json).

It puts together what ``authoring.py next`` asks of the state before its question round: the text is read, its
lint has no error, the State 2 trace (State 3) or the explicit plan (States 4 and 5) covers it, and what closes at
its transition holds. State 6 is every closure between the public operations and the notes. A finding of severity ``info`` says the state was not written, ``error`` that it does not hold.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import design_lint
import design_stage3
import design_stage4
import design_stage5
import design_stage5_exposure
import design_trace
import state_forms
import transition

SCHEMA = "spec_workbench_state_gate.v1"
PHASES = {1: ("state1_models",), 2: ("state2_rules_decisions",),
          3: ("state3_module_responsibilities", "state2_to_state3_trace"), 4: ("state4_reviewed_flows",),
          5: ("state5_public_module_operations",)}
STAGES: dict[int, Any] = {3: design_stage3, 4: design_stage4, 5: design_stage5}
CLOSURES = 6
ITEMS = {1: "models", 2: "decisions", 3: "modules", 4: "flows", 5: "operations", CLOSURES: "closed"}
UNREADABLE = (ValueError, KeyError, TypeError, design_trace.DesignTraceError, design_stage4.DesignStage4Error,
              design_stage5.DesignStage5Error, design_lint.DesignLintError)
# the files a state keeps beside its documents; its gate reads them with the text
PLANS = {3: (design_trace.DEFAULT_TRACE_FILE,), 4: (design_stage4.DEFAULT_PLAN_FILE,),
         5: (design_stage5.DEFAULT_PLAN_FILE, design_stage5_exposure.EXPOSURE_FILE)}


def _finding(code: str, message: str, severity: str = "error") -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def _lint(case: Path, state: int) -> tuple[int, list[dict[str, Any]]]:
    """How many items of the state are read, and what its lint says of them."""
    if state not in STAGES:  # the models and the decisions have one lint
        report = design_lint.lint_project(case, state=state)
        return getattr(report.summary, ITEMS[state]), [asdict(item) for item in report.findings]
    report = STAGES[state].lint(case)
    return report["summary"][ITEMS[state]], report["findings"]


def _coverage(case: Path, state: int) -> list[dict[str, str]]:
    if state not in PLANS:
        return []
    if state == 3:
        if not (case / design_trace.DEFAULT_TRACE_FILE).is_file():
            return [_finding("STATE-TRACE", f"{design_trace.DEFAULT_TRACE_FILE} is not written.")]
        return [_finding("STATE-TRACE", f"{item['code']}: {item['message']}")
                for item in design_trace.analyze(case)["findings"] if item["severity"] == "error"]
    if not (case / STAGES[state].DEFAULT_PLAN_FILE).is_file():  # the plan is optional
        return []
    summary = STAGES[state].coverage(case)["summary"]
    return [_finding("STATE-PLAN", f"{STAGES[state].DEFAULT_PLAN_FILE}: {summary[key]} {key}")
            for key in ("invalid_plan_refs", "invalid_refs", "remaining", "unowned_flow_capabilities")
            if summary.get(key)]


def _held(case: Path, state: int) -> tuple[int, list[dict[str, str]]]:
    """How many items of the state are read, and what does not hold in it."""
    items, findings = _lint(case, state)
    # an assembled case is not sent back for a heading beside items that are read (design_authoring_next._unread_step)
    read = items and (case / "global_spec.json").is_file()
    found = [_finding("STATE-FORM", str(item.get("message") or item.get("code")))
             for item in ([] if read else state_forms.check(case, state))]
    if not items:
        return 0, found or [_finding("STATE-MISSING", f"State {state} is not written.", "info")]
    found += [_finding("STATE-LINT", f"{item['code']}: {item['message']}")
              for item in findings if item["severity"] in ("error", "block")]
    found += _coverage(case, state)
    return items, found or [_finding("STATE-TRANSITION", f"{item['check']}: {item['outcome']}, from {item['from']}")
                            for phase in PHASES[state] for item in transition.run_phase(case, phase)["results"]
                            if transition.blocking(item)]


def _closures(case: Path) -> tuple[int, list[dict[str, str]]]:
    """The first closure before the notes that does not hold, by the pipeline's own rule."""
    import design_authoring_next as pipeline

    step = pipeline.closures_step(pipeline.load_sequence(), case, case.as_posix())
    if step is None:
        return 1, []
    if not step["blocked"] and not step["findings"]:
        return 0, [_finding("STATE-MISSING", f"{step['phase']}: {step['reason']}", "info")]
    return 0, [_finding("STATE-CLOSURE", f"{step['phase']}: {item.get('code')}: {item.get('message')}")
               for item in step["findings"]] or [_finding("STATE-CLOSURE", f"{step['phase']}: {step['reason']}")]


def check(case: Path, state: int) -> dict[str, Any]:
    try:
        items, found = _closures(case) if state == CLOSURES else _held(case, state)
    except UNREADABLE as error:  # a trace or a plan that cannot be read
        items, found = 0, [_finding("STATE-UNREADABLE", str(error))]
    return {"schema_version": SCHEMA, "project_root": case.resolve().name, "state": state, "ready": not found,
            "summary": {ITEMS[state]: items, "errors": sum(item["severity"] == "error" for item in found)},
            "findings": found}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case", type=Path)
    parser.add_argument("--state", type=int, required=True, choices=sorted(ITEMS))
    args = parser.parse_args(argv)
    try:
        report = check(args.case, args.state)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
