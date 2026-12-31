#!/usr/bin/env python3
"""Form gate of the State 0 product frame.

State 0 was a manual gate: nothing told an author that the frame was not
written as one. PresuPro's frame (2026-12-09 to 2026-12-22) was prose and
tables under a heading that did not name the state: the design index returned
no item, the question round answered "no State 0 document", and a session
went on to settle the boundary operation by operation, which is State 5 and 6.

The gate checks form only, the two State 0 rules the gate matrix lists as
enforceable without a gate: what a frame captures, and that it holds no code
structure. What the frame says is judged by its question round and accepted
by the owner; this gate does neither.

    python tools/design_state0.py examples/<case> --json
    python tools/design_state0.py examples/<case> --round --json   # are its question rounds closed
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA = "spec_workbench_state0_frame.v1"
ROUND_SCHEMA = "spec_workbench_state0_round.v1"
STATE_HEADING = re.compile(r"^#\s+State\s+0\b", re.IGNORECASE)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
DECISION = re.compile(r"^([A-Z][A-Z0-9]*-\d+)\s+—\s+\S")
QUESTION_ID = re.compile(r"^(?:[-*]\s+|\d+\.\s+|\*\*)?(OQ-\d+)\b")
ENTRY = re.compile(r"^(?:[-*]\s+|\d+\.\s+)")
# The sections the accepted frames share (registry, cabinet-kernel, portal-deliverer).
SECTIONS = {
    "Product statement": "the goal: what the product is and for whom",
    "Actors and trust boundaries": "actors, external systems and every boundary data or commands cross "
                                   "(SECURITY_REVIEW_EVIDENCE.md, State 0)",
    "Primary actions": "each action with its actor, observable output and failure outcome",
    "Decisions": "what is decided: stored facts, constraints, exclusions, each under its own id",
    "Open questions": "every unknown, each under its own OQ id, or 'None'",
}
ACTION_COLUMNS = ("action", "output", "failure")
COLUMN_WORDS = {"action": ("action",), "output": ("output", "result"), "failure": ("failure",)}
CODE_STRUCTURE = (
    (re.compile(r"^```\s*(python|py)\b", re.IGNORECASE), "a Python code block"),
    (re.compile(r"^\s*(def|class)\s+\w+\s*[(:]"), "a function or class definition"),
    (re.compile(r"\b\w+\([^()]*\)\s*->\s*\w"), "a function signature"),
    (re.compile(r"(?<![\w.])(?:\w+/)+\w+\.py\b"), "a module path"),
)


def _finding(code: str, message: str, path: str, line: int) -> dict[str, Any]:
    return {"severity": "error", "code": code, "message": message, "source": {"path": path, "line": line}}


def frame_documents(case: Path) -> list[Path]:
    """The top-level documents a case holds for State 0, by name: a heading is what the gate checks."""
    return sorted(path for path in case.glob("00_*.md") if path.is_file())


def _sections(lines: list[str]) -> dict[str, tuple[int, int]]:
    """Level-two sections by title: (heading line, last line), 1-based."""
    starts = [(number, match.group(2)) for number, line in enumerate(lines, 1)
              if (match := HEADING.match(line)) and len(match.group(1)) == 2]
    return {title: (start, (starts[index + 1][0] - 1) if index + 1 < len(starts) else len(lines))
            for index, (start, title) in enumerate(starts)}


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _actions(lines: list[str], start: int, end: int, name: str) -> list[dict[str, Any]]:
    rows = [(number, lines[number - 1]) for number in range(start + 1, end + 1)
            if lines[number - 1].lstrip().startswith("|")]
    if len(rows) < 3:
        return [_finding("S0-ACTIONS-TABLE", "Primary actions is a table: one row per action, with columns "
                         "that name the action, its observable output and its failure outcome.", name, start)]
    header = [cell.lower() for cell in _cells(rows[0][1])]
    missing = [column for column in ACTION_COLUMNS
               if not any(word in cell for cell in header for word in COLUMN_WORDS[column])]
    if missing:
        return [_finding("S0-ACTIONS-COLUMNS", f"The Primary actions table has no column for: {', '.join(missing)}. "
                         "A product promise names a concrete action, its observable output and its failure outcome.",
                         name, rows[0][0])]
    wanted = [next(index for index, cell in enumerate(header) if any(word in cell for word in COLUMN_WORDS[column]))
              for column in ACTION_COLUMNS]
    findings = []
    for number, line in rows[2:]:
        cells = _cells(line)
        empty = [ACTION_COLUMNS[position] for position, index in enumerate(wanted)
                 if index >= len(cells) or not cells[index]]
        if empty:
            findings.append(_finding("S0-ACTION-INCOMPLETE", f"This action states no {', '.join(empty)}. Write it, "
                                     "or write why there is none; an unknown goes to Open questions.", name, number))
    return findings


def _decisions(lines: list[str], start: int, end: int, name: str) -> list[dict[str, Any]]:
    findings, seen = [], {}
    for number in range(start + 1, end + 1):
        match = HEADING.match(lines[number - 1])
        if not match or len(match.group(1)) != 3:
            continue
        decision = DECISION.match(match.group(2))
        if not decision:
            findings.append(_finding("S0-DECISION-ID", "A decision heading reads '### <ID> — <what is decided>', "
                                     "for example '### R0-01 — …'. Without its id no later state can name it.",
                                     name, number))
        elif decision.group(1) in seen:
            findings.append(_finding("S0-DECISION-DUPLICATE", f"{decision.group(1)} is also the decision at line "
                                     f"{seen[decision.group(1)]}. A replaced decision keeps its id; the new one "
                                     "takes the next.", name, number))
        else:
            seen[decision.group(1)] = number
    if not seen and not findings:
        findings.append(_finding("S0-NO-DECISION", "Decisions holds no '### <ID> — …' heading. What the owner "
                                 "decided about the product is written as decisions, one per heading.", name, start))
    return findings


def _open_questions(lines: list[str], start: int, end: int, name: str) -> list[dict[str, Any]]:
    body = [(number, lines[number - 1].strip()) for number in range(start + 1, end + 1) if lines[number - 1].strip()]
    if not body:
        return [_finding("S0-QUESTIONS-EMPTY", "Open questions is empty. Write each unknown under an OQ id, "
                         "or 'None' when the owner has decided them all.", name, start)]
    if body[0][1].lower().startswith("none"):
        return []
    findings, seen = [], {}
    for number, text in body:
        heading = HEADING.match(text)
        entry = heading.group(2) if heading else text if ENTRY.match(text) or text.startswith("**OQ-") else None
        if entry is None:
            continue
        match = QUESTION_ID.match(entry)
        if not match:
            findings.append(_finding("S0-QUESTION-ID", "An open question starts with its id, 'OQ-01 …'. A decision "
                                     "that answers it names the id it closes.", name, number))
        elif match.group(1) in seen:
            findings.append(_finding("S0-QUESTION-DUPLICATE", f"{match.group(1)} is also the question at line "
                                     f"{seen[match.group(1)]}.", name, number))
        else:
            seen[match.group(1)] = number
    if not seen and not findings:
        findings.append(_finding("S0-QUESTION-ID", "Open questions holds text but no question under an OQ id. "
                                 "Write each as 'OQ-01 …', or 'None'.", name, start))
    return findings


def _code_structure(lines: list[str], name: str) -> list[dict[str, Any]]:
    return [_finding("S0-CODE-STRUCTURE", f"State 0 holds {what}. Contracts, module paths and algorithms belong "
                     "to States 3 to 6; here, say what the product does for its user.", name, number)
            for number, line in enumerate(lines, 1) for pattern, what in CODE_STRUCTURE if pattern.search(line)]


def check(case: Path) -> dict[str, Any]:
    """The form findings of the case's State 0 frame; ``ready`` when there are none."""
    documents = frame_documents(case)
    findings: list[dict[str, Any]] = []
    frame = None
    for path in documents:
        lines = path.read_text(encoding="utf-8").splitlines()
        first = next(((number, line) for number, line in enumerate(lines, 1) if line.startswith("#")), None)
        if first and STATE_HEADING.match(first[1]):
            frame = frame or (path, lines)
        else:
            findings.append(_finding("S0-HEADING", f"{path.name} is named as a State 0 document but its first heading "
                                     "is not '# State 0 — <title>': no question round can see it. Give the frame "
                                     "that heading; move evidence and working papers to sources/.",
                                     path.name, first[0] if first else 1))
    if frame is None:
        if not documents:
            findings.append(_finding("S0-NO-FRAME", "The case has no State 0 document. Write 00_product.md under "
                                     "the heading '# State 0 — <title>'.", "00_product.md", 1))
    else:
        path, lines = frame
        sections = _sections(lines)
        for title, holds in SECTIONS.items():
            if title not in sections:
                findings.append(_finding("S0-SECTION", f"The frame has no '## {title}' section: {holds}.",
                                         path.name, 1))
        for title, inspect in (("Primary actions", _actions), ("Decisions", _decisions),
                               ("Open questions", _open_questions)):
            if title in sections:
                findings.extend(inspect(lines, *sections[title], path.name))
        findings.extend(_code_structure(lines, path.name))
    return {"schema_version": SCHEMA, "project_root": case.resolve().name,
            "documents": [path.name for path in documents], "frame": frame[0].name if frame else None,
            "ready": not findings, "summary": {"errors": len(findings)}, "findings": findings}


