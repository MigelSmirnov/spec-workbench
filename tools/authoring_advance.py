"""Carry a case forward as far as tools may, and stop where a person decides.

``authoring next`` names the step. A step it marks as an operation of ``PERFORMABLE`` is done here on the
author's working copy, and the case is asked again. With ``--rounds`` the steps a model answers
(``MODEL_STEPS``) are done too, each at most once for a state: the research of a state against the owner's sources,
a question round, the judgement of bound checks, the judgement of the notes lint's suspicions. Nothing is disposed, confirmed, committed or exported.

The graph of Execution Kernel must name the same action before it is done: the notes
graph for a performable step, the graph of the state for its research. Without one nothing is done. ``--engine auto``
lets the direct rule decide alone then, and the report says so.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import design_authoring_next

SCHEMA = "spec_workbench_authoring_advance.v1"
ENGINES = ("kernel", "auto", "direct")
PROVIDERS = ("codex", "openai")


class AdvanceError(ValueError):
    pass


def _perform(case: Path, operation: str) -> dict[str, Any]:
    if operation == "projection.apply":
        from spec_projection_workbench import apply

        return {"changes": apply(case)["applied_changes"]}
    from notes_workbench import propagation

    report = propagation.propagate(case, base_ref=propagation.LAST_SYNC)
    if not report["written"]:
        raise AdvanceError("the notes were not propagated: "
                           + (", ".join(item["code"] for item in report["findings"]) or report["status"]))
    return {"changes": report["summary"]["changes"], "mode": report["mode"]}


def model_provider(name: str) -> Any:
    from questions_workbench.provider import CodexCliProvider, OpenAIProvider

    return {"codex": CodexCliProvider, "openai": OpenAIProvider}[name]()


def _ask_model(case: Path, step: dict[str, Any], provider: Any, factory_root: Path | None) -> dict[str, Any]:
    operation, summary = step["action"]["operation"], step["summary"]
    if operation == "research.run":
        from research_workbench import service as research

        return research.run(case, summary["state"], provider)
    if operation == "sources.check":
        import source_ledger

        done = source_ledger.check(case, summary["state"], provider)
        if done["failed"]:
            raise AdvanceError(f"{len(done['failed'])} of {done['asked']} decisions have no answer: {done['failed'][0]}")
        return done
    if operation == "notes.judge":
        import design_notes_judge

        return design_notes_judge.judge_pending(case, provider)
    if operation == "questions.judge_checks":
        import design_decision_witness
        import witness_judgement

        done = witness_judgement.judge(case, provider, design_decision_witness.binding_material(case, factory_root))
        return {"judged": len(done)}
    from questions_workbench import service

    done = service.ask_round(case, summary["state"], provider, since=summary.get("closed_at"),
                             factory_root=factory_root)
    return {key: done[key] for key in ("state", "round", "scope", "closed", "awaiting_disposition",
                                       "contradiction_units", "owner_questions")}


def _confirmed(case: Path, operation: str, engine: str, factory_root: Path | None,
               graph: str) -> dict[str, Any]:
    if engine == "direct":
        return {"engine": "direct", "why": "asked for"}
    from kernel_workbench import service
    from kernel_workbench.model import KernelWorkbenchError

    try:
        report = service.shadow(case, graph=graph, factory_root=factory_root)
    except KernelWorkbenchError as error:
        if engine == "kernel":
            raise AdvanceError(f"the kernel did not answer: {error}") from error
        return {"engine": "direct", "why": str(error)}
    named = report["next"]["action"]
    if not report["agree"] or named != operation:
        raise AdvanceError(f"authoring next names {operation}, the kernel graph {named} "
                           f"(agree={report['agree']}); nothing was written")
    return {"engine": "kernel", "run_id": report["run"]["run_id"], "flow_version_id": report["run"]["flow_version_id"]}


def advance(case: Path, *, following: Callable[[], dict[str, Any]], engine: str = "kernel",
            factory_root: Path | None = None, provider: Any = None) -> dict[str, Any]:
    """``following`` answers ``authoring next`` for the case as it is on disk; ``provider`` is the model asked,
    none by default."""
    performed: list[dict[str, Any]] = []
    asked: set[tuple[str, Any]] = set()
    while True:
        step = following()
        operation = (step.get("action") or {}).get("operation")
        if (step.get("accepted_line") or {}).get("status") == "behind":
            raise AdvanceError(step["accepted_line_warning"])
        if operation in ("delegate.author", "delegate.repair"):
            stopped = "a separate worker must complete the State 2 task in next.delegation"
            break
        by_model = operation in design_authoring_next.MODEL_STEPS
        if not by_model and operation not in design_authoring_next.PERFORMABLE:
            stopped = "a person decides this step"
            break
        if by_model and provider is None:
            stopped = "a model answers this step: --rounds"
            break
        # a model asked again on the same text answers otherwise by chance: once for a state, then the author
        question = (operation, (step.get("summary") or {}).get("state", step["phase"]))
        if by_model and question in asked:
            stopped = "a model was asked this in the same run and the step is still open"
            break
        if not by_model and operation in [item["operation"] for item in performed]:
            raise AdvanceError(f"{operation} was performed and is named again: it did not close {step['phase']}")
        try:
            print(f"advance: {operation} ({step['phase']})", file=sys.stderr, flush=True)
            if by_model:
                asked.add(question)
                confirmed = {"provider": provider.name}
                if operation in ("research.run", "sources.check"):
                    confirmed.update(_confirmed(case, operation, engine, factory_root,
                                                graph=step["graph"]))
                done = _ask_model(case, step, provider, factory_root)
            else:
                confirmed = _confirmed(case, operation, engine, factory_root, graph=step["graph"])
                done = _perform(case, operation)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as error:
            before = ", ".join(item["operation"] for item in performed) or "nothing"
            raise AdvanceError(f"{operation}: {error} (written before it: {before})") from error
        performed.append({"operation": operation, "phase": step["phase"], **done, **confirmed})
    return {"schema_version": SCHEMA, "performed": performed, "written": bool(performed),
            "stopped": stopped, "next": step}
