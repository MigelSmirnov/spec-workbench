"""Bind a pending State 2 question to the owner decision that answers it. Asks no model.

    python tools/decision_answer.py examples/<case> research-01:3 OR-79
    python tools/decision_answer.py examples/<case> --list

The owner's decision is first written in a source the case declares with the
authority ``owner``, or ``delegated`` when the orchestrator took it under the
owner's delegation (research_sources.json). The binding keeps the digest of
the question and of the decision's text: a question or a decision changed
since is pending again.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from research_workbench import service as research

FILE = "decision-answers-state2.json"
SCHEMA = "spec_workbench_decision_answers.v1"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def owner_sources(case: Path) -> dict[str, str]:
    declared = research.declaration(case)
    return {s["name"]: s["text"] for s in (declared or {}).get("sources", []) if s["authority"] in ("owner", "delegated")}


def decision(sources: dict[str, str], number: str) -> dict[str, str] | None:
    """The passage under the one heading that opens with the decision's number, and the section it stands in."""
    found = []
    for name, text in sources.items():
        section, heading, lines = "", None, []
        for line in [*text.splitlines(), "# "]:
            match = re.match(r"(#+)\s*(.*)", line)
            if match and heading and len(match[1]) <= heading[0]:
                found.append({"id": number, "source": name, "section": heading[2], "title": heading[1],
                              "text": "\n".join(lines).strip()})
                heading = None
            if match and not heading and re.match(re.escape(number) + r"(?![\w-])", match[2]):
                heading, lines = (len(match[1]), match[2], section), []
            if match and len(match[1]) <= 2:
                section = match[2]
            if heading:
                lines.append(line)
    if len(found) > 1:
        raise ValueError(f"{number} opens {len(found)} headings in the owner's sources; one decision has one number")
    return found[0] if found else None


def load(case: Path) -> dict[str, dict[str, Any]]:
    path = case / FILE
    if not path.is_file():
        return {}
    record = json.loads(path.read_text(encoding="utf-8"))
    rows = record.get("answers") if isinstance(record, dict) and record.get("schema_version") == SCHEMA else None
    if not isinstance(rows, dict) or not all(
            isinstance(row, dict) and isinstance(row.get("question"), str) and isinstance(row.get("decisions"), dict)
            and row["decisions"] for row in rows.values()):
        raise ValueError(f"{FILE} does not have the recorded shape")
    return rows


def answered(case: Path, questions: dict[str, str]) -> dict[str, list[str]]:
    """The questions closed by a recorded answer: neither the question nor its decisions changed since."""
    rows = load(case)
    sources = owner_sources(case) if rows else {}

    def holds(key: str, row: dict[str, Any]) -> bool:
        if row.get("question_sha256") != digest(questions[key]):
            return False
        current = {number: decision(sources, number) for number in row["decisions"]}
        return all(found and digest(found["text"]) == row["decisions"][number] for number, found in current.items())

    return {key: sorted(row["decisions"]) for key, row in rows.items() if key in questions and holds(key, row)}


def record(case: Path, questions: dict[str, str], key: str, numbers: list[str]) -> list[dict[str, str]]:
    if key not in questions:
        raise ValueError(f"{key} is not a State 2 question of this case: {', '.join(questions) or 'none'}")
    sources = owner_sources(case)
    if not sources:
        raise ValueError(f"{research.SOURCES_FILE} declares no source with the authority owner or delegated")
    found = []
    for number in numbers:
        passage = decision(sources, number)
        if passage is None:
            raise ValueError(f"no heading of the owner's sources opens with {number}; write the decision there first")
        found.append(passage)
    rows = {**load(case), key: {"question": questions[key], "question_sha256": digest(questions[key]),
                                "decisions": {item["id"]: digest(item["text"]) for item in found}}}
    with NamedTemporaryFile("w", dir=case, delete=False, encoding="utf-8") as tmp:
        json.dump({"schema_version": SCHEMA, "answers": rows}, tmp, ensure_ascii=False, indent=2)
        tmp.write("\n")
    Path(tmp.name).replace(case / FILE)
    return found


def main(argv: list[str] | None = None) -> int:
    import decision_route

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case", type=Path)
    parser.add_argument("question", nargs="?")
    parser.add_argument("decisions", nargs="*")
    parser.add_argument("--list", action="store_true", help="the questions and the decisions that close them")
    args = parser.parse_args(argv)
    try:
        questions = {key: item["question"] for key, item in decision_route.questions(args.case).items()}
        if args.list:
            closed = answered(args.case, questions)
            result: Any = {key: {"question": text, "decisions": closed.get(key, [])}
                           for key, text in questions.items()}
        elif args.question and args.decisions:
            # the passage is printed whole: that it settles the question is read, not checked
            result = {"question": questions.get(args.question),
                      "decisions": record(args.case, questions, args.question, args.decisions)}
        else:
            raise ValueError("name a question and the decisions that answer it, or --list")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
