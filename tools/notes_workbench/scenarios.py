"""Which scenario of State 7 a notes gate that is not ready calls for, and the steps of the scenarios.

The choice reads recorded facts only: the finding's code and the judgement kept for it. No model chooses.
``authoring next`` and the notes graph (kernel_workbench.graphs) take the choice from here.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

STEP_SCHEMA = "spec_workbench_notes_scenario_step.v1"
INPUT_FORM_CODE = "data_lint_L8_input_depends_on_member"
CLEAN, JUDGE, CONFIRM, INPUT_FORM, TABLE, CONSTANT, AUTHOR = (
    "clean", "judge", "confirm", "input_form", "table", "constant", "author")
SCENARIOS = (CLEAN, JUDGE, CONFIRM, INPUT_FORM, TABLE, CONSTANT, AUTHOR)


def _verdict(finding: dict[str, Any]) -> Any:
    judged = finding.get("judgement")
    return judged.get("verdict") if isinstance(judged, dict) else judged


def lacks_input_form(finding: dict[str, Any]) -> bool:
    """The judge answered that the callable's inputs are a form the specification does not hold."""
    return finding["severity"] == "block" and finding["code"] == INPUT_FORM_CODE and _verdict(finding) == "data"


def _belongs_in(home: str, finding: dict[str, Any]) -> bool:
    """The form of the text says so for certain, or the judge named the home; the judge's prose is not read."""
    judged = finding.get("judgement")
    kind = judged.get("home_kind") if isinstance(judged, dict) and judged.get("verdict") == "data" else \
        finding.get("home_kind") if judged is None else None
    return finding["severity"] == "block" and kind == home


def lacks_table(finding: dict[str, Any]) -> bool:
    """The note writes out a correspondence or a category of members: its home is a table of the data room."""
    return _belongs_in("table", finding)


def lacks_constant(finding: dict[str, Any]) -> bool:
    """The note writes a value or a list the code reads: its home is a constant of the data provider."""
    return _belongs_in("constant", finding)


def choose(findings: list[dict[str, Any]], project: Path | None = None) -> str:
    """The scenario of the blocking findings.

    What State 6 lacks goes first: the notes are written again once it is there, a form of input before a table,
    since a form changes the signature. But where several are lacking, one whose request is open goes before them:
    State 6 can make it now, and until it is made the author may not hand the module in for the others. Then whatever is certain, or judged to be data, is the author's: the text
    will change, so nothing is judged before it has. Suspicions alone are the judge's, and what the judge found to
    be no data waits for the owner.
    """
    blocks = [item for item in findings if item["severity"] == "block"]
    if not blocks:
        return CLEAN
    lacking = [name for name, scenario in WITH_STEPS.items() if any(map(scenario.lacks, blocks))]
    if len(lacking) > 1 and project is not None:
        from spec_projection_workbench import projected_spec

        spec = projected_spec(project)
        lacking.sort(key=lambda name: not _is_open(project, spec, name, blocks))  # stable: the order above otherwise
    if lacking:
        return lacking[0]
    missing = [_verdict(item) == "missing" for item in blocks]
    waits = [_verdict(item) == "not_data" and not item["judgement"].get("confirmed_at") for item in blocks]
    if not all(m or w for m, w in zip(missing, waits)):
        return AUTHOR
    return JUDGE if any(missing) else CONFIRM


@dataclass(frozen=True)
class Scenario:
    """A thing State 6 has to hold before the note can be written, and the way to it."""

    lacks: Callable[[dict[str, Any]], bool]
    value_kinds: frozenset[str]  # of the structure request that asks for it
    needs: str
    requested: str
    made: str
    named: str | None = None
    """The step that takes the made thing into the note. A form needs none: it changes the signature, and the
    finding goes with it. A table or a constant leaves the note as it was."""

    @property
    def steps(self) -> tuple[str, ...]:
        return tuple(step for step in (self.requested, self.made, self.named) if step)


WITH_STEPS = {
    INPUT_FORM: Scenario(lacks_input_form, frozenset({"input_form"}), "a form of its input",
                         "input_form_requested", "input_form_made"),
    TABLE: Scenario(lacks_table, frozenset({"mapping", "allow_list"}), "a table",
                    "table_requested", "table_made", "table_named"),
    CONSTANT: Scenario(lacks_constant, frozenset({"threshold", "path", "rate", "coefficient", "allow_list", "other"}),
                       "a constant", "constant_requested", "constant_made", "constant_named"),
}


