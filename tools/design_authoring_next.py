#!/usr/bin/env python3
"""Generic deterministic authoring sequencer for one materialized project case.

This module is the pipeline API. The repository-level ``tools/authoring.py`` CLI
resolves a logical project/ref and calls ``next_step`` on a temporary worktree.
Future MCP transport must call the same API rather than reimplementing routing.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

import accepted_line
import design_decision_witness
from imports_workbench import service as imports_closure
from imports_workbench.model import ImportsError
import design_emitter_binding
import design_index
import design_lint
import design_record_construction
import design_semantic_handoff
import source_ledger
import design_behavior_checks
import design_router_context
import design_stage3
import design_state0
import state_forms
import decision_route
import state2_delegation
import design_model_cards as cards
import design_stage4
import design_stage5
import design_stage6_contracts
import design_stage6_data
import design_trace
import transition
from notes_workbench import gate as notes_gate, scenarios
from questions_workbench import documents as question_documents
from research_workbench import service as research
from questions_workbench import service as question_rounds
from persistence_workbench import authoring as persistence_authoring
from router_workbench import authoring as router_authoring
from router_workbench.model import (
    CATALOG_FILE as ROUTER_CLOSURE_FILE,
    CATALOG_SCHEMA as ROUTER_CLOSURE_SCHEMA,
    RouterClosureError,
)
from router_workbench.slice import exposure_boundary

SCHEMA = "spec_workbench_authoring_next.v2"
ROOT = Path(__file__).resolve().parents[1]
SEQUENCE_FILE = ROOT / "skills" / "spec-authoring" / "authoring_sequence.json"
STATE_RE = re.compile(r"\bState\s+(\d+)\b", re.IGNORECASE)


class AuthoringSequenceError(RuntimeError):
    pass


def load_sequence() -> dict[str, Any]:
    try:
        payload = json.loads(SEQUENCE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AuthoringSequenceError(f"cannot load authoring sequence: {exc}") from exc
    if payload.get("schema_version") != "spec_workbench_authoring_sequence.v2":
        raise AuthoringSequenceError("unsupported authoring sequence schema")
    if not isinstance(payload.get("phases"), list):
        raise AuthoringSequenceError("authoring sequence must contain phases")
    return payload


def _phase(sequence: dict[str, Any], phase_id: str) -> dict[str, Any]:
    for phase in sequence["phases"]:
        if phase.get("id") == phase_id:
            return phase
    raise AuthoringSequenceError(f"unknown authoring phase {phase_id!r}")


def _command(tool: str, project_text: str, args: list[str]) -> str:
    return shlex.join(["python", tool, project_text, *args])


def _action(
    sequence: dict[str, Any],
    phase_id: str,
    project_text: str,
    *,
    use_next: bool = False,
) -> dict[str, Any] | None:
    phase = _phase(sequence, phase_id)
    tool = phase.get("gate_tool") or phase.get("inspect_tool")
    if not tool:
        return None
    configured = phase.get("next_tool_args") if use_next else phase.get("gate_args", [])
    args = list(configured or [])
    if not phase.get("json_default") and "--json" not in args:
        args.append("--json")
    return {
        "tool": tool,
        "args": [project_text, *args],
        "command": _command(tool, project_text, args),
    }


def _read(sequence: dict[str, Any], phase_id: str) -> list[dict[str, str]]:
    """Phase-scoped methodology reading list.

    The sequence owns which documents apply to a phase, so an agent reads what
    the pipeline returns instead of a global "read first" list.
    """
    phase = _phase(sequence, phase_id)
    result: list[dict[str, str]] = []
    for doc in phase.get("docs", []):
        entry = {"path": str(doc["path"])}
        if doc.get("section"):
            entry["section"] = str(doc["section"])
        if doc.get("why"):
            entry["why"] = str(doc["why"])
        result.append(entry)
    return result


def _result(
    *,
    sequence: dict[str, Any],
    project: Path,
    project_text: str,
    phase: str,
    blocked: bool,
    reason: str,
    summary: dict[str, Any] | None = None,
    findings: list[dict[str, Any]] | None = None,
    use_next: bool = False,
    **extra: Any,
) -> dict[str, Any]:
    payload = {
        "schema_version": SCHEMA,
        "sequence_schema_version": sequence["schema_version"],
        "project_root": project.resolve().name,
        "phase": phase,
        "blocked": blocked,
        # the kernel graph that leads through this phase (authoring_sequence.json), if one does
        "graph": _phase(sequence, phase).get("graph"),
        "reason": reason,
        "action": _action(sequence, phase, project_text, use_next=use_next),
        "purpose": str(_phase(sequence, phase).get("purpose") or ""),
        "read": _read(sequence, phase),
        # the tool that changes what this phase judges (authoring_sequence.json edit_tool)
        "edit_tool": _phase(sequence, phase).get("edit_tool"),
        "ask": [str(item) for item in _phase(sequence, phase).get("questions") or []],
        "question_round": _question_round(sequence, phase, project_text),
        # how the state is written, and what is not decided in it (authoring_sequence.json later)
        "form": state_forms.example(_phase(sequence, phase).get("semantic_state")),
        "later": list(_phase(sequence, phase).get("later") or []),
        "author_guidance": question_rounds.author_guidance(_phase(sequence, phase).get("semantic_state")) if _phase(sequence, phase).get("question_scope") else [],
        "layer": transition.layer(sequence, phase),
        "carried_dispositions": _carried_dispositions(project, _phase(sequence, phase)),
        "owner_sources": _owner_sources(project, _phase(sequence, phase), project_text),
        "summary": summary or {},
        "findings": findings or [],
    }
    if phase == "state1_models" and cards.required(project):
        payload["edit_tool"] = cards.TOOL
        payload["form"] = None
        payload["model_cards"] = cards.instructions(project, project_text)
        payload["author_guidance"] = [payload["model_cards"]["instruction"], *payload["author_guidance"]]
    if phase == "state2_rules_decisions" and state2_delegation.required(project):
        payload["edit_tool"] = "tools/state2_delegation.py"
    payload.update(extra)
    return payload


def _owner_sources(project: Path, phase: dict[str, Any], project_text: str) -> dict[str, Any] | None:
    """What the owner gave the case and this state still has to answer: named before the state is written."""
    state = phase.get("semantic_state")
    if state not in source_ledger.STATES or not phase.get("question_scope"):
        return None
    report = source_ledger.status(project, state)
    due = [] if report["dormant"] else [item["message"] for item in report["findings"]]
    if not due and not report["dormant"] and not report["ready"]:
        due = [f"{item['key']}: {item['why']}." for item in source_ledger.owed(project, state)]
    return {"due": due, "read": f"python tools/source_ledger.py open {project_text} --state {state}" if due else None}


def _carried_dispositions(project: Path, phase: dict[str, Any]) -> dict[str, Any]:
    """What authors carried on by a topic's disposition (owner decision
    2026-11-08, #147): the items received by this phase's state, and how many
    wait at each later layer (`design_questions.py carried` lists them)."""
    items = question_rounds.carried_items(project)
    state = phase.get("semantic_state")
    waiting: dict[str, int] = {}
    for item in items:
        target = f"state{item['to']}" if isinstance(item["to"], int) else str(item["to"])
        waiting[target] = waiting.get(target, 0) + 1
    return {"received": [i for i in items if state is not None and i["to"] == state], "by_layer": waiting}


def _question_round(sequence: dict[str, Any], phase: str, project_text: str) -> str | None:
    """The command that asks the generator's own model what this state leaves open."""
    entry = _phase(sequence, phase)
    if not entry.get("question_scope"):
        return None
    return f"python tools/design_questions.py ask {project_text} --state {entry['semantic_state']}"


