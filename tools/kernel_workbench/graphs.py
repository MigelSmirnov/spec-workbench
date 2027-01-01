"""The graphs a shadow run can compose, and how each side obtains a node's result."""
from __future__ import annotations

import hashlib
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from assembly_workbench.model import CHECK_ORDER
from kernel_workbench import adapter
from kernel_workbench.model import check_result, encode, tree_digest
from notes_workbench import scenarios

TOOLS_ROOT = adapter.TOOLS_ROOT
DECISION = "next"


@dataclass(frozen=True)
class Graph:
    flow: str
    purpose: str
    nodes: tuple[str, ...]
    direct: Callable[..., dict[str, Any]]
    """The result as the Workbench's own functions give it, in the CLI process."""
    served: Callable[..., dict[str, Any]]
    """The result behind the operation the graph invokes."""
    snapshot: Callable[[Path], str]
    tools: Callable[[], str]
    decide: Callable[..., dict[str, Any]] | None = None
    scenarios: dict[tuple[str, str], str] = field(default_factory=dict)
    """(node, branch it names) -> the graph entered then and skipped otherwise. A scenario has none of its own."""

    def entered(self, results: dict[str, dict[str, Any]]) -> dict[str, "Graph"]:
        """Branch -> its graph, for the scenarios these results enter."""
        return {branch: GRAPHS[name] for (node, branch), name in self.scenarios.items()
                if results.get(node, {}).get(adapter.BRANCH) == branch}


def scenario_decision(branch: str) -> str:
    """The name a scenario's own decision has among the results of the graph that enters it."""
    return f"{branch}_{DECISION}"


