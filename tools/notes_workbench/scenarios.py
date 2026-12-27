"""Which scenario of State 7 a notes gate that is not ready calls for, and the steps of the scenarios.

The choice reads recorded facts only: the finding's code and the judgement kept for it. No model chooses.
``authoring next`` and the notes graph (kernel_workbench.graphs) take the choice from here.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

STEP_SCHEMA = "spec_workbench_notes_scenario_step.v1"
INPUT_FORM_CODE = "data_lint_L8_input_depends_on_member"
CLEAN, JUDGE, CONFIRM, INPUT_FORM, AUTHOR = "clean", "judge", "confirm", "input_form", "author"
SCENARIOS = (CLEAN, JUDGE, CONFIRM, INPUT_FORM, AUTHOR)
REQUESTED, MADE = "input_form_requested", "input_form_made"


def _verdict(finding: dict[str, Any]) -> Any:
    judged = finding.get("judgement")
    return judged.get("verdict") if isinstance(judged, dict) else judged


def lacks_input_form(finding: dict[str, Any]) -> bool:
    """The judge answered that the callable's inputs are a form the specification does not hold."""
    return finding["severity"] == "block" and finding["code"] == INPUT_FORM_CODE and _verdict(finding) == "data"


def choose(findings: list[dict[str, Any]]) -> str:
    """The scenario of the blocking findings.

    A missing form goes first: it is made in State 6, and the notes are written again on the new signature. Then
    whatever is certain, or judged to be data, is the author's: the text will change, so nothing is judged before
    it has. Suspicions alone are the judge's, and what the judge found to be no data waits for the owner.
    """
    blocks = [item for item in findings if item["severity"] == "block"]
    if not blocks:
        return CLEAN
    if any(lacks_input_form(item) for item in blocks):
        return INPUT_FORM
    missing = [_verdict(item) == "missing" for item in blocks]
    waits = [_verdict(item) == "not_data" and not item["judgement"].get("confirmed_at") for item in blocks]
    if not all(m or w for m, w in zip(missing, waits)):
        return AUTHOR
    return JUDGE if any(missing) else CONFIRM


def input_form(project: Path) -> dict[str, dict[str, Any]]:
    """The two steps of the input form scenario, each a report: the form is requested, then made in State 6.

    A request is open until models, rules or config change (notes_authoring.request.stale). If the finding
    outlives the change, the form did not close it and the author asks again.
    """
    from notes_authoring import binding, request
    from notes_authoring.index import SpecIndex
    from notes_workbench import gate
    from spec_projection_workbench import projected_spec

    spec = projected_spec(project)
    index, owners = SpecIndex.build(spec), binding.owners(spec)
    requested: dict[str, dict[str, Any]] = {}
    for module in spec.get("module_functions") or {}:
        for item in request.load(project, module):
            if item.get("value_kind") == "input_form" and not request.stale(item, index):
                requested.update({str(note).rsplit(":", 1)[0].strip(): item for note in item["blocked_notes"]})
    steps: dict[str, list[dict[str, Any]]] = {REQUESTED: [], MADE: []}
    for finding in filter(lacks_input_form, gate._data_lint(project)):
        scope = finding["scope"]
        module, item = owners.get(scope) or owners.get(scope.split(".", 1)[0]), requested.get(scope)
        if item is None:
            steps[REQUESTED].append({
                "severity": "block", "code": "input_form_not_requested", "scope": scope, "module": module,
                "message": f"{scope} needs a form of its input and {module} holds no open request for it. "
                           + finding["message"]})
        else:
            steps[MADE].append({
                "severity": "block", "code": "input_form_not_made", "scope": scope, "module": module,
                "route": item["route"], "message": f"{scope}: {item['need']} ({'; '.join(item['candidate_values'])})"})
    return {step: {"schema_version": STEP_SCHEMA, "step": step, "ready": not found, "findings": found}
            for step, found in steps.items()}