def _transition_stop(sequence: dict[str, Any], project: Path, project_text: str, phase: str) -> dict[str, Any] | None:
    """The phase's gate passed: now what closes at this transition (TRANSITION_PROTOCOL.md).

    Its own checks and every obligation an earlier layer carried here. A result
    that is not closed or carried stops the chain at this phase, so a gate
    that could not see its inputs never reads as a pass.
    """
    report = transition.run_phase(project, phase, sequence)
    if report["ready"]:
        return None
    stopped = [r for r in report["results"] if transition.blocking(r)]
    names = ", ".join(f"{r['check']} ({r['outcome']}, from {r['from']})" for r in stopped)
    payload = _result(
        sequence=sequence, project=project, project_text=project_text,
        phase=phase, blocked=True,
        reason=(f"The {phase} gate passed, but what closes at this transition does not: {names}. "
                "not_checked is not a pass; a workbench_gap is routed to the Workbench, never repaired by "
                "changing the design's behaviour."),
        summary=report["summary"], findings=report["findings"],
    )
    payload["action"] = {"tool": "tools/transition.py", "args": [project_text, "--phase", phase, "--json"],
                         "command": _command("tools/transition.py", project_text, ["--phase", phase, "--json"])}
    payload["transition_results"] = report["results"]
    open_findings = [item for r in stopped for item in r.get("findings") or [] if item.get("severity") == "error"]
    if open_findings and all(item.get("judgeable") for item in open_findings):
        payload["action"] = _named_action("questions.judge_checks", "tools/design_questions.py",
                                          ["judge-checks", project_text])
    return payload


def _lint_findings(report: object) -> list[dict[str, Any]]:
    return [asdict(item) for item in getattr(report, "findings", ())]


def _has_state_source(project: Path, state: int) -> bool:
    """Whether the case holds a document of the state; a mention of the state in another text is none."""
    if state == 0:
        return bool(design_state0.frame_documents(project)) or (project / "01_product_boundary.md").is_file() or any(
            state_forms._titled(path) == 0 for path in project.glob("*.md"))
    return bool(state_forms.documents(project, state))


def _rounds_owed(sequence: dict[str, Any], project: Path, phase: str) -> list[int]:
    """The states before this one whose texts are written and whose question rounds are not closed."""
    here = _phase(sequence, phase).get("semantic_state")
    if here is None or (project / "global_spec.json").is_file():
        return []
    return [state for state in range(min(int(here), 6))
            if any(found == state for found, _ in question_documents.design_documents(project, state))
            and not question_rounds.status(project, state)["closed"]]


def _frame_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any]:
    """A frame in its form: the round, then the topics, then the owner."""
    rounds = design_state0.round_report(project)
    owed = [item["code"] for item in rounds["findings"]]
    if rounds["closed"]:
        reason = ("The State 0 frame passes its form gate and its question rounds are closed. The owner accepts it: "
                  "show them what it decides and its open questions; starting a State 1 source is the explicit "
                  "transition out of State 0.")
    elif owed:
        reason = ("The last question round of State 0 left topics to the author: repair contradictions in the text and "
                  "dispose of the rest (python tools/design_questions.py status, dispose). A topic of a later state is "
                  "carried there, not answered here.")
    else:
        reason = ("The State 0 frame passes its form gate; what it says is asked by its question round. The round asks "
                  "a model: agree on it with the owner. Then dispose of the topics; one of a later state is carried "
                  "there, not answered here.")
    result = _result(sequence=sequence, project=project, project_text=project_text, phase="state0_product_frame",
                     blocked=False, reason=reason, findings=rounds["findings"],
                     summary={"manual_review_required": True, "rounds_closed": rounds["closed"], "state": 0})
    if rounds["closed"] or owed:
        result["question_round"] = None
    if cards.required(project):
        result["model_cards"] = cards.instructions(project, project_text)
        result["then"] = "After the owner accepts State 0: " + result["model_cards"]["instruction"]
        return result
    form = state_forms.example(1)
    result["then"] = (f"when the owner accepts the frame, start State 1: write {form['file']} as {form['example']} "
                      "is written")
    return result


def _unread_step(sequence: dict[str, Any], project: Path, project_text: str, phase: str,
                 items: int) -> dict[str, Any] | None:
    """The state has a text the tools do not see: said before "author it" and before any round.

    An assembled case is not sent back for a heading beside items that are read.
    """
    state = int(_phase(sequence, phase)["semantic_state"])
    if items and (project / "global_spec.json").is_file():
        return None
    findings = state_forms.check(project, state)
    if not findings:
        return None
    result = _result(
        sequence=sequence, project=project, project_text=project_text, phase=phase, blocked=True,
        reason=(f"State {state} has a text the tools do not read, so no gate and no question round sees it. "
                "Give it the form of the state before anything else."),
        summary={"errors": len(findings), "items_read": items}, findings=findings)
    result["question_round"] = None
    return result


