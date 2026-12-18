#!/usr/bin/env python3
"""Build complete module review packets for final semantic review.

``design_module_review.py refresh <case> [--check]`` re-stamps the Stage 8.1
ledger's slice hashes after a spec change (see ``refresh_main``).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from module_review_workbench import build_slice, list_modules, refresh, review
from module_review_workbench.model import ModuleReviewError


def _resolve_case(project: Path) -> Path:
    if not project.is_dir() and len(project.parts) == 1:
        import authoring_pipeline
        import project_navigation
        root = authoring_pipeline.find_repo_root()
        entry = project_navigation.resolve_project(root, str(project))
        if authoring_pipeline._git(root, "branch", "--show-current").strip() != entry.canonical_ref:
            raise ValueError(f"{entry.id}: open its canonical worktree {entry.canonical_ref} or pass an explicit case path")
        return root / entry.path
    return project


def refresh_main(argv: list[str]) -> int:
    """``refresh <case> [--check]``: bring Stage 8.1 slice hashes up to date.

    Exit 0: nothing stale, or the ledger was re-stamped. Exit 1: ``--check``
    found stale hashes, or a changed module has structural blocks (nothing is
    written). Exit 2: the ledger cannot be refreshed (missing, or its module
    set differs from the assembled one).
    """
    parser = argparse.ArgumentParser(
        prog="design_module_review.py refresh",
        description="Recompute Stage 8.1 slice hashes; re-stamp changed modules whose structural review has 0 blocks.",
    )
    parser.add_argument("project", type=Path, help="case directory (or indexed case name in the current checkout)")
    parser.add_argument("--check", action="store_true", help="report stale hashes and exit 1; write nothing")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = refresh(_resolve_case(args.project), check=args.check)
    except (ModuleReviewError, ValueError, OSError, RuntimeError) as error:
        print(f"design_module_review: error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        changed = report["changed"]
        for change in changed:
            review_text = ""
            if "structural_review" in change:
                sr = change["structural_review"]
                review_text = f": {sr['contracts']} contracts, {sr['notes']} notes, {sr['blocks']} blocks"
            print(f"changed {change['module']} ({change['generation_mode']}){review_text}")
        for blocked in report["blocked"]:
            for finding in blocked["findings"]:
                where = finding.get("scope") or finding.get("address") or ""
                print(f"block {blocked['module']}: {finding['code']} {where}".rstrip())
        if report.get("refused"):
            print(f"refused: {report['refused']}"
                  + (f"; unrecorded {report['unrecorded_modules']}" if report["unrecorded_modules"] else "")
                  + (f"; retired {report['retired_modules']}" if report["retired_modules"] else ""))
        elif not changed:
            print(f"Stage 8.1 ledger current: {report['module_count']} module hashes match")
        elif args.check:
            print(f"{len(changed)} stale module hash(es); run without --check to refresh")
        else:
            print(f"Stage 8.1 ledger refreshed: {len(changed)} module hash(es) re-stamped. "
                  "A refreshed hash is not a semantic verdict: record the State 7 rounds "
                  "that covered the changed generated modules in semantic_evidence.")
    if report.get("refused") and (report["unrecorded_modules"] or report["retired_modules"]):
        return 2
    if report["blocked"] or (args.check and report["changed"]):
        return 1
    return 0

def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv[:1] == ["refresh"]:
        return refresh_main(argv[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="case directory (or indexed case name in the current checkout)")
    parser.add_argument("--module")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--slice", action="store_true")
    action.add_argument("--review", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if (args.slice or args.review) and not args.module:
        parser.error("--module is required with --slice/--review")
    try:
        args.project = _resolve_case(args.project)
        payload = list_modules(args.project) if args.list else (
            build_slice(args.project, args.module) if args.slice else review(args.project, args.module)
        )
    except (ModuleReviewError, ValueError, OSError, RuntimeError) as error:
        print(f"design_module_review: error: {error}", file=sys.stderr)
        return 2
    if args.json or args.list or args.slice:
        print(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        summary = payload["summary"]
        print(
            f"Module review {payload['module']}: {summary['contracts']} contracts; "
            f"{summary['assembled_notes']} notes; {summary['blocks']} blocks; "
            f"{summary['reviews']} review prompts"
        )
    return 1 if args.review and payload["summary"]["blocks"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
