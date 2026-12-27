#!/usr/bin/env python3
"""What became of every decision and requirement the owner gave the case.

    python tools/source_ledger.py status examples/<case> --state 0 --json
    python tools/source_ledger.py open examples/<case> --state 2          # with the text of each, for the author
    python tools/source_ledger.py set examples/<case> KEY recorded --at A17 [--test "A17 test 3"|"A17 INV-02"]
    python tools/source_ledger.py set examples/<case> KEY later --state 1
    python tools/source_ledger.py set examples/<case> KEY replaced --at R0-60
    python tools/source_ledger.py set examples/<case> KEY deferred --release second --at R0-100
    python tools/source_ledger.py set examples/<case> KEY outside --reason "kept by ..."
    python tools/source_ledger.py set examples/<case> KEY question --reason "what is asked"
    python tools/source_ledger.py begin examples/<case> --release second  # what waited for it is open again
    python tools/source_ledger.py tests examples/<case> [--json]          # what the tests have to show

A brief belongs to the case, not to one state: States 0, 1 and 2 each answer their part of it, and the tests show it.
On PresuPro (2026-12) the owner's brief held most decisions and the author used it when reminded: State 1 was written
before the brief was declared a source, and the researches that read it later found decisions of it missing.

The items are read from the sources ``research_sources.json`` declares, by authority: ``owner``, every heading that
opens with an id; ``requirements``, every such heading and every row of a table whose first column is the id;
``marked``, every passage a line opens with the bold ``mark`` of its declaration; ``reference``, none. The numbered
decisions of State 0 are items of States 1-2.

An item has a place without a word in the ledger when a document of the states names its id, when the column a table
of requirements declares (``answered_in``) names a decision that exists, or when its own text says ``Replaced by
<decision>``. Any other needs an entry in ``source_ledger.json``. The entry keeps the digest of the item, so an edited
decision is open again. The tool checks that every address exists; whether the place says what the source decided is
asked by the research.

An assembled case without a ledger owes nothing until its next change begins one. Guide:
skills/spec-authoring/RESEARCH.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from questions_workbench import documents as question_documents
from research_workbench import service as research

FILE = "source_ledger.json"
SCHEMA = "spec_workbench_source_ledger.v1"
STATUS_SCHEMA = "spec_workbench_source_ledger_status.v1"
STATES = research.STATES
CITED = "cited"  # the texts name its id: a place, and no word that all it decides stands there
FATES = ("recorded", "later", "replaced", "deferred", "outside", "question")
ID = r"(?=[A-Z0-9-]*\d)[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*"  # A17, R0-91, OR-03, PP-R01
HEADING = re.compile(rf"(#+)\s+({ID})(?![\w-])\s*(.*)")
ADDRESS = re.compile(r"R0-\d+|A\d+|M\d+")
PLACE = re.compile(r"#{2,4}\s+(?:(R0-\d+)|Accepted decision (A\d+)|Model (M\d+))(?![\w-])")
REPLACED = re.compile(r"\bReplaced by (R0-\d+)")


class LedgerError(ValueError):
    pass


def digest(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()


def _headed(text: str) -> list[tuple[str, str, str]]:
    """(id, title, passage) of every heading that opens with an id."""
    found, lines = [], text.splitlines()
    for number, line in enumerate(lines):
        match = HEADING.match(line)
        if match:
            end = next((k for k in range(number + 1, len(lines))
                        if (other := re.match(r"(#+)\s", lines[k])) and len(other[1]) <= len(match[1])), len(lines))
            found.append((match[2], match[3].lstrip("—- "), "\n".join(lines[number:end]).strip()))
    return found


def documents(case: Path, state: int) -> list[Path]:
    return [path for found, path in question_documents.design_documents(case, state) if found == state]


def _texts(case: Path, states: tuple[int, ...]) -> str:
    return "\n".join(path.read_text(encoding="utf-8") for state in states for path in documents(case, state))


def _table_rows(text: str, column: str) -> list[tuple[str, str, str, str]]:
    """(id, title, row, answer) of the rows of every table whose first column is the id of a requirement."""
    found, header = [], None
    for line in (line.strip() for line in text.splitlines()):
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if header is None:
            header = cells
        elif header[0].lower() in ("#", "№", "id") and re.fullmatch(ID, cells[0]):
            answer = cells[header.index(column)] if column in header and len(cells) == len(header) else ""
            found.append((cells[0], cells[1] if len(cells) > 1 else "", line, answer))
    return found


OPENING = re.compile(r"\*\*(\w+)")


def _marks(source: dict[str, Any]) -> list[str]:
    return [mark.strip() for mark in source["mark"].split(",") if mark.strip()]


def _unsaid(source: dict[str, Any]) -> list[str]:
    """The bold words that open two passages or more, of which the declaration does not say whether they bind."""
    words = [match[1] for line in source["text"].splitlines() if (match := OPENING.match(line))]
    said = " ".join(_marks(source)) + " " + source["note"]
    return sorted({word for word in words if words.count(word) > 1 and not re.search(rf"\b{re.escape(word)}\b", said)})


def _marked(text: str, marks: list[str]) -> list[str]:
    """Every passage a line opens with the bold mark, to the next heading or the next bold opening."""
    opens = re.compile(rf"(?:[-*]\s+)?\*\*(?:{'|'.join(map(re.escape, marks))})(?!\w)")
    found: list[list[str]] = []
    inside = False
    for line in text.splitlines():
        if re.match(r"#+\s|(?:[-*]\s+)?\*\*\w", line.strip()):
            inside = bool(marks and opens.match(line.strip()))
            if inside:
                found.append([])
        if inside:
            found[-1].append(line)
    return ["\n".join(lines).strip() for lines in found]


def _source_items(source: dict[str, Any]) -> list[dict[str, Any]]:
    stem, text, authority = Path(source["name"]).stem, source["text"], source["authority"]
    rows: list[tuple[str, str, str]] = []
    if authority in ("owner", "requirements"):
        rows = _headed(text)
    answers: dict[str, str] = {}
    if authority == "requirements":
        table = _table_rows(text, source["answered_in"])
        rows += [(name, title, line) for name, title, line, _ in table]
        answers = {name: answer for name, _, _, answer in table}
    if authority == "marked":
        rows = [(digest(part)[:8], " ".join(part.replace("**", "").split())[:90], part)
                for part in _marked(text, _marks(source))]
    twice = {name for name, _, _ in rows if sum(name == other for other, _, _ in rows) > 1}
    if twice:
        raise LedgerError(f"{source['name']}: {', '.join(sorted(twice))} opens two items; one item has one id")
    return [{"key": f"{stem}:{name}", "id": None if authority == "marked" else name, "authority": authority,
             "source": source["path"], "title": title, "text": passage, "sha256": digest(passage),
             "answered_in": answers.get(name, "")} for name, title, passage in rows]


def items(case: Path) -> list[dict[str, Any]]:
    """Every decision and requirement of the declared sources, and every numbered decision of State 0."""
    found = [item for source in (research.declaration(case) or {}).get("sources", []) for item in _source_items(source)]
    for path in documents(case, 0):
        found += [{"key": name, "id": name, "authority": "state0", "source": path.name, "title": title,
                   "text": passage, "sha256": digest(passage)}
                  for name, title, passage in _headed(path.read_text(encoding="utf-8")) if name.startswith("R0-")]
    return found


def load(case: Path) -> dict[str, Any]:
    path = case / FILE
    if not path.is_file():
        return {"schema_version": SCHEMA, "release": None, "entries": {}}
    try:
        ledger = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise LedgerError(f"{FILE} is not JSON: {error}") from error
    if not isinstance(ledger, dict) or ledger.get("schema_version") != SCHEMA or not isinstance(ledger.get("entries"), dict):
        raise LedgerError(f"{FILE} must carry schema_version {SCHEMA} and entries")
    return ledger


def _write(case: Path, ledger: dict[str, Any]) -> None:
    ledger = {**ledger, "entries": dict(sorted(ledger["entries"].items()))}
    (case / FILE).write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _places(case: Path) -> set[str]:
    return {name for match in PLACE.finditer(_texts(case, STATES)) for name in match.groups() if name}


def _tests(case: Path) -> set[str]:
    found = set()
    for part in re.split(r"^## ", _texts(case, (2,)), flags=re.M):
        head, tests = re.match(r"Accepted decision (A\d+)", part), re.search(r"^### Required tests\s*\n(.*?)(?=^### |\Z)", part, re.S | re.M)
        if head and tests:
            found |= {f"{head[1]} test {number}" for number in re.findall(r"^(\d+)\. ", tests[1], re.M)}
            found |= {f"{head[1]} {name}" for name in re.findall(r"^[-*] (INV-\d+)\b", tests[1], re.M)}
    return found


def invalid(entry: dict[str, Any], places: set[str], tests: set[str]) -> str | None:
    """Why the entry is no fate; None when it is one."""
    fate, at = entry.get("fate"), entry.get("at") or []
    if fate not in FATES:
        return f"a fate is one of {', '.join(FATES)}"
    if gone := [name for name in at if name not in places]:
        return f"no document of States 0-2 holds {', '.join(gone)}"
    if gone := [name for name in entry.get("tests") or [] if name not in tests]:
        return f"no Required tests item is {', '.join(gone)}"
    if fate in ("recorded", "replaced", "deferred") and not at:
        return f"{fate} names the decision, rule or model it rests on (--at)"
    if fate == "later" and entry.get("state") not in STATES[1:]:
        return "later names State 1 or 2 (--state)"
    if fate == "deferred" and not str(entry.get("release") or "").strip():
        return "deferred names the release that takes it (--release)"
    if fate in ("outside", "question") and not str(entry.get("reason") or "").strip():
        return f"{fate} says {'who keeps it' if fate == 'outside' else 'what is asked'} (--reason)"
    return None


def _named(item: dict[str, Any], texts: dict[int, str], places: set[str]) -> dict[str, Any] | None:
    """The fate the documents give an item themselves."""
    if item["authority"] == "state0" and (found := REPLACED.search(item["text"])) and found[1] in places:
        return {"fate": "replaced", "at": [found[1]]}
    if item["authority"] == "requirements":
        at = sorted(set(ADDRESS.findall(item["answered_in"])) & places)
        return {"fate": "recorded", "at": at} if at else None
    states = STATES[1:] if item["authority"] == "state0" else STATES
    named = [state for state in states if item["id"] and re.search(rf"(?<![\w-]){re.escape(item['id'])}(?![\w-])", texts[state])]
    return {"fate": CITED, "at": [], "states": named} if named else None


def fates(case: Path) -> list[dict[str, Any]]:
    """Every item with its fate: ``by`` the ledger or the text; ``open`` says why it has none."""
    ledger, places, tests = load(case), _places(case), _tests(case)
    texts = {state: _texts(case, (state,)) for state in STATES}
    out = []
    for item in items(case):
        entry = ledger["entries"].get(item["key"])
        row = {**item, "by": None, "fate": None, "open": None}
        if entry is None:
            named = _named(item, texts, places)
            row.update({**named, "by": "text"} if named else {"open": "nothing says what became of it"})
        else:
            row.update({k: v for k, v in entry.items() if k != "sha256"}, by="ledger")
            why = invalid(entry, places, tests)
            if entry.get("sha256") != item["sha256"]:
                why = "its text changed since its fate was written"
            elif entry["fate"] == "deferred" and ledger.get("release") == entry.get("release"):
                why = f"it waited for the release {entry['release']}, which has begun"
            row["open"] = why
        out.append(row)
    return out


def _asked(case: Path, state: int) -> bool:
    """An item without a place is asked of the last state written: a decision taken at State 2 reopens no State 0."""
    return state >= max((found for found, _ in question_documents.design_documents(case, STATES[-1])), default=0)


def due(row: dict[str, Any], state: int) -> str | None:
    """Why the item keeps this state open; None when it does not."""
    if row["authority"] == "state0" and state < STATES[-1]:
        return None  # States 1 and 2 together carry it
    if row["open"]:
        return row["open"]
    if row["fate"] == "later" and row["state"] <= state:
        return f"it was left to State {row['state']}"
    if row["fate"] == "question" and state == STATES[-1]:
        return f"the owner has not answered: {row['reason']}"
    return None


def undeclared(case: Path) -> list[str]:
    """What keeps the sources of the case unknown."""
    declared = research.declaration(case)
    if declared is None:
        return [f"{research.SOURCES_FILE} is not written: name the sources the owner gave, or say there are none "
                '("sources": [], "none": "<why>").']
    named = {(case / source["path"]).resolve() for source in declared["sources"]}
    kept = sorted(path for path in (case / "sources").rglob("*") if path.is_file()) if (case / "sources").is_dir() else []
    found = [f"{path.relative_to(case).as_posix()} is kept beside the case and {research.SOURCES_FILE} does not name it: "
             "declare its authority, reference if it binds nothing." for path in kept if path.resolve() not in named]
    for source in declared["sources"]:
        if source["authority"] == "marked" and not _marks(source):
            found.append(f"{source['path']}: name the bold word that marks a decision in it (\"mark\").")
        elif source["authority"] == "marked" and (words := _unsaid(source)):
            found.append(f"{source['path']}: passages open with {', '.join(words)}, and the declaration does not say whether "
                         "they bind: add the word to \"mark\", or say in the note that it does not.")
        elif source["authority"] != "reference" and not _source_items(source) \
                and any(line.strip() and not line.startswith("#") for line in source["text"].splitlines()):
            found.append(f"{source['path']}: it is declared {source['authority']} and no item is read from it. Number its "
                         "decisions or requirements, or declare it reference if it binds nothing.")
    return found


def status(case: Path, state: int) -> dict[str, Any]:
    dormant = (case / "global_spec.json").is_file() and not (case / FILE).is_file()
    counts: dict[str, int] = {}
    findings: list[dict[str, Any]] = []
    try:
        findings = [{"code": "SOURCE-UNDECLARED", "severity": "block", "message": message} for message in undeclared(case)]
        if not findings:
            for row in fates(case):
                name = "open" if row["open"] else row["fate"]
                counts[name] = counts.get(name, 0) + 1
                if _asked(case, state) and (why := due(row, state)):
                    findings.append({"code": "SOURCE-OPEN", "severity": "info", "key": row["key"], "source": row["source"],
                                     "message": f"{row['key']} — {row['title']}: {why}."})
    except (research.ResearchError, LedgerError) as error:
        findings = [{"code": "SOURCE-INVALID", "severity": "block", "message": str(error)}]
    return {"schema_version": STATUS_SCHEMA, "project_root": case.resolve().name, "state": state,
            "ready": dormant or not findings, "dormant": dormant,
            "summary": {**counts, "due": sum(item["code"] == "SOURCE-OPEN" for item in findings)}, "findings": findings}


def owed(case: Path, state: int) -> list[dict[str, str]]:
    """The items this state has to answer, each with its text: what an author is given without asking."""
    if status(case, state)["dormant"] or undeclared(case) or not _asked(case, state):
        return []
    return [{"key": row["key"], "source": row["source"], "why": why, "text": row["text"]}
            for row in fates(case) if (why := due(row, state))]


def settle(case: Path, key: str, entry: dict[str, Any]) -> dict[str, Any]:
    item = next((item for item in items(case) if item["key"] == key), None)
    if item is None:
        raise LedgerError(f"{key} is no item of the declared sources")
    entry = {name: value for name, value in entry.items() if value}
    if why := invalid(entry, _places(case), _tests(case)):
        raise LedgerError(f"{key}: {why}")
    ledger = load(case)
    if entry["fate"] == "deferred" and entry["release"] == ledger.get("release"):
        raise LedgerError(f"{key}: the release {entry['release']} has begun; it cannot wait for itself")
    ledger["entries"][key] = {**entry, "sha256": item["sha256"]}
    _write(case, ledger)
    return ledger["entries"][key]


def to_show(case: Path) -> list[dict[str, Any]]:
    """What the tests have to show: the items that became decisions of State 2, with the tests named for them."""
    return [{"key": row["key"], "title": row["title"], "decisions": decisions, "tests": row.get("tests") or []}
            for row in fates(case) if not row["open"] and row["fate"] == "recorded"
            and (decisions := [name for name in row["at"] if name.startswith("A")])]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "open", "set", "begin", "tests"):
        command = commands.add_parser(name)
        command.add_argument("case", type=Path)
        if name == "set":
            command.add_argument("key")
            command.add_argument("fate", choices=FATES)
            command.add_argument("--at", nargs="+")
            command.add_argument("--test", dest="tests", action="append")
            command.add_argument("--reason")
        if name in ("set", "begin"):
            command.add_argument("--release", required=name == "begin")
        if name in ("status", "open", "set"):
            command.add_argument("--state", type=int, choices=STATES, required=name != "set")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.case.is_dir():
        parser.error(f"{args.case} is not a case directory")
    try:
        if args.command == "status":
            report = status(args.case, args.state)
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else
                  f"Sources, State {args.state}: {'ready' if report['ready'] else 'open'} {report['summary']}"
                  + "".join(f"\n  {item['message']}" for item in report["findings"]))
            return 0 if report["ready"] else 1
        if args.command == "set":
            payload: Any = settle(args.case, args.key, {name: getattr(args, name) for name in (
                "fate", "at", "tests", "reason", "release", "state")})
        elif args.command == "begin":
            payload = {**load(args.case), "release": args.release}
            _write(args.case, payload)
            payload = [row["key"] for row in fates(args.case) if row["open"] and row["fate"] == "deferred"]
        else:
            payload = to_show(args.case) if args.command == "tests" else owed(args.case, args.state)
        if args.command == "open" and not args.json:
            print("\n\n".join(f"## {item['key']} ({item['source']})\n{item['why']}\n\n{item['text']}" for item in payload))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (research.ResearchError, LedgerError, OSError) as error:
        print(f"source_ledger: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