def _late_step(sequence, project, project_text, previous):
    """Re-read current assembly and review evidence, never infer completion from a file."""
    if not (project / "global_spec.json").is_file():
        return previous
    from spec_projection_workbench import verify as projection_verify
    from assembly_workbench import verify as assembly_verify
    from factory_admission_workbench import check as admission_check
    from factory_admission_workbench.service import _review_check, _target_identity_check
    import factory_binding

    def result(phase, blocked, reason, tool, args, **extra):
        return _result(sequence=sequence, project=project, project_text=project_text,
                       phase=phase, blocked=blocked, reason=reason,
                       action={"tool": tool, "args": args, "command": shlex.join(["python", tool, *args])},
                       **extra)

    try:
        projection = projection_verify(project)
    except (ValueError, OSError, RuntimeError) as exc:
        return result("state8_assembly", True, f"Projection could not be verified: {exc}",
                      "tools/design_spec_projection.py", [project_text, "--verify"])
    if projection["ready"] and not projection["in_sync"]:
        tool, args, reason = NOTES_SYNC["projection.apply"]
        step = result("state8_assembly", True, reason + ".", tool, [project_text, *args], summary=projection["summary"])
        step["action"]["operation"] = "projection.apply"
        return step
    if not projection["ready"]:
        return result("state8_assembly", True, "The assembled specification is not in sync with its sources.",
                      "tools/design_spec_projection.py", [project_text, "--plan"],
                      summary=projection["summary"], findings=projection["findings"])
    binding = factory_binding.describe()
    if binding["status"] != "bound":
        return _result(sequence=sequence, project=project, project_text=project_text,
                       phase="state8_assembly", blocked=True,
                       reason="Select the intended Factory checkout before verifying assembly; unbound is not rejected.",
                       action=None, factory=binding)
    factory = Path(binding["root"])
    try:
        assembly = assembly_verify(project, factory_root=factory)
    except (ValueError, OSError, RuntimeError) as exc:
        return result("state8_assembly", True, f"Assembly could not be verified: {exc}",
                      "tools/design_assembly.py", [project_text, "--factory-root", str(factory), "--json"])
    if not assembly["ready"]:
        return result("state8_assembly", True, "Current assembly checks are not ready.",
                      "tools/design_assembly.py", [project_text, "--factory-root", str(factory), "--json"],
                      summary=assembly["summary"], assembly_checks=assembly["checks"])
    try:
        review = _review_check(project)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError) as exc:
        return result("stage8_1_module_review", True, f"Review ledger could not be verified: {exc}",
                      "tools/design_module_review.py", [project_text, "--list"])
    if review.status != "PASS":
        evidence = review.evidence
        changed = evidence.get("changed_modules") or []
        if changed and not evidence.get("not_passed"):
            # The ledger is closed and only slice hashes moved: the refresh
            # re-stamps them through the structural review and refuses on a
            # block. It is not the semantic review of a changed generated
            # module; that is its State 7 round, recorded in semantic_evidence.
            reason = (
                f"{review.summary} Stale slice hashes: {', '.join(changed)}. After the State 7 "
                "rounds on the changed generated modules, refresh the ledger (it refuses on a "
                "structural block) and record those rounds in semantic_evidence."
            )
            return result("stage8_1_module_review", True, reason,
                          "tools/design_module_review.py", ["refresh", project_text],
                          review=review.to_dict())
        modules = changed or evidence.get("not_passed") or []
        args = [project_text, "--module", modules[0], "--slice"] if modules else [project_text, "--list"]
        return result("stage8_1_module_review", True, review.summary,
                      "tools/design_module_review.py", args, review=review.to_dict())
    target_file = project / "90_factory_target.json"
    try:
        target = json.loads(target_file.read_text(encoding="utf-8"))["factory_project"]
        if not isinstance(target, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", target):
            raise ValueError("invalid Factory project")
        target_check = _target_identity_check(project, target)
        if target_check.status != "PASS":
            raise ValueError(target_check.summary)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _result(sequence=sequence, project=project, project_text=project_text,
                       phase="stage9_factory_admission", blocked=True,
                       reason=f"Resolve the pinned Factory target first: {exc}", action=None)
    import authoring_pipeline
    root = authoring_pipeline.find_repo_root(project)
    args = [project_text, "--project", target, "--factory-root", str(factory), "--json"]
    try:
        report = admission_check(workbench_root=root, source=project / "global_spec.json",
                                 project=target, factory_root=factory, case_root=project)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError) as exc:
        return result("stage9_factory_admission", True, f"Admission could not be verified: {exc}",
                      "tools/design_factory_admission.py", args, factory=binding)
    fa007 = next((item for item in report["checks"] if item.get("id") == "FA007"), {})
    # replacing an accepted spec is explicit; a first export creates the project
    replaces = (fa007.get("evidence") or {}).get("action") not in (None, "create")
    export_args = ["--case", project.name, "--project", target, "--factory-root", str(factory),
                   "--workbench-root", str(root), *(["--update-existing"] if replaces else []), "--fresh-worktree"]
    if not report["ready"]:
        blocks = sorted(item["id"] for item in report["checks"] if item["status"] == "BLOCK")
        if blocks == ["FA008"]:
            # only the Factory checkout is dirty: a fresh worktree of origin/main is the clean Factory
            return result("stage9_factory_admission", True,
                          "Only FA008 blocks: the selected Factory checkout is dirty. Check admission in a fresh "
                          "worktree of origin/main (export_to_factory.py --fresh-worktree), which leaves the "
                          "checkout as it is.",
                          "tools/export_to_factory.py", [*export_args, "--check"], summary=report["summary"],
                          admission_checks=report["checks"], factory=binding)
        reason = "Factory admission is blocked on the selected checkout."
        if "FA008" in blocks:
            reason += (" FA008 (dirty Factory checkout) needs no cleaning: export_to_factory.py --fresh-worktree "
                       "exports from a fresh worktree of origin/main once the other blocks are resolved.")
        return result("stage9_factory_admission", True, reason,
                      "tools/design_factory_admission.py", args, summary=report["summary"],
                      admission_checks=report["checks"], factory=binding)
    target_result = next((item for item in report["checks"] if item["id"] == "FA007"), {})
    if target_result.get("evidence", {}).get("action") == "noop":
        return _result(sequence=sequence, project=project, project_text=project_text,
                       phase="stage9_factory_admission", blocked=False,
                       reason="Admission is ready and the exact specification already has accepted Factory lineage.",
                       action=None, factory=binding, admission=report["summary"])
    # Export is never executed here. The author sees and runs the command.
    relative = project.relative_to(root)
    if relative.parts != ("examples", project.name) or not Path(project_text).is_absolute():
        return _result(sequence=sequence, project=project, project_text=project_text,
                       phase="stage9_factory_admission", blocked=False,
                       reason="Admission is ready; export requires the canonical examples/<case> checkout.",
                       action=None, factory=binding, admission=report["summary"])
    return result("stage9_factory_admission", False,
                  "Admission is ready; explicitly export into a fresh worktree of origin/main, then commit, push "
                  "and open the Factory pull request as the export prints. verification_impact lists the Factory "
                  "verification files that name what this export changes: update them before verify.",
                  "tools/export_to_factory.py", export_args,
                  summary=report["summary"], factory=binding,
                  verification_impact=_verification_impact(factory, target, project))


def _verification_impact(factory: Path, target: str, project: Path) -> dict[str, Any]:
    """Advice for the export step: which Factory verification files name what changes (never a gate)."""
    import verification_impact
    try:
        structure = json.loads((factory / "project_index" / "structure.json").read_text(encoding="utf-8"))
        project_root = factory / structure["projects_dir"] / target
        canonical = project_root / structure["files"]["global_spec"]
        previous = json.loads(canonical.read_text(encoding="utf-8")) if canonical.is_file() else {}
        current = json.loads((project / "global_spec.json").read_text(encoding="utf-8"))
        return verification_impact.impact(factory, target, project_root,
                                          previous if isinstance(previous, dict) else {}, current)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {"schema_version": verification_impact.SCHEMA, "status": "unavailable", "reason": str(exc),
                "changed": {}, "files": []}


def _sources_step(sequence: dict[str, Any], project: Path, project_text: str, phase: str,
                  report: dict[str, Any]) -> dict[str, Any]:
    """Something the owner gave the case has no place in it: said before the state is researched or asked."""
    state, waits = report["state"], not report["findings"]
    if waits:
        reason = (f"{report['summary']['unchecked']} decision(s) or requirement(s) of the owner were not checked against "
                  "the texts. The check asks a model once for each: agree on it with the owner.")
    elif any(item["code"] != "SOURCE-OPEN" for item in report["findings"]):
        reason = report["findings"][0]["message"]
    else:
        reason = (f"{report['summary']['due']} decision(s) or requirement(s) of the owner have no place yet. Write each "
                  "into the state, or say what became of it (source_ledger.py set).")
    result = _result(sequence=sequence, project=project, project_text=project_text, phase=phase, blocked=True,
                     reason=reason, summary={"state": state, **report["summary"]}, findings=report["findings"],
                     question_round=None)
    result["action"] = _named_action("sources.check" if waits else "settle_sources", "tools/source_ledger.py",
                                     ["check" if waits else "open", project_text, "--state", str(state)])
    return result


def _research_step(sequence: dict[str, Any], project: Path, project_text: str,
                   reached: dict[str, Any]) -> dict[str, Any] | None:
    """The earliest state whose declared research was never run, when the chain has reached it.

    A case declares its sources to be researched (RESEARCH.md); one that declares none owes nothing. The research
    comes before the state's question round: a round on a text that states what the owner never decided asks about
    the author's inventions. A state whose own gate blocks is repaired first, and a state its rounds closed owes none.
    """
    order = [phase["id"] for phase in sequence["phases"]]
    for state in research.STATES:
        phase = next((item["id"] for item in sequence["phases"]
                      if item.get("semantic_state") == state and item.get("question_scope")), None)
        if phase is None or order.index(phase) > order.index(reached["phase"]):
            continue
        if phase == reached["phase"] and reached["blocked"]:
            return None
        if source_ledger.documents(project, state):
            sources = source_ledger.status(project, state)
            if not sources["ready"]:
                return _sources_step(sequence, project, project_text, phase, sources)
        if not research.owed(project, state) or question_rounds.status(project, state)["closed"]:
            continue
        result = _result(
            sequence=sequence, project=project, project_text=project_text, phase=phase, blocked=True,
            reason=(f"State {state} declares sources ({research.SOURCES_FILE}) and was never researched against them. "
                    "Research it before its question round: the research tells what the owner decided from what the "
                    "text adds, and lists the questions that are the owner's. It asks a model: agree on it with the "
                    "owner."),
            summary={"state": state, "manual_review_required": True}, question_round=None)
        result["action"] = _named_action("research.run", "tools/design_research.py",
                                         ["run", project_text, "--state", str(state)])
        return result
    return None


