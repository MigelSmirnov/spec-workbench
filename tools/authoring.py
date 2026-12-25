#!/usr/bin/env python3
"""Common Spec Workbench authoring CLI for every indexed project.

This is a thin transport facade over ``authoring_pipeline``. Future MCP tooling
must call the same library API rather than duplicate project resolution or
phase-routing logic.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import authoring_pipeline
import design_authoring_next
import project_navigation
import authoring_rooms


def _print_next(payload: dict[str, object]) -> None:
    project = payload["project"]
    authoring = payload["authoring"]
    print(f"Project: {project['title']} ({project['id']})")
    print(f"Ref:     {project['canonical_ref']}")
    print(f"Path:    {project['path']}")
    if authoring.get("accepted_line_warning"):
        print(f"WARNING: {authoring['accepted_line_warning']}")
    print(f"Next:    {authoring['phase']}")
    print(authoring["reason"])
    action = authoring.get("action")
    if action:
        print(f"Gate:    {action['tool']}")
        print("Args:    " + " ".join(action["args"]))
    form = authoring.get("form")
    if authoring.get("purpose"):
        print(f"Purpose: {authoring['purpose']}")
    findings = authoring.get("findings") or []
    for item in findings[:20]:
        source = item.get("source") if isinstance(item.get("source"), dict) else {}
        where = f"{source.get('path')}:{source.get('line') or source.get('start_line') or 1}: " if str(source.get("path") or "(").endswith((".md", ".json")) else ""
        print(f"Finding: {where}{item.get('code', '')}: {item.get('message', '')}")
    if len(findings) > 20:
        print(f"Finding: and {len(findings) - 20} more: --json shows them all")
    for item in authoring.get("later") or []:
        print(f"Not here: {item['what']} — State {item['state']}")
    if authoring.get("later"):
        print("Not here: such a thing said too early is listed under '## Carried to later states' with its state")
    for doc in authoring.get("read") or []:
        where = f"{doc['path']}#{doc['section']}" if doc.get("section") else doc["path"]
        print(f"Read:    {where}")
    for question in authoring.get("ask") or []:
        print(f"Ask:     {question}")
    for line in authoring.get("author_guidance") or []:
        print(f"Author:  {line}")
    if authoring.get("question_round"):
        print(f"Round:   {authoring['question_round']}   (asks a model: agree on it with the owner)")
    if authoring.get("rounds_owed"):
        states = ", ".join(str(state) for state in authoring["rounds_owed"])
        print(f"Owed:    the question rounds of State {states} are not closed; passing a form gate does not close them, "
              "and nothing is assembled before they are")
    if authoring.get("then"):
        print(f"Then:    {authoring['then']}")
    design_authoring_next.print_drafts(authoring)
    if form:
        print(f"Form:    write {form['file']} as {form['example']} is written: its headings as they are, the text "
              "in any language")
        if authoring["phase"] != "state0_product_frame" or authoring["blocked"] or not authoring["summary"]:
            print("\n".join("  | " + row for row in form["text"].rstrip().splitlines()))
    line = design_authoring_next.diagnosis_line(authoring)
    if line:
        print(line)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    nxt = sub.add_parser("next", help="resolve a project and report its next authoring phase")
    nxt.add_argument("project", help="project id, title, or indexed alias")
    nxt.add_argument("--json", action="store_true", help="emit stable JSON")

    seq = sub.add_parser("sequence", help="show the machine-readable authoring sequence")
    seq.add_argument("--json", action="store_true", help="emit stable JSON")
    local = sub.add_parser("local", help="use the rooms of an actual canonical project worktree")
    local.add_argument("--worktree", type=Path, default=Path.cwd(), help="local project checkout (default: cwd)")
    local.add_argument("--factory-root", type=Path, help="exact Factory worktree for this invocation")
    local.add_argument("--from", dest="origin", help="return to a case-relative Markdown PATH:LINE")
    local.add_argument("project", help="indexed project id, title or alias")
    local.add_argument("action", choices=("rooms", "next", "advance", "context", *authoring_rooms.ROOMS))
    local.add_argument("room_args", nargs=argparse.REMAINDER)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "local":
            return authoring_rooms.run_local(args.worktree, args.project, args.action,
                                             args.room_args, origin=args.origin, factory_root=args.factory_root)
        if args.command == "sequence":
            payload = authoring_pipeline.sequence()
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
            else:
                for phase in payload["phases"]:
                    print(f"{phase['id']}: {phase['status']} ({phase['mode']})")
            return 0

        repo_root = authoring_pipeline.find_repo_root()
        payload = authoring_pipeline.project_next(repo_root, args.project, with_diagnosis=True)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            _print_next(payload)
        return 1 if payload["authoring"]["blocked"] else 0
    except (
        authoring_pipeline.AuthoringPipelineError,
        design_authoring_next.AuthoringSequenceError,
        project_navigation.NavigationError,
        ValueError, OSError, KeyError, TypeError,
    ) as exc:
        print(f"authoring: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
