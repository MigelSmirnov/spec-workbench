"""MCP gateway over the Spec Workbench — read-only slice.

Scope of this slice: it answers "why is the specification like this" — which
accepted design decision owns a name, whether a gap belongs to a known closure
class, what the notes-language gate will say — and gives a State 7 notes
writer the tools it asks while writing (tools/DATA_CLOSURE_WORKBENCH.md §4):
spec_standard and module_slice, M1 resolve_data_address, M2
find_value_homes, M4 find_absence, M6 module_notes, and check_note_draft. There is no write tool and no authoring
action (next_step names the next one and runs it nowhere): designing states, editing notes, and exporting to the factory remain
explicit repository work on the canonical project branch.

Run (stdio transport):
    python tools/workbench_mcp/server.py

Register with Claude Code:
    claude mcp add workbench -- <spec-workbench>/tools/workbench_mcp/.venv/bin/python \\
        <spec-workbench>/tools/workbench_mcp/server.py

The Factory checkout whose checks the answers read is the one the session was
started in (Claude Code starts the server in the session's directory); do not
pin SPEC_WORKBENCH_FACTORY_ROOT in a user-wide registration — a pin outlives
its task. workbench_state names the checkout it used (authoring.factory).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS_DIR))

from mcp.server.fastmcp import FastMCP

import authoring_pipeline
import find_enum_lookup as enum_lookup
import project_navigation
from notes_workbench.factory_addresses import ResolverUnavailable
from spec_projection_workbench.model import SpecProjectionError
from workbench_mcp import service

_INSTRUCTIONS = """\
Work on a workbench case starts with one call: next_step(project). It runs the
case's graph in Execution Kernel and returns the step to take. Do not look for
the kernel, a script or the phase yourself first. An `error` there means stop
and report it: do not go around the kernel with a direct command. An unknown
project name comes back with the known ones. Edits are then made in a checkout
of the canonical ref, as `step.action` and `step.read` say.

Read-only gateway over the Spec Workbench — the design corpus BEHIND the
factory's specifications. The factory MCP answers "what does the spec say and
which instrument may patch it"; this gateway answers "why does the spec say
that, and was it decided deliberately".

Position in the diagnostic chain: after the factory's spec_diagnostics has
named the addresses a change would touch, and BEFORE operations.json is
written, ask design_provenance for each touched name. A non-empty `decisions`
list or a waiver means the current shape is design intent with a recorded
reason: engage the decision (or its owner) in the change rationale, or stop
the change — do not patch it as if it were a bug.

Every answer is computed on a temporary read-only worktree of the project's
canonical ref, never on a working checkout: a dirty local branch does not
change these answers.

Writing a module's State 7 notes: the rules are SPEC_STANDARD — read them with
spec_standard (no section: index and contents; then §2 and §15 and whatever
else the index points to); module_slice says what the module is. A value with
a home is written as its
address, a value without one stops the module with a structure request — never
as prose. Before writing a value, ask find_value_homes; before an address,
resolve_data_address; before stating "there is no home", find_absence (its
digests go into the request); before handing a note in, check_note_draft —
it applies the State 7 gate's checks of one note and the lint the writing
environment accepts notes by; it is required, not the measure of a note.
module_notes gives the notes to rewrite.