def next_step(project: Path, *, display_path: str | None = None, with_diagnosis: bool = False) -> dict[str, Any]:
    """Return the first not-ready phase for one materialized project case.

    The phase is the first transition that does not hold; it says nothing of
    what is open elsewhere. ``with_diagnosis`` adds ``diagnosis``: every check
    of the standard and the Factory's validator at once (design_diagnose), so
    an author who follows the phases one by one still sees the whole case.
    """
    project = project.resolve()
    if not project.is_dir():
        raise AuthoringSequenceError(f"project directory not found: {project}")
    sequence = load_sequence()
    project_text = display_path or project.as_posix()
    step = _promoted_states_step(sequence, project, project_text)
    if step is None:
        step = _post_state5_step(sequence, project, project_text)
        question = _question_gate(sequence, project, project_text, step["phase"])
        step = question or step
        if question is None and step["phase"] == "state8_assembly":
            step = _late_step(sequence, project, project_text, step)
    step = _research_step(sequence, project, project_text, step) or step
    owed = _rounds_owed(load_sequence(), project, step["phase"])
    if owed:
        step["rounds_owed"] = owed
    accepted = accepted_line.compare(project)
    if accepted is not None:
        step["accepted_line"] = accepted
        step["accepted_line_warning"] = accepted_line.line(accepted)
    if with_diagnosis:
        step["diagnosis"] = diagnosis(project, project_text)
    return step


def diagnosis(project: Path, project_text: str) -> dict[str, Any]:
    """The design_diagnose report of the case in brief: what is open per owning
    state and the Factory's spec check. A diagnosis that cannot run is an
    ``error`` with its reason, never a missing field: no picture is not a clean one."""
    command = shlex.join(["python", "tools/design_diagnose.py", "--case", project_text])
    try:
        import design_diagnose

        report = design_diagnose.diagnose(project, "case")
    except Exception as exc:  # the phase still stands; the gap in the picture is said
        return {"outcome": "error", "reason": f"{type(exc).__name__}: {exc}", "command": command}
    open_by_owner = {owner: max(row["open"].values()) for owner, row in report["summary"].items()
                     if any(row["open"].values())}
    unchecked = {owner: [*row["not_checkable"], *row["error"]] for owner, row in report["summary"].items()
                 if row["not_checkable"] or row["error"]}
    spec_check = report["factory"]["spec"]
    factory = {"outcome": spec_check.get("outcome"), "errors": spec_check.get("errors", 0)}
    if spec_check.get("reason"):
        factory["reason"] = spec_check["reason"]
    clean = not open_by_owner and not unchecked and factory["outcome"] == "closed"
    return {"outcome": "closed" if clean else "open", "open": open_by_owner, "unchecked": unchecked,
            "factory_spec": factory, "command": command}


def diagnosis_line(payload: dict[str, Any]) -> str | None:
    found = payload.get("diagnosis")
    if not isinstance(found, dict):
        return None
    if found["outcome"] == "error":
        return f"diagnosis: error — {found['reason']}; the whole picture is unknown: {found['command']}"
    factory = found["factory_spec"]
    parts = [f"{owner} {count}" for owner, count in found["open"].items()]
    parts += [f"{owner} not checked ({', '.join(checks)})" for owner, checks in found["unchecked"].items()]
    if factory["outcome"] == "open":
        parts.append(f"Factory spec check {factory['errors']} error(s)")
    elif factory["outcome"] != "closed":
        parts.append(f"Factory spec check {factory['outcome']}" + (f" ({factory['reason']})" if factory.get("reason") else ""))
    if not parts:
        return "diagnosis: closed — every check of the standard and the Factory spec check"
    return f"diagnosis: open — {' · '.join(parts)}; see: {found['command']}"


NOTES_SYNC = {
    "projection.apply": ("tools/design_spec_projection.py", ["--apply"],
                         "global_spec.json is behind the closed design: project it"),
    "notes.propagate": ("tools/design_notes.py", ["--propagate", "--base-ref", "last-sync"],
                        "Changed notes of 80_notes.md are not in global_spec.json: propagate them"),
    "resolve_propagation_findings": ("tools/design_notes.py",
                                     ["--propagate", "--base-ref", "last-sync", "--check", "--json"],
                                     "The changed notes cannot be carried into global_spec.json unambiguously: "
                                     "resolve the findings of the check"),
}
# what a tool may do by itself: deterministic, repeatable, and refused by the tool when it is not safe
PERFORMABLE = frozenset({"projection.apply", "notes.propagate"})
# what a model answers; asked only when the author says so (authoring.py local PROJECT advance --rounds)
MODEL_STEPS = frozenset({"questions.ask", "questions.judge_checks", "notes.judge", "research.run", "sources.check"})


def _named_action(operation: str, tool: str, args: list[str]) -> dict[str, Any]:
    return {"tool": tool, "args": args, "operation": operation, "command": shlex.join(["python", tool, *args])}


_AUTHOR_TASK = ("tools/design_notes.py", "{project}", "--module", "{module}", "--author-prompt")
# action of a State 7 scenario -> the phase whose work it is, the command that opens it, why
SCENARIO_ACTIONS = {
    "request_input_form": ("state7_notes", _AUTHOR_TASK,
                           "The inputs of {scopes} are a form the specification does not hold: the module's author "
                           "returns a structure request with value_kind input_form."),
    "make_input_form": ("pre_contract_structured_data_closure",
                        ("tools/design_notes.py", "{project}", "--author-requests"),
                        "The form of the input of {scopes} is requested: make it in State 6, one model per kind of input "
                        "under a discriminated_union, and give it to the contract; then the notes are written on the new "
                        "signature."),
    "request_table": ("state7_notes", _AUTHOR_TASK,
                      "The notes of {scopes} write out a correspondence or a category of members, whose home is a table: "
                      "the module's author names the table that holds it, or returns a structure request with value_kind "
                      "mapping or allow_list."),
    "make_table": ("pre_contract_structured_data_closure", ("tools/design_data_room.py", "{project}", "list"),
                   "The table {scopes} needs is requested: make it in the data room (create, preview, apply; "
                   "design_enum_map.py for member to member), and declare its import for the module."),
    "name_table": ("state7_notes", _AUTHOR_TASK,
                   "State 6 changed since {scopes} asked for a table: the module's author names the table in the notes in "
                   "place of the data, or asks again if the change was another one."),
    "request_constant": ("state7_notes", _AUTHOR_TASK,
                         "The notes of {scopes} write a value the code reads, whose home is a constant: the module's "
                         "author returns a structure request for it (threshold, path, rate, coefficient, allow_list or "
                         "other), together with whatever else the module lacks."),
    "make_constant": ("pre_contract_structured_data_closure", ("tools/design_data_room.py", "{project}", "list"),
                      "The constant {scopes} needs is requested: make it in the data room (set_constant, preview, "
                      "apply), and declare its import for the module."),
    "name_constant": ("state7_notes", _AUTHOR_TASK,
                      "State 6 changed since {scopes} asked for a constant: the module's author names the constant in the "
                      "notes in place of the value, or asks again if the change was another one."),
}