def answered(decision: dict[str, Any], scenarios: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The step to take: the decision's own, or that of the scenario it enters."""
    return scenarios.get(decision["action"], decision)


def _python_tools() -> str:
    return tree_digest(TOOLS_ROOT, "*.py")


def _notes_tools() -> str:
    return hashlib.sha256(encode([_python_tools(), adapter.DESCRIPTIONS.read_text(encoding="utf-8")])).hexdigest()


def _notes_snapshot(case: Path) -> str:
    """The case, and what the notes tools read around it: the base revision and the authoring sequence."""
    def git(*args: str) -> str:
        proc = subprocess.run(["git", "-C", str(case), *args], capture_output=True, text=True)
        return proc.stdout.strip() if proc.returncode == 0 else ""

    sequence = next((path for parent in case.resolve().parents
                     if (path := parent / "skills/spec-authoring/authoring_sequence.json").is_file()), None)
    return hashlib.sha256(encode([tree_digest(case), git("rev-parse", "HEAD"),
                                  sequence.read_text(encoding="utf-8") if sequence else ""])).hexdigest()


def _notes_direct(case: Path, name: str, *, factory_root: Path | None, snapshot: str, tools: str) -> dict[str, Any]:
    from notes_workbench import gate, propagation
    from spec_projection_workbench import verify

    call = {"projection_verify": verify, "notes_gate": gate.coverage,
            "notes_propagated": lambda project: propagation.propagate(
                project, base_ref=propagation.LAST_SYNC, write=False),
            **{step: lambda project, step=step: scenarios.report(project, step)
               for item in scenarios.WITH_STEPS.values() for step in item.steps}}[name]
    try:
        report = call(case)
    except (ValueError, OSError):  # what the commands answer with exit 2 and no report
        return adapter.failure(name, "no_report", snapshot=snapshot, tools=tools)
    return adapter.reduce_report(name, adapter.load_operations()[name], report, snapshot=snapshot, tools=tools)


def _notes_served(case: Path, name: str, *, factory_root: Path | None, snapshot: str, tools: str) -> dict[str, Any]:
    return adapter.run_operation(case, name, adapter.load_operations()[name], factory_root=factory_root,
                                 snapshot=snapshot, tools=tools)


def _state0_direct(case: Path, name: str, *, factory_root: Path | None, snapshot: str, tools: str) -> dict[str, Any]:
    if name in DELEGATED_STEPS:
        import state2_gate
        try:
            report = state2_gate.status(case, name)
        except (ValueError, OSError):
            return adapter.failure(name, "no_report", snapshot=snapshot, tools=tools)
        return adapter.reduce_report(name, adapter.load_operations()[name], report, snapshot=snapshot, tools=tools)
    import design_state0

    import design_research
    import factory_claims
    import run_diagnosis
    import source_ledger
    import state_gate
    import tests_author
    import tests_plan
    import tests_surface
    from research_workbench import service as research

    call = {"state0_frame": design_state0.check, "state0_round": design_state0.round_report,
            "tests_plan": tests_plan.status, "tests_surface": tests_surface.status,
            "tests_author": tests_author.status, "run_diagnosis": run_diagnosis.status,
            **{step: lambda project, step=step: factory_claims.status(project, step) for step in factory_claims.STEPS},
            **{f"state{state}_sources": lambda project, state=state: source_ledger.status(project, state)
               for state in source_ledger.STATES},
            **{f"state{state}_research": lambda project, state=state: research.status(project, state)
               for state in research.STATES},
            **{f"state{state}_round": lambda project, state=state: design_research.round_report(project, state)
               for state in design_research.ROUND_STATES if state},
            **{f"state{state}_form": lambda project, state=state: state_gate.check(project, state)
               for state in state_gate.ITEMS}}[name]
    try:
        report = call(case)
    except (ValueError, OSError):
        return adapter.failure(name, "no_report", snapshot=snapshot, tools=tools)
    return adapter.reduce_report(name, adapter.load_operations()[name], report, snapshot=snapshot, tools=tools)


def _decide(order: tuple[str, ...]) -> Callable[..., dict[str, Any]]:
    """The first step of ``order`` that is not ready and what closes it."""
    def decide(results: dict[str, dict[str, Any]], *, snapshot: str, tools: str) -> dict[str, Any]:
        operations = adapter.load_operations()
        step, action, codes = "", "none", {}
        for name in order:
            result = results[name]
            if not result["ready"]:
                step, codes = name, result["codes"]
                if result["outcome"] == "error":
                    action = "repair_tool_run"
                elif adapter.BRANCH in result:
                    action = operations[name][adapter.BRANCH]["actions"][result[adapter.BRANCH]]
                else:
                    action = operations[name]["action_on_findings" if result["errors"] else "action"]
                break
        return {"check": DECISION, "snapshot": snapshot, "tools": tools, "outcome": "reported", "ready": not step,
                "step": step, "action": action, "codes": codes}
    return decide


def first_open(case: Path, order: tuple[str, ...]) -> dict[str, Any]:
    """What the graph over ``order`` decides, asking no step after the first open one."""
    bound, results = {"snapshot": "", "tools": ""}, {}
    for name in order:
        results[name] = _state0_direct(case, name, factory_root=None, **bound)
        if not results[name]["ready"]:
            break
    return _decide(tuple(results))(results, **bound)


def delegated_step(case: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    """The first open step of delegated State 2, decided by the graph's own rule, and the step's report."""
    import state2_gate

    decision = first_open(case, DELEGATED_STEPS)
    return decision, {} if decision["ready"] or decision["action"] == "repair_tool_run" else \
        state2_gate.status(case, decision["step"])


def scenario_step(case: Path, branch: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """What a scenario of the notes decides, by its graph's own rule, and the findings of that step."""
    bound, reports = {"snapshot": "", "tools": ""}, scenarios.reports(case, branch)
    graph = GRAPHS[GRAPHS["notes"].scenarios["notes_gate", branch]]
    decision = graph.decide({name: adapter.reduce_report(name, adapter.load_operations()[name], reports[name], **bound)
                             for name in graph.nodes}, **bound)
    return decision, reports[decision["step"]]["findings"] if decision["step"] else []


def _notes_decide(results: dict[str, dict[str, Any]], *, snapshot: str, tools: str) -> dict[str, Any]:
    """The order matters: the notes gate skips its data lint while the sources do
    not project, so its green counts only after ``projection_verify``.
    """
    return _decide(NOTES_ORDER)(results, snapshot=snapshot, tools=tools)


NOTES_ORDER = ("projection_verify", "notes_gate", "notes_propagated")
# The form of the frame first: a frame the gate refuses is one the rounds cannot see.
# then the research, where the case declares its sources: a round on an unresearched text asks about inventions.
STATE0_ORDER = ("state0_frame", "state0_sources", "state0_research", "state0_round")
# Delegated State 2: a sound draft, then its questions one after another, then the revision that takes the answers in.
# The text is current before research or rounds on it; what they ask starts at the question steps again.
DELEGATED_STEPS = ("state2_receipt", "state2_draft", "state2_route", "state2_review", "state2_owner",
                   "state2_delegation")
LATER_STATE_ORDERS = {
    1: ("state1_form", "state1_sources", "state1_research", "state1_round"),
    2: (*DELEGATED_STEPS, "state2_form", "state2_sources", "state2_research", "state2_round"),
}
# A repair that begins in an earlier state: a later state is asked only once every state before it is closed,
# because an edit of an earlier text reopens the units of the later ones that read it.
REPAIR_ORDER = (*STATE0_ORDER, *LATER_STATE_ORDERS[1], *LATER_STATE_ORDERS[2])
# The same route carried on through the modules, the flows and the public operations. The form of a state comes
# before its round, as in State 0; a rule that opens again is named before any module. State 6 is exact and asks no
# round; the notes after it have a graph of their own.
DESIGN_ORDER = (*REPAIR_ORDER, *(f"state{state}_{step}" for state in (3, 4, 5) for step in ("form", "round")),
                "state6_form")
# The tests' own room. It begins once State 2 is written in its form and goes on beside the main route, never in it.
TESTS_ORDER = ("state2_form", "tests_plan", "tests_surface", "tests_author", "run_diagnosis")
# What the Factory proved the specification does not say. Beside the main route, like the tests: it stops nothing there.
CLAIMS_ORDER = ("claims_placed", "claims_corrected")
GRAPHS = {
    "assembly": Graph("assembly_checks", "Spec Workbench assembly checks", tuple(CHECK_ORDER),
                      check_result, check_result, tree_digest, _python_tools),
    "notes": Graph("notes_readiness", "Whether the State 7 notes are ready for a question round", NOTES_ORDER,
                   _notes_direct, _notes_served, _notes_snapshot, _notes_tools, _notes_decide,
                   {("notes_gate", branch): f"notes_{branch}" for branch in scenarios.WITH_STEPS}),
    # what State 6 lacks for a note: the author asks for it, State 6 makes it, the note is written on it
    **{f"notes_{branch}": Graph(f"notes_{branch}", f"What gives a callable {item.needs} its notes ask for", item.steps,
                                _notes_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(item.steps))
       for branch, item in scenarios.WITH_STEPS.items()},
    "state0": Graph("state0_readiness", "Whether the State 0 product frame is ready for the owner's acceptance",
                    STATE0_ORDER, _state0_direct, _notes_served, _notes_snapshot, _notes_tools,
                    _decide(STATE0_ORDER)),
    **{f"state{state}": Graph(f"state{state}_readiness",
                              f"Whether State {state} is written in its form, researched and closed by its question rounds", order,
                              _state0_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(order))
       for state, order in LATER_STATE_ORDERS.items()},
    "repair": Graph("states_0_2_repair", "What a repair reaching States 0 to 2 has to do next", REPAIR_ORDER,
                    _state0_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(REPAIR_ORDER)),
    "design": Graph("states_0_6_design", "What a change reaching States 0 to 6 has to do next", DESIGN_ORDER,
                    _state0_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(DESIGN_ORDER)),
    "tests": Graph("tests_room", "Whether every accepted decision says what its tests have to show", TESTS_ORDER,
                   _state0_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(TESTS_ORDER)),
    "claims": Graph("factory_claims", "Whether every gap the Factory proved is corrected in the state that owns it",
                    CLAIMS_ORDER, _state0_direct, _notes_served, _notes_snapshot, _notes_tools, _decide(CLAIMS_ORDER)),
}
