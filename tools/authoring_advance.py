"""Carry a case forward as far as tools may, and stop where a person or a model decides.

``authoring next`` names the step. A step it marks as an operation of ``PERFORMABLE`` is done here on the
author's working copy, and the case is asked again. Nothing is committed, asked of a model, or exported.

When an Execution Kernel checkout is at hand, its notes graph must name the same action before it is done.
Without one the direct rule decides alone, and the report says so.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import design_authoring_next

SCHEMA = "spec_workbench_authoring_advance.v1"
ENGINES = ("auto", "kernel", "direct")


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


def _confirmed(case: Path, operation: str, engine: str, factory_root: Path | None) -> dict[str, Any]:
    if engine == "direct":
        return {"engine": "direct", "why": "asked for"}
    from kernel_workbench import service
    from kernel_workbench.model import KernelWorkbenchError

    try:
        report = service.shadow(case, graph="notes", factory_root=factory_root)
    except KernelWorkbenchError as error:
        if engine == "kernel":
            raise AdvanceError(f"the kernel did not answer: {error}") from error
        return {"engine": "direct", "why": str(error)}
    named = report["next"]["action"]
    if not report["agree"] or named != operation:
        raise AdvanceError(f"authoring next names {operation}, the kernel graph {named} "
                           f"(agree={report['agree']}); nothing was written")
    return {"engine": "kernel", "run_id": report["run"]["run_id"], "flow_version_id": report["run"]["flow_version_id"]}


def advance(case: Path, *, following: Callable[[], dict[str, Any]], engine: str = "auto",
            factory_root: Path | None = None) -> dict[str, Any]:
    """``following`` answers ``authoring next`` for the case as it is on disk."""
    performed: list[dict[str, Any]] = []
    while True:
        step = following()
        operation = (step.get("action") or {}).get("operation")
        if operation not in design_authoring_next.PERFORMABLE:
            break
        if operation in [item["operation"] for item in performed]:
            raise AdvanceError(f"{operation} was performed and is named again: it did not close {step['phase']}")
        try:
            confirmed = _confirmed(case, operation, engine, factory_root)
            done = _perform(case, operation)
        except (ValueError, OSError) as error:
            before = ", ".join(item["operation"] for item in performed) or "nothing"
            raise AdvanceError(f"{operation}: {error} (written before it: {before})") from error
        performed.append({"operation": operation, "phase": step["phase"], **done, **confirmed})
    return {"schema_version": SCHEMA, "performed": performed, "written": bool(performed), "next": step}