def _notes_scenario_step(sequence: dict[str, Any], project: Path, project_text: str,
                         notes: dict[str, Any]) -> dict[str, Any] | None:
    """The step of the scenario the notes gate calls for (notes_workbench.scenarios); None: the author's own work.

    The choice and the step are the notes graph's own rule, so this answer and the kernel's are one.
    """
    scenario = notes["scenario"]
    common = {"sequence": sequence, "project": project, "project_text": project_text, "blocked": True,
              "router_allowed": True, "persistence_allowed": True, "graph": "notes"}
    if scenario == scenarios.JUDGE:
        missing = sum(item.get("judgement") == "missing" for item in notes["findings"])
        return _result(**common, phase="state7_notes", summary=notes["summary"], findings=notes["findings"],
                       reason=f"Only suspicions of the notes lint block the notes; {missing} are not judged yet.",
                       action=_named_action("notes.judge", "tools/design_notes_judge.py", ["judge", project_text]))
    if scenario == scenarios.CONFIRM:
        return _result(**common, phase="state7_notes", summary=notes["summary"], findings=notes["findings"],
                       reason=f"The judge found {notes['summary']['blocks']} suspicion(s) of the notes lint to be no "
                              "data; the owner confirms them.",
                       action=_named_action("notes.confirm", "tools/design_notes_judge.py", ["confirm", project_text]))
    if scenario not in scenarios.WITH_STEPS:
        return None
    from kernel_workbench.graphs import scenario_step

    decision, findings = scenario_step(project, scenario)
    if decision["action"] not in SCENARIO_ACTIONS:
        return None
    phase, command, reason = SCENARIO_ACTIONS[decision["action"]]
    scopes = sorted({item["scope"] for item in findings})
    fill = {"project": project_text, "module": str(findings[0]["module"]), "scopes": ", ".join(scopes)}
    tool, *args = [part.format(**fill) for part in command]
    reason = reason.format(**fill)
    for item in findings:
        if item.get("ports"):
            reason += (f" {item['scope']} takes {', '.join(item['ports'])}, a port, which cannot be a field of a model: "
                       "split it into one operation for each kind of input, from the state that declares the operation.")
    return _result(**common, phase=phase, findings=findings, reason=reason,
                   summary={"state": 7, "scenario": scenario, "step": decision["step"], "scopes": scopes},
                   action=_named_action(decision["action"], tool, args))


def _notes_sync_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """Bring global_spec.json up to the design before State 7 is asked on the prompts built from it.

    The rule is the notes graph's own (kernel_workbench.graphs), so this answer and the kernel's are one
    rule. The notes gate is ready here: the chain has passed it. A projection its sources block is left
    to the phases that close them.
    """
    if not (project / "global_spec.json").is_file():
        return None
    from kernel_workbench.graphs import GRAPHS

    graph, bound = GRAPHS["notes"], {"snapshot": "", "tools": ""}
    results = {name: graph.direct(project, name, factory_root=None, **bound)
               for name in graph.nodes if name != "notes_gate"}
    decision = graph.decide({**results, "notes_gate": {"ready": True}}, **bound)
    if decision["action"] not in NOTES_SYNC:
        return None
    tool, args, reason = NOTES_SYNC[decision["action"]]
    result = _result(sequence=sequence, project=project, project_text=project_text,
                     phase="state7_notes", blocked=True, reason=reason + ".",
                     summary={"state": 7, "step": decision["step"], "codes": decision["codes"]})
    result["action"] = _named_action(decision["action"], tool, [project_text, *args])
    result["question_round"] = None  # not before the specification holds the design
    return result


def _question_gate(sequence: dict[str, Any], project: Path, project_text: str, reached: str) -> dict[str, Any] | None:
    """The first state whose question round is not closed on its current texts.

    Once the chain is past State 5, every state with a question_scope whose own
    phase the chain has passed, and that has a document, must be closed on the
    texts it has now (QUESTIONS.md). A document the state holds without a
    heading that names it stops the chain too: unnamed, it would be skipped. A late edit — Cabinet Kernel decisions 25
    and 26 rewrote States 3–7 after their rounds — reopens the units it touched,
    and the chain stops at the earliest such state instead of assembling.
    """
    order = [phase["id"] for phase in sequence["phases"]]
    reached_at = order.index(reached)
    for phase in sequence["phases"]:
        if not phase.get("question_scope") or order.index(phase["id"]) >= reached_at:
            continue
        state = int(phase["semantic_state"])
        unnamed = question_documents.unnamed_state_document(project, state)
        if unnamed is not None:
            return _result(
                sequence=sequence, project=project, project_text=project_text,
                phase=phase["id"], blocked=True,
                reason=question_documents.unnamed_state_reason(unnamed, state) + ".",
                summary={"state": state, "unnamed_document": unnamed.name},
            )
        if not any(found == state for found, _ in question_documents.design_documents(project, state)):
            continue
        if phase["id"] == "state7_notes":
            sync = _notes_sync_step(sequence, project, project_text)
            if sync is not None:
                return sync
        status = question_rounds.status(project, state)
        if status["closed"]:
            continue
        since = status.get("closed_at")
        command = [
            "python", "tools/design_questions.py", "ask", project_text, "--state", str(state),
            *(["--since", since] if since else []),
        ]
        if not status.get("needs_round") and status.get("awaiting_disposition"):
            # one round per change: the text did not change, the author disposes of the topics
            command = ["python", "tools/design_questions.py", "status", project_text, "--state", str(state), "--json"]
        result = _result(
            sequence=sequence, project=project, project_text=project_text,
            phase=phase["id"], blocked=True,
            reason=(f"State {state} is not closed by its question rounds on its current texts: {status['reason']}. "
                    "Close it before anything after State 5 proceeds."),
            summary={
                "state": state,
                "round": status.get("round"),
                "units": status.get("units"),
                "open_units": status.get("open_units", []),
                "changed_units": status.get("changed_units", []),
                "needs_round": status.get("needs_round", []),
                "contradictions": status.get("contradictions", {}),
                "awaiting_disposition": status.get("awaiting_disposition", {}),
                "closed_at": since,
            },
            question_round=shlex.join(command),
        )
        result["action"] = {"tool": command[1], "args": command[2:], "command": shlex.join(command)}
        if state == 2 and state2_delegation.required(project):
            if status.get("contradictions") and not status.get("needs_round"):
                return _state2_write(project, project_text, result)
            if status.get("awaiting_disposition"):
                result["repair_action"] = _named_action(
                    "delegate.repair", "tools/state2_delegation.py", ["issue", project_text, "--repair"])
                result["author_guidance"].insert(0, "For a fix, delegate the revision with repair_action.")
        if status.get("open_units") and (status.get("needs_round") or "needs_round" not in status):
            result["action"]["operation"] = "questions.ask"
        return result
    return None