def _asked(project: Path, spec: dict[str, Any], scenario: Scenario) -> dict[str, tuple[dict[str, Any], bool]]:
    """Callable -> the request that asks for what its note lacks, and whether State 6 changed since."""
    from notes_authoring import request
    from notes_authoring.index import SpecIndex

    index, asked = SpecIndex.build(spec), {}
    for module in spec.get("module_functions") or {}:
        for item in request.load(project, module):
            if item.get("value_kind") in scenario.value_kinds:
                stale = request.stale(item, index)
                for note in item["blocked_notes"]:
                    scope = str(note).rsplit(":", 1)[0].strip()
                    if scope not in asked or not stale:  # an open request speaks for its note over an answered one
                        asked[scope] = (item, stale)
    return asked


def _is_open(project: Path, spec: dict[str, Any], name: str, blocks: list[dict[str, Any]]) -> bool:
    scenario = WITH_STEPS[name]
    asked = _asked(project, spec, scenario)
    return any(item["scope"] in asked and not asked[item["scope"]][1] for item in blocks if scenario.lacks(item))


def _tables_by(enum: str | None, spec: dict[str, Any]) -> list[str]:
    """The tables whose rows a member of ``enum`` selects: the correspondence may have its home already."""
    provider = (spec.get("rules") or {}).get("data_provider_backend") or {}
    models, found = spec.get("models") or {}, []
    for symbol, table in (provider.get("constants") or {}).items():
        if not enum or not isinstance(table, dict) or table.get("value_type") != "record_tuple":
            continue
        fields = (models.get(table.get("row_model")) or {}).get("fields") or {}
        if any(fields.get(key) == enum for key in table.get("key") or []):
            found.append(symbol)
    return sorted(found)


def reports(project: Path, name: str) -> dict[str, dict[str, Any]]:
    """The steps of one scenario, each a report: the thing is requested, made in State 6 and named by the note.

    A request is open until what it is about changes (notes_authoring.request.stale). After the change the
    author looks again: names what is there, or asks anew if the change was another one.
    """
    from notes_authoring import binding
    from notes_workbench import gate
    from spec_projection_workbench import projected_spec

    scenario, spec = WITH_STEPS[name], projected_spec(project)
    owners, asked = binding.owners(spec), _asked(project, spec, scenario)
    steps: dict[str, list[dict[str, Any]]] = {step: [] for step in scenario.steps}
    for finding in filter(scenario.lacks, gate._data_lint(project)):
        scope = finding["scope"]
        module = owners.get(scope) or owners.get(scope.split(".", 1)[0])
        item, stale = asked.get(scope, (None, False))
        known = {"severity": "block", "scope": scope, "module": module}
        tables = _tables_by(finding.get("enum"), spec) if name == TABLE else []
        if tables:
            known["tables"] = tables
        if finding.get("ports"):
            known["ports"] = finding["ports"]
        there = f" Tables already keyed by = models.{finding.get('enum')}: {', '.join(tables)}." if tables else ""
        if item is None or stale and not scenario.named:
            steps[scenario.requested].append({
                **known, "code": f"{name}_not_requested",
                "message": f"{scope} needs {scenario.needs} and {module} holds no open request for it.{there} "
                           + finding["message"]})
        elif not stale:
            steps[scenario.made].append({
                **known, "code": f"{name}_not_made", "route": item["route"],
                "message": f"{scope}: {item['need']} ({'; '.join(item['candidate_values'])}){there}"})
        else:
            steps[scenario.named].append({
                **known, "code": f"{name}_not_named",
                "message": f"State 6 changed since {scope} asked for {scenario.needs}, and its note still writes the "
                           f"data out.{there} {finding['message']}"})
    return {step: {"schema_version": STEP_SCHEMA, "step": step, "ready": not found, "findings": found}
            for step, found in steps.items()}


def report(project: Path, step: str) -> dict[str, Any]:
    """The report of one step, by its name alone."""
    return reports(project, next(name for name, item in WITH_STEPS.items() if step in item.steps))[step]