def round_report(case: Path) -> dict[str, Any]:
    """Whether the question rounds closed State 0 on its current text, as a gate report.

    A round that is still to be asked is not a finding: nothing is wrong with
    the text, it was not asked. A topic without a disposition and an open
    contradiction are findings: the author owes an answer.
    """
    from questions_workbench import service as question_rounds

    status = question_rounds.status(case, 0)
    findings = [_finding("S0-CONTRADICTION", f"The round found a contradiction in {unit}: repair the text of "
                         "the state that owns it; a contradiction takes no disposition.", unit, 1)
                for unit in sorted(status.get("contradictions") or {})]
    findings += [_finding("S0-TOPIC-UNDISPOSED", f"A topic of {unit} awaits its disposition: fixed, carried "
                          "or accepted (design_questions.py dispose).", unit, 1)
                 for unit in sorted(status.get("awaiting_disposition") or {})]
    return {"schema_version": ROUND_SCHEMA, "project_root": case.resolve().name, "closed": bool(status["closed"]),
            "round": status.get("round"), "reason": str(status.get("reason") or ""),
            "summary": {"errors": len(findings), "units": status.get("units", 0)}, "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("case", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--round", action="store_true",
                        help="report whether the question rounds closed State 0, instead of the form of the frame")
    args = parser.parse_args(argv)
    if not args.case.is_dir():
        print(f"{args.case} is not a case directory", file=sys.stderr)
        return 2
    if args.round:
        report = round_report(args.case)
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else
              f"State 0 question rounds: {'closed' if report['closed'] else 'open'}: {report['reason']}")
        return 0 if report["closed"] else 1
    report = check(args.case)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report["findings"]:
            print(f"{item['source']['path']}:{item['source']['line']}: {item['code']}: {item['message']}")
        print(f"State 0 frame: {'ready' if report['ready'] else 'not ready'}, {len(report['findings'])} finding(s)")
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