def _state2_write(project: Path, project_text: str, step: dict[str, Any]) -> dict[str, Any]:
    """Route both the first draft and a failed draft to a separate worker."""
    if not state2_delegation.required(project):
        return step
    repair = (project / state2_delegation.RECEIPT).exists()
    try:
        task = state2_delegation.issue(project, repair=repair)
    except (ValueError, OSError) as exc:
        step.update(blocked=True, question_round=None,
                    action=_named_action("delegate.verify", "tools/state2_delegation.py", ["verify", project_text]),
                    reason=f"Restore valid State 2 inputs and receipt history before delegation: {exc}")
        return step
    action = _named_action(task["operation"], "tools/state2_delegation.py",
                           ["issue", project_text, *(["--repair"] if repair else [])])
    step.update(blocked=True, action=action, delegation=task, question_round=None,
                reason="Delegate State 2 to a separate worker before writing. " + step["reason"])
    return step


QUESTION_STEPS = {
    "decision.route": ([], "Classify the pending State 2 questions by the state that owns them. It asks a model: agree on it "
                           "with the owner."),
    "decision.review": (["--review"], "An earlier state or no clear one owns some questions: have them judged on the "
                                      "case's evidence. It asks a model: agree on it with the owner."),
    "decision.hold": (["--status"], "The judge could not settle some questions. Resolve the evidence at its source or "
                                    "bind the owner's decision. No reopening is authorized."),
    "owner.answer": (["--owner"], "Ask the owner to resolve the State 2 questions, record the decisions in an owner "
                                  "source and bind each question to its decision with tools/decision_answer.py."),
}


def _delegated_state2_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """What the State 2 graph names before the research, with what is needed to do it.

    The order and the action are the graph's own (kernel_workbench.graphs), so a step added there is named here.
    """
    from kernel_workbench.graphs import delegated_step

    decision, report = delegated_step(project)
    if decision["ready"]:
        return None
    action, findings = decision["action"], report.get("findings", [])
    extra: dict[str, Any] = {}
    reason = findings[0]["message"] if findings else f"The step {decision['step']} gave no report."
    if action in QUESTION_STEPS:
        reason = QUESTION_STEPS[action][1]
    if action == "owner.answer":
        extra["owner_questions"] = decision_route.owner_questions(project)
    step = _result(sequence=sequence, project=project, project_text=project_text, phase="state2_rules_decisions",
                   blocked=True, question_round=None, reason=reason, findings=findings,
                   summary={"state": 2, "step": decision["step"], "codes": decision["codes"]}, **extra)
    if action in QUESTION_STEPS:
        step["action"] = _named_action(action, "tools/decision_route.py", [project_text, *QUESTION_STEPS[action][0]])
        step["decision_routes"] = decision_route.reviewed(project)[0]
        return step
    if action.startswith("delegate."):
        return _state2_write(project, project_text, step)
    step["action"] = _named_action(action, "tools/state2_gate.py", [project_text, "--step", decision["step"]])
    return step


def _promoted_states_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """State 0-5 chain; returns None once every promoted state gate is ready."""
    if not _has_state_source(project, 0):
        return _result(
            sequence=sequence,
            project=project,
            project_text=project_text,
            phase="state0_product_frame",
            blocked=False,
            reason="Author the State 0 product frame before deterministic model work.",
        )

    state1_source = _has_state_source(project, 1)
    try:
        state1 = design_lint.lint_project(project, state=1)
    except design_lint.DesignLintError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state1_models", blocked=True,
            reason=f"State 1 could not be inspected deterministically: {exc}",
        )
    s1 = state1.summary
    if s1.models == 0 and not state1_source:
        frame = design_state0.check(project)
        if not frame["ready"]:
            return _result(
                sequence=sequence, project=project, project_text=project_text,
                phase="state0_product_frame", blocked=True,
                reason=("The State 0 product frame is not written as one. Repair its form findings before "
                        "any question round or owner acceptance: until then the rounds cannot see the frame."),
                summary={"errors": frame["summary"]["errors"], "frame": frame["frame"]},
                findings=frame["findings"],
            )
        return _frame_step(sequence, project, project_text)
    unread = _unread_step(sequence, project, project_text, "state1_models", s1.models)
    if unread is not None:
        return unread
    if s1.models == 0 or s1.errors:
        if s1.models == 0 and state1_source:
            reason = "State 1 source exists but is not indexed as canonical models; normalize or migrate its model structure."
        else:
            reason = "Repair deterministic State 1 model findings."
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state1_models", blocked=bool(s1.errors), reason=reason,
            summary={"models": s1.models, "errors": s1.errors, "warnings": s1.warnings},
            findings=_lint_findings(state1),
        )

    if state2_delegation.required(project):
        step = _delegated_state2_step(sequence, project, project_text)
        if step is not None:
            return step
    state2_source = _has_state_source(project, 2)
    try:
        state2 = design_lint.lint_project(project, state=2)
    except design_lint.DesignLintError as exc:
        step = _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state2_rules_decisions", blocked=True,
            reason=f"State 2 could not be inspected deterministically: {exc}",
        )
        return _state2_write(project, project_text, step)
    s2 = state2.summary
    unread = _unread_step(sequence, project, project_text, "state2_rules_decisions", s2.decisions)
    if unread is not None:
        return _state2_write(project, project_text, unread)
    if s2.decisions == 0 or s2.errors:
        if s2.decisions == 0 and state2_source:
            reason = "State 2 source exists but has no indexed accepted decisions; normalize or migrate its decision structure."
        elif s2.decisions == 0:
            reason = "Author indexed State 2 accepted decisions."
        else:
            reason = "Repair deterministic State 2/security findings."
        step = _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state2_rules_decisions", blocked=bool(s2.errors), reason=reason,
            summary={"decisions": s2.decisions, "errors": s2.errors, "warnings": s2.warnings},
            findings=_lint_findings(state2),
        )
        return _state2_write(project, project_text, step)

    stop = _transition_stop(sequence, project, project_text, "state2_rules_decisions")
    if stop is not None:
        return stop

    state3 = design_stage3.lint(project)
    s3 = state3["summary"]
    unread = _unread_step(sequence, project, project_text, "state3_module_responsibilities", s3["modules"])
    if unread is not None:
        return unread
    if not s3["modules"] or s3["errors"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state3_module_responsibilities", blocked=bool(s3["errors"]),
            reason=("Author State 3 module responsibilities." if not s3["modules"] else "Repair deterministic State 3 module findings."),
            summary=s3, findings=state3["findings"],
        )

    trace_path = project / design_trace.DEFAULT_TRACE_FILE
    if not trace_path.is_file():
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state2_to_state3_trace", blocked=False,
            reason="Create the explicit State 2 -> State 3 ownership trace before flows.",
        )
    try:
        trace = design_trace.analyze(project)
    except (design_trace.DesignTraceError, json.JSONDecodeError, ValueError) as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state2_to_state3_trace", blocked=True,
            reason=f"Repair the State 2 -> State 3 trace: {exc}",
        )
    if trace["summary"]["errors"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state2_to_state3_trace", blocked=True,
            reason="Repair ownership/disposition trace findings before State 4.",
            summary=trace["summary"], findings=trace["findings"],
        )

    state4 = design_stage4.lint(project)
    s4 = state4["summary"]
    unread = _unread_step(sequence, project, project_text, "state4_reviewed_flows", s4["flows"])
    if unread is not None:
        return unread
    if not s4["flows"] or s4["errors"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state4_reviewed_flows", blocked=bool(s4["errors"]),
            reason=("Author reviewed State 4 flows." if not s4["flows"] else "Repair deterministic State 4 flow findings."),
            summary=s4, findings=state4["findings"],
        )
    if (project / design_stage4.DEFAULT_PLAN_FILE).is_file():
        coverage4 = design_stage4.coverage(project)
        c4 = coverage4["summary"]
        if c4["invalid_plan_refs"] or c4["remaining"]:
            return _result(
                sequence=sequence, project=project, project_text=project_text,
                phase="state4_reviewed_flows", blocked=bool(c4["invalid_plan_refs"]),
                reason="Complete the explicit State 4 flow plan.", summary=c4, use_next=True,
            )

    stop = _transition_stop(sequence, project, project_text, "state4_reviewed_flows")
    if stop is not None:
        return stop

    state5 = design_stage5.lint(project)
    s5 = state5["summary"]
    unread = _unread_step(sequence, project, project_text, "state5_public_module_operations", s5["operations"])
    if unread is not None:
        return unread
    if not s5["operations"] or s5["errors"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state5_public_module_operations", blocked=bool(s5["errors"]),
            reason=("Author State 5 public module operations." if not s5["operations"] else "Repair deterministic State 5 public-operation findings."),
            summary=s5, findings=state5["findings"],
        )
    if (project / design_stage5.DEFAULT_PLAN_FILE).is_file():
        coverage5 = design_stage5.coverage(project)
        c5 = coverage5["summary"]
        if c5["invalid_refs"] or c5["remaining"]:
            return _result(
                sequence=sequence, project=project, project_text=project_text,
                phase="state5_public_module_operations", blocked=bool(c5["invalid_refs"]),
                reason="Complete the explicit State 5 operation plan.", summary=c5, use_next=True,
            )

    return None