Authority stays with the design-state documents; these tools project them. If
a tool and a document disagree, the document is right and the tool has a bug:
report the discrepancy instead of following the tool.
"""

mcp = FastMCP("spec-workbench", instructions=_INSTRUCTIONS)

_REPO_ROOT = authoring_pipeline.find_repo_root(Path(__file__).resolve().parent)
service.adopt_session_factory_root()

_ERRORS = (
    authoring_pipeline.AuthoringPipelineError,
    project_navigation.NavigationError,
    ResolverUnavailable,
    SpecProjectionError,
    OSError,
    ValueError,
)


def _known_cases() -> list[str]:
    try:
        return [row["id"] for row in service.list_cases(_REPO_ROOT)["cases"]]
    except _ERRORS:
        return []


@mcp.tool()
def list_workbench_cases() -> dict[str, Any]:
    """Curated workbench projects with canonical refs, current stage, and the
    factory project each case targets (from 90_factory_target.json).

    Use this first to translate a factory project name (e.g. "Cabinet_web")
    into its workbench case (e.g. "cabinet-web-backend").
    """
    try:
        return service.list_cases(_REPO_ROOT)
    except _ERRORS as exc:
        return {"error": str(exc)}


@mcp.tool()
def next_step(project: str) -> dict[str, Any]:
    """START HERE to work on a workbench case: the next step, confirmed by a
    run of Execution Kernel on the project's canonical ref.

    `kernel` names the checkout and commit that ran, the graph and its step.
    `status` "confirmed" means both name the same step; "no_graph",
    "graph_closed" and "not_compared" say why the step is the direct rule's
    alone. `step` holds the phase, the action that closes it, what
    to read, and the first findings (`findings_total` counts all of them;
    workbench_state gives the rest and the whole-case diagnosis).

    With `error` there is no step: the kernel is missing, failed or disagrees.
    Report it and stop; do not replace the kernel with a direct command.
    """
    try:
        answer = authoring_pipeline.project_step(_REPO_ROOT, project)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}
    answer["gateway_commit"] = service._git_out(_REPO_ROOT, "rev-parse", "--short", "HEAD")
    return answer


@mcp.tool()
def workbench_state(project: str) -> dict[str, Any]:
    """Current authoring state of one workbench case: canonical ref, the first
    not-ready design phase, and why it is not ready.

    `authoring.factory` names the Factory checkout whose checks were read and
    `gateway_commit` the workbench commit answering: compare both with the
    line you work on.

    `authoring.accepted_line_warning`, when set, says the case is not on the
    specification its Factory project accepted: stop and report it, the rest of
    the answer describes an outdated case.

    `authoring.diagnosis` is the whole case beside that phase: what every
    check of the standard leaves open per owning state, what could not be
    checked, and the Factory's spec check (design_diagnose in brief). The
    phase is only the first unmet transition; a later state can be far from
    closed while it waits. Read both before deciding the next step.

    `authoring.delegation` names a worker's task and the command that prints
    it; the task itself is too long for an answer.

    The returned action's shell command is withheld deliberately: it assumes a
    materialized checkout this gateway owns. Authoring remains explicit
    repository work on the canonical project branch.
    """
    try:
        answer = authoring_pipeline.project_next(_REPO_ROOT, project, with_diagnosis=True)
        if answer["authoring"].get("delegation"):
            answer["authoring"] = authoring_pipeline.brief_delegation(answer["authoring"], answer["project"]["path"])
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}
    answer["gateway_commit"] = service._git_out(_REPO_ROOT, "rev-parse", "--short", "HEAD")
    return answer


@mcp.tool()
def design_provenance(project: str, name: str) -> dict[str, Any]:
    """Where one name came from: the accepted design decisions that own or
    consume it (with their authored body), its State 6 surface entry, trace
    ownership, closure-gap waivers touching it, and the notes scoped to it.

    Decisions come from decision headings and from the numbered decisions a
    case records under a "Decision(s) ..." heading (60_contracts.md). A
    numbered decision that does not name it but names one of its model's
    fields in backticks is listed in `field_decisions` with the fields it
    names: read it, a common field name also matches other models.

    Call this for every name a contemplated spec change would touch. When
    `deliberate_design_signals` is true, the current shape was decided on
    purpose: the change rationale must engage those decisions, or the change
    should stop.
    """
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.provenance(case_root, name)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def closure_diagnostics(project: str) -> dict[str, Any]:
    """Closure-gap fuses over the assembled case — gap classes, not symptoms —
    split into open findings and deliberately waived ones (with reasons), plus
    the State 6 contract warnings.

    A waived finding is a recorded decision: treat it as design intent. An open
    finding names the defect class; the fix belongs at the class level.
    """
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.closure(case_root)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def notes_language(project: str, scope: str | None = None) -> dict[str, Any]:
    """The notes-language findings the factory's pre-generation gate will apply,
    computed against the same assembled specification, before export.

    Pass `scope` (a function or module name) to filter findings to one name.
    """
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.notes_language(case_root, scope)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def design_context(project: str, location: str, radius: int = 6) -> dict[str, Any]:
    """Authored design text around one PATH:LINE location (as returned by
    design_provenance), with the indexed item that owns the line.

    This is the bounded reader for design documents: prefer it over asking for
    whole files.
    """
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.design_context(case_root, location, radius)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def resolve_data_address(project: str, address: str) -> dict[str, Any]:
    """M1: whether one data address, written as in a note (`= models.X`,
    `= rules.…`, `= config.…`, `the imported X constant`), is a legal node —
    the Factory resolver's verdict (status legal / unresolved / illegal, code,
    message; for a legal node its kind, canonical JSON and sha256)."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.resolve_address(case_root, address)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def find_value_homes(project: str, value: str) -> dict[str, Any]:
    """M2: where a literal (`30`, `"21.00"`, `personal_data`) is declared.
    `homes_reaching_code` are the homes a note may name instead of the
    literal; none means the value has no home: stop with a structure request."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.value_homes(case_root, value)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def find_enum_lookup(project: str, source: str, target: str) -> dict[str, Any]:
    """Find provider tables that select by one source enum and return a target enum field."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (view, case_root):
            # The form calls must open the author's checkout, not this materialized copy.
            return {**enum_lookup.find_enum_lookup(case_root, source, target, shown_case="CASE"),
                    "resolved_ref": view.resolved_ref}
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def find_absence(project: str, terms: list[str]) -> dict[str, Any]:
    """M4: where each term (`timeout`, `retry`, `ceiling`) occurs as a key or
    value in models / config / rules / contracts, and the sha256 of each
    namespace looked through — the `absence` a structure request must carry."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.absence(case_root, terms)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def module_notes(project: str, module: str) -> dict[str, Any]:
    """M6: the callables of one module and its authored notes (path, line,
    scope, class, text) — the notes to rewrite, not to add beside."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.module_notes(case_root, module)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def check_note_draft(project: str, note: str) -> dict[str, Any]:
    """M3 with verdicts: one draft note `<scope>: [CLASS] prose` through the
    State 7 gate's checks of one note (scope, class, stub, references; from
    standard_version 3 the Factory's resolver, L1) and the writing
    environment's lint — L2 literal with a home, L3 uncovered data signal,
    L4 restated enumeration, L5 prose shared with another module. `clean` is
    false while any finding blocks. Whether every callable has a positive
    note is a property of the whole module, checked when notes are accepted."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.check_note_draft(case_root, note)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def spec_standard(project: str, section: str | None = None) -> dict[str, Any]:
    """SPEC_STANDARD, the rules a note is written by, in its own words.
    Without `section`: the quick index (where to start for a task) and the
    table of contents. With `section`: that section and its subsections — by
    number (`§2`, `15.2`, `15.3.1`) or by a part of an unnumbered heading's
    title (`Что включать в notes`)."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.spec_standard(case_root, section)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


@mcp.tool()
def module_slice(project: str, module: str) -> dict[str, Any]:
    """What one module is, for the agent writing its State 7 notes: its
    callables with signatures, the models those signatures name (fields and
    members), what the design says the module does (responsibility,
    capabilities, flows, public operations, obligations), and its open
    structure requests. Values are not here: ask find_value_homes."""
    try:
        with authoring_pipeline.materialized_project(_REPO_ROOT, project) as (_, case_root):
            return service.module_slice(case_root, module)
    except _ERRORS as exc:
        return {"error": str(exc), "known_cases": _known_cases()}


if __name__ == "__main__":
    mcp.run()
