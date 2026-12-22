"""Stage 8.1 ledger: the slice hash each module review was recorded against.

``81_module_review_status.json`` records, per assembled module, the sha256 of
the review packet the classification was made on. Admission (FA002) refuses a
ledger whose hashes no longer match the current packets. ``refresh`` brings the
hashes forward after a spec change, but only through the deterministic review:
a changed module with a structural block is never re-stamped.

Refreshing a hash is not a semantic verdict. The semantic review of a
model-generated module is its State 7 round on the prompt the Factory builds;
the ledger's ``semantic_evidence`` says which rounds covered the change.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from module_review_workbench.model import ModuleReviewError
from module_review_workbench.service import build_slice, list_modules, review

REVIEW_LEDGER = "81_module_review_status.json"
REFRESH_SCHEMA = "spec_workbench_module_review_refresh.v1"


def slice_sha256(project: Path, module: str) -> str:
    """The identity FA002 compares: the packet as ``--slice --json`` prints it."""
    rendered = json.dumps(
        build_slice(project, module), indent=2, ensure_ascii=False, sort_keys=True
    ) + "\n"
    return hashlib.sha256(rendered.encode("utf-8")).hexdigest()


def _load_ledger(project: Path) -> tuple[Path, dict[str, Any]]:
    path = project / REVIEW_LEDGER
    if not path.is_file():
        raise ModuleReviewError(f"{path}: no Stage 8.1 ledger; record the first review by hand")
    ledger = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(ledger, dict) or not isinstance(ledger.get("modules"), list):
        raise ModuleReviewError(f"{path}: ledger has no modules list")
    return path, ledger


def refresh(project: Path, *, check: bool = False) -> dict[str, Any]:
    """Recompute slice hashes; re-stamp changed modules whose structural review is clean.

    Writes nothing when ``check`` is set, when the module sets differ, or when
    any changed module has a structural block. ``written`` says whether the
    ledger file was updated.
    """
    path, ledger = _load_ledger(project)
    entries = [item for item in ledger["modules"] if isinstance(item, dict)]
    recorded = [item.get("module") for item in entries]
    assembled = list_modules(project)["modules"]
    missing = [name for name in assembled if name not in recorded]
    retired = [name for name in recorded if name not in assembled]
    report: dict[str, Any] = {
        "schema_version": REFRESH_SCHEMA,
        "ledger": str(path),
        "module_count": len(entries),
        "unrecorded_modules": missing,
        "retired_modules": retired,
        "changed": [],
        "blocked": [],
        "written": False,
    }
    if missing or retired:
        # A new module has no review classification to carry forward, and a
        # retired one is a ledger decision; neither is a hash refresh.
        report["refused"] = "the ledger's modules differ from the assembled module_order"
        return report
    for item in entries:
        actual = slice_sha256(project, item["module"])
        if actual == item.get("slice_sha256"):
            continue
        change: dict[str, Any] = {
            "module": item["module"],
            "generation_mode": item.get("generation_mode"),
            "recorded": item.get("slice_sha256"),
            "actual": actual,
        }
        if not check:
            result = review(project, item["module"])
            summary = result["summary"]
            change["structural_review"] = {
                "contracts": summary["contracts"],
                "notes": summary["assembled_notes"],
                "blocks": summary["blocks"],
            }
            if summary["blocks"]:
                report["blocked"].append({
                    "module": item["module"],
                    "findings": [f for f in result["findings"] if f["severity"] == "block"],
                })
        report["changed"].append(change)
    if check or not report["changed"]:
        return report
    if report["blocked"]:
        report["refused"] = "a changed module has structural blocks"
        return report
    by_module = {change["module"]: change for change in report["changed"]}
    for item in entries:
        change = by_module.get(item["module"])
        if change is not None:
            item["slice_sha256"] = change["actual"]
            previous = item.get("structural_review")
            item["structural_review"] = {
                **(previous if isinstance(previous, dict) else {}),
                **change["structural_review"],
            }
    path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["written"] = True
    return report