def _router_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """Router Closure and router context, or None when the case needs no router.

    Both router phases are conditional on rules.http_router_backend being used
    (authoring_sequence.json). A case with no router artifact whose State 5
    exposure names no external operation has no HTTP route to close, so both
    phases are skipped rather than closed by an empty artifact.
    """
    has_router_artifact = (project / ROUTER_CLOSURE_FILE).is_file() or (
        project / design_router_context.FILE
    ).is_file()
    if not (project / ROUTER_CLOSURE_FILE).is_file():
        try:
            external = list(exposure_boundary(project).external)
        except RouterClosureError as exc:
            return _result(
                sequence=sequence, project=project, project_text=project_text,
                phase="deterministic_http_router_closure", blocked=True,
                reason=f"Router Closure cannot start: {exc}",
                summary={"closure_exists": False, "errors": 1},
                unresolved_operations=[],
                router_allowed=True, persistence_allowed=True,
            )
        if not external and not has_router_artifact:
            return None
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_closure", blocked=False,
            reason=(
                "Canonical contracts are ready. Author the per-route Router Closure "
                f"{ROUTER_CLOSURE_FILE} for the externally exposed operations: start it as "
                f'{{"schema_version": "{ROUTER_CLOSURE_SCHEMA}", "items": []}} and close one operation at a time.'
            ),
            summary={"closure_exists": False, "external_operations": len(external)},
            unresolved_operations=external,
            router_allowed=True, persistence_allowed=True,
        )
    try:
        router = router_authoring.coverage(project)
    except RouterClosureError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_closure", blocked=True,
            reason=f"Router Closure could not be inspected deterministically: {exc}",
            summary={"closure_exists": True, "errors": 1},
            unresolved_operations=[],
            router_allowed=True, persistence_allowed=True,
        )
    if not router["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_closure", blocked=bool(router["summary"]["errors"]),
            reason="Canonical contracts are ready; per-route Router Closure may now bind transport semantics and must validate them against State 6.",
            summary=router["summary"],
            unresolved_operations=router["unresolved_operations"],
            router_allowed=True, persistence_allowed=True,
        )

    if not (project / design_router_context.FILE).is_file():
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_context_closure", blocked=False,
            reason=(
                "Per-route closure is ready. Author the global deterministic HTTP "
                f"wiring/auth/error policy {design_router_context.FILE}."
            ),
            summary={"context_exists": False},
            unresolved_topics=[],
            router_allowed=True, persistence_allowed=True,
        )
    try:
        context = design_router_context.coverage(project)
    except design_router_context.RouterContextError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_context_closure", blocked=True,
            reason=f"Router context could not be inspected deterministically: {exc}",
            summary={"context_exists": True, "errors": 1},
            unresolved_topics=[],
            router_allowed=True, persistence_allowed=True,
        )
    if not context["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_http_router_context_closure", blocked=bool(context["summary"]["errors"]),
            reason="Per-route closure is ready, but global deterministic HTTP wiring/auth/error policy is not yet closed.",
            summary=context["summary"],
            unresolved_topics=context["unresolved_topics"],
            router_allowed=True, persistence_allowed=True,
        )
    return None


def _semantic_handoff_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """Stage 7.1; None when the case declares no semantic test handoff or it is closed.

    Stage 9 admission (FA006) and the export refuse a declared handoff that is not
    semantic_closed; the sequencer names it here, where the work is done.
    """
    report = design_semantic_handoff.coverage(project)
    if report["summary"]["handoff_ready"]:
        return None
    return _result(
        sequence=sequence, project=project, project_text=project_text,
        phase="stage7_1_semantic_handoff", blocked=True,
        reason=(
            f"The case declares a semantic runtime-test handoff ({report['manifest']}) that is not closed: "
            "review each test against its accepted decision as STAGE_7_1_SEMANTIC_HANDOFF.md, "
            "\"Handoff result\", requires, and mark the manifest semantic_closed only when every flow meets it. "
            "Export and Stage 9 admission refuse it until then."
        ),
        summary=report["summary"], findings=report["findings"],
        router_allowed=False, persistence_allowed=False,
    )


def _behavior_checks_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """The behavior_checks_closure phase; None once every candidate is decided.

    The Factory's properties and determinism gate is required and blocking; it
    checks only what the specification decides. A function the Factory can call
    from its contract and that nothing decides is a gap OTK finds only after the
    whole route has run (design_behavior_checks.py).
    """
    report = design_behavior_checks.coverage(project)
    if report["summary"]["handoff_ready"]:
        return None
    return _result(
        sequence=sequence, project=project, project_text=project_text,
        phase="behavior_checks_closure", blocked=True,
        reason=(
            "Every function the Factory can call from its contract alone is decided: determinism true or false "
            "in 60_data_closure.json (SPEC_STANDARD 14), or an exclusion in "
            f"{design_behavior_checks.CLOSURE_FILE} with a closed reason: the state its answer depends on, inputs "
            "the Factory cannot build, or a result that compares by identity. Decide each one the "
            "findings name from its notes, then project the data closure into global_spec.json."
        ),
        summary=report["summary"], findings=report["findings"],
        router_allowed=False, persistence_allowed=False,
    )


def _imports_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """The imports_closure phase; None once every candidate is decided.

    imports.module_internal is projected from the author's decisions; State 8
    cannot be reached while a candidate is undecided (IMPORTS_WORKBENCH.md §9).
    """
    try:
        imports = imports_closure.coverage(project)
    except ImportsError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="imports_closure", blocked=True,
            reason=f"The imports closure cannot read the case: {exc}",
            summary={"errors": 1},
            router_allowed=False, persistence_allowed=False,
        )
    if not imports["summary"]["handoff_ready"]:
        table_missing = any(item["code"] == "imports_table_missing" for item in imports["findings"])
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="imports_closure", blocked=not table_missing,
            reason=(
                "Every project symbol an operation or module names directly is a decision of the author: "
                "run tools/design_imports.py <case> --draft, accept each candidate with how and why it is "
                "used or reject it with a reason, and rerun the draft until nothing is pending."
                if table_missing else
                "The imports closure is not closed: decide every pending candidate, refresh stale scopes and "
                "settle what the accepted code says, before anything is assembled."
            ),
            summary=imports["summary"], findings=imports["findings"],
            router_allowed=False, persistence_allowed=False,
        )
    return None


def closures_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any] | None:
    """The first open closure between State 5 and the notes; None when all of them hold."""
    data_path = project / design_stage6_data.DEFAULT_FILE
    if not data_path.is_file():
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="pre_contract_structured_data_closure", blocked=False,
            reason=(
                "State 5 is closed. Author the pre-contract structured-data closure "
                f"{design_stage6_data.DEFAULT_FILE} before exact contracts."
            ),
            summary={"closure_exists": False},
        )
    try:
        data = design_stage6_data.lint(project)
    except ValueError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="pre_contract_structured_data_closure", blocked=True,
            reason=f"Structured data closure could not be inspected deterministically: {exc}",
            summary={"closure_exists": True, "errors": 1},
        )
    if data["summary"]["errors"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="pre_contract_structured_data_closure", blocked=True,
            reason="Structured data closure has deterministic errors that must be repaired before State 6 contracts.",
            summary=data["summary"],
        )

    contract_plan = project / design_stage6_contracts.DEFAULT_PLAN_FILE
    contract_catalog = project / design_stage6_contracts.DEFAULT_CATALOG_FILE
    if not contract_plan.is_file() or not contract_catalog.is_file():
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state6_exact_contracts", blocked=False,
            reason=(
                "Pre-contract structured data is closed. Author the State 6 function inventory "
                f"({design_stage6_contracts.DEFAULT_PLAN_FILE}) and exact signature catalog "
                f"({design_stage6_contracts.DEFAULT_CATALOG_FILE})."
            ),
            summary={
                "plan_exists": contract_plan.is_file(),
                "catalog_exists": contract_catalog.is_file(),
            },
            unresolved_functions=[],
            router_allowed=False,
            persistence_allowed=False,
        )

    try:
        contracts = design_stage6_contracts.handoff(project)
    except design_stage6_contracts.DesignStage6ContractsError as exc:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state6_exact_contracts", blocked=True,
            reason=f"State 6 contracts could not be inspected deterministically: {exc}",
            summary={"errors": 1},
            unresolved_functions=[],
            router_allowed=False,
            persistence_allowed=False,
        )
    if not contracts["ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state6_exact_contracts", blocked=False,
            reason="State 6 owns canonical Python signatures and must close before deterministic backend closure.",
            summary=contracts["summary"],
            findings=transition.classify(project, list(contracts.get("findings") or [])),
            unresolved_functions=contracts["unresolved_functions"],
            router_allowed=False, persistence_allowed=False,
        )
    stop = _transition_stop(sequence, project, project_text, "state6_exact_contracts")
    if stop is not None:
        return stop

    # Conditional on rules.record_construction_backend: a case without the
    # closure file declares no record builder and skips the phase.
    constructions = design_record_construction.coverage(project)
    if constructions["summary"]["enabled"] and not constructions["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_record_construction_closure",
            blocked=bool(constructions["summary"]["blocks"]),
            reason=(
                "Canonical contracts are ready; the record constructions in "
                f"{design_record_construction.CLOSURE_FILE} must close against the State 1 models and the "
                "State 6 builder contracts (RC001-RC015) and be marked closed before Notes."
            ),
            summary=constructions["summary"], findings=constructions["findings"],
            router_allowed=False, persistence_allowed=False,
        )

    persistence = persistence_authoring.coverage(project)
    if not persistence["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_persistence_closure", blocked=bool(persistence["summary"]["errors"]),
            reason="Canonical contracts are ready; the enabled persistence_backend/v2 closure must bind repository ownership and methods to State 6 before Notes.",
            summary=persistence["summary"], findings=persistence["findings"],
            router_allowed=True, persistence_allowed=True,
        )

    router_step = _router_step(sequence, project, project_text)
    if router_step is not None:
        return router_step

    binding = design_emitter_binding.coverage(project)
    if not binding["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="deterministic_backend_binding", blocked=True,
            reason="A local port implementation has no registered deterministic backend; each finding carries the factory catalog card with the exact IR form to author (or directs to building the capability first).",
            summary=binding["summary"], findings=binding["findings"],
            router_allowed=True, persistence_allowed=True,
        )

    return None


def _post_state5_step(sequence: dict[str, Any], project: Path, project_text: str) -> dict[str, Any]:
    """Post-State-5 chain: data closure -> contracts -> backend closures -> notes -> assembly."""
    open_closure = closures_step(sequence, project, project_text)
    if open_closure is not None:
        return open_closure

    notes = notes_gate.coverage(project)
    if not notes["summary"]["handoff_ready"]:
        only_missing = notes["findings"] and all(item["code"] == "missing_notes_file" for item in notes["findings"])
        scenario = _notes_scenario_step(sequence, project, project_text, notes)
        if scenario is not None:
            return scenario
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="state7_notes",
            blocked=False if only_missing else bool(notes["summary"]["blocks"] or notes["summary"]["reviews"]),
            reason="Deterministic backend closures are closed; author State 7 notes and resolve all address/class/reference, cross-note consistency, and semantic-stub findings before handoff.",
            summary=notes["summary"], findings=notes["findings"],
            router_allowed=True, persistence_allowed=True,
        )

    stop = _transition_stop(sequence, project, project_text, "state7_notes")
    if stop is not None:
        return stop

    witnesses = design_decision_witness.coverage(project)
    if not witnesses["summary"]["handoff_ready"]:
        return _result(
            sequence=sequence, project=project, project_text=project_text,
            phase="decision_witness_resolution", blocked=True,
            reason=(
                "Accepted decisions declare formal invariants that nothing mechanical enforces, or claim a "
                "witness that does not exist. A decision without a verified witness is undecided: name a "
                "verification check or [TEST_EVIDENCE] note for each before anything is assembled."
            ),
            summary=witnesses["summary"], findings=witnesses["findings"],
            router_allowed=False, persistence_allowed=False,
        )

    semantic_step = _semantic_handoff_step(sequence, project, project_text)
    if semantic_step is not None:
        return semantic_step

    behavior_step = _behavior_checks_step(sequence, project, project_text)
    if behavior_step is not None:
        return behavior_step

    imports_step = _imports_step(sequence, project, project_text)
    if imports_step is not None:
        return imports_step

    return _result(
        sequence=sequence, project=project, project_text=project_text,
        phase="state8_assembly", blocked=False,
        reason="State 6 contracts, enabled deterministic backend closures, and State 7 notes gate are ready; continue to final specification assembly.",
        summary=notes["summary"],
        router_allowed=True, persistence_allowed=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--display-path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        payload = next_step(args.project, display_path=args.display_path, with_diagnosis=True)
    except (
        AuthoringSequenceError,
        ValueError,
        json.JSONDecodeError,
        design_stage6_contracts.DesignStage6ContractsError,
        design_router_context.RouterContextError,
    ) as exc:
        print(f"design_authoring_next: error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"Authoring next: {payload['phase']}")
        print(payload["reason"])
        if payload.get("purpose"):
            print(f"purpose: {payload['purpose']}")
        if payload.get("action"):
            print(payload["action"]["command"])
        if payload.get("then") and payload.get("model_cards"):
            print(payload["then"])
        for doc in payload.get("read", []):
            where = f"{doc['path']}#{doc['section']}" if doc.get("section") else doc["path"]
            print(f"read: {where}")
        for question in payload.get("ask", []):
            print(f"ask: {question}")
        if payload.get("question_round"):
            print(f"questions: {payload['question_round']}")
        for line in payload.get("author_guidance") or []:
            print(f"author: {line}")
        line = diagnosis_line(payload)
        if line:
            print(line)
    return 1 if payload["blocked"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
