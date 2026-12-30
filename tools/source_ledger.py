#!/usr/bin/env python3
"""What became of every decision and requirement the owner gave the case.

    python tools/source_ledger.py status examples/<case> --state 0 --json
    python tools/source_ledger.py open examples/<case> --state 2          # with the text of each, for the author
    python tools/source_ledger.py check examples/<case> --state 2         # asks a model once per unknown item; quota
    python tools/source_ledger.py place examples/<case>                   # which part of a delegated decision is written in; quota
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
opens with an id; ``delegated``, the same, for what the orchestrator decided under the owner's delegation: only the part
``place`` finds to belong to States 0-2 is written in and checked (decision_place.py); ``requirements``, every such heading and every row of a table whose first column is the id;
``marked``, every passage a line opens with the bold ``mark`` of its declaration; ``reference``, none. The numbered
decisions of State 0 are items of States 1-2.

A decision that is cited is not yet carried: on PresuPro all 18 omissions the researches found in decisions with an id
were in decisions the texts named. So ``check`` asks a model about each item of a source, statement by statement
(source_check.py), and a statement the texts do not say keeps the item open. An entry in ``source_ledger.json`` speaks
before the check: what is replaced, deferred, outside or asked is the author's to say. A numbered decision of State 0
has a place where a later state names it, or in the decision its text says it was ``Replaced by``.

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

import decision_place
import source_check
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
    if authority in ("owner", "delegated", "requirements"):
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


def delegated(case: Path) -> list[dict[str, Any]]:
    """The decisions the orchestrator took under the owner's delegation, but for those the ledger replaced or left out."""
    found = [item for source in (research.declaration(case) or {}).get("sources", []) if source["authority"] == "delegated"
             for item in _source_items(source)]
    entries = load(case)["entries"] if found else {}
    return [item for item in found if not ((entry := entries.get(item["key"])) and entry.get("sha256") == item["sha256"]
                                           and entry.get("fate") in ("replaced", "outside"))]


def _unplaced(case: Path) -> list[tuple[dict[str, Any], str]]:
    """The delegated decisions whose part for States 0-2 is not known."""
    records = decision_place.load(case)
    return [(item, why) for item in delegated(case) if (why := decision_place.unplaced(item, records.get(item["key"])))]


def written(case: Path, item: dict[str, Any]) -> str:
    """The text of an item States 0-2 have to carry: of a delegated decision, the part placed there."""
    if item["authority"] != "delegated":
        return item["text"]
    record = decision_place.load(case).get(item["key"])
    if why := decision_place.unplaced(item, record):
        raise LedgerError(f"{item['key']}: {why}; run source_ledger.py place")
    return decision_place.written(item, record)


def source_text(case: Path, name: str) -> str:
    """A delegated source as a worker of States 0-2 is given it: the parts placed there and no other."""
    parts = [decision_place.written(item, record) for item in delegated(case) if Path(item["source"]).name == name
             and (record := decision_place.load(case).get(item["key"])) and not decision_place.unplaced(item, record)]
    return "\n\n".join(part for part in parts if part) + "\n"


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


def _named(item: dict[str, Any], texts: dict[int, str], places: set[str]) -> bool:
    """Whether the texts, or the column of a table of requirements, name a place of the item."""
    if item["authority"] == "requirements":
        return bool(set(ADDRESS.findall(item["answered_in"])) & places)
    states = STATES[1:] if item["authority"] == "state0" else STATES
    return bool(item["id"]) and any(re.search(rf"(?<![\w-]){re.escape(item['id'])}(?![\w-])", texts[state])
                                    for state in states)


def _sections(case: Path) -> list[tuple[str, str]]:
    """(decision, rule or model, its text) of States 0-2."""
    text = _texts(case, STATES)
    found = list(PLACE.finditer(text))
    return [(next(name for name in match.groups() if name),
             source_check.plain(text[match.start():after.start() if after else len(text)]))
            for match, after in zip(found, [*found[1:], None])]


def _set_aside(entry: dict[str, Any], item: dict[str, Any], release: str | None, state: int) -> str | None:
    """Why an entry no longer speaks for its item."""
    if entry.get("sha256") != item["sha256"]:
        return "its text changed since its fate was written"
    if entry.get("fate") == "deferred" and release == entry.get("release"):
        return f"it waited for the release {entry['release']}, which has begun"
    if entry.get("fate") == "later" and entry.get("state") in STATES and entry["state"] <= state:
        return f"it was left to State {entry['state']}"
    return None


def last_written(case: Path) -> int:
    return max((found for found, _ in question_documents.design_documents(case, STATES[-1])), default=0)


def _check_texts(case: Path, state: int) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8")
            for _, path in question_documents.design_documents(case, state)}


def fates(case: Path, state: int | None = None) -> list[dict[str, Any]]:
    """Every item with its fate, ``by`` the ledger, the check or the text; ``open`` says why it has none.

    The author's entry speaks first. Without one a decision of a source is ``unchecked`` until the check judged its
    statements; a numbered decision of State 0 has a place where a later state names it.
    """
    state = last_written(case) if state is None else state
    ledger, places, tests = load(case), _places(case), _tests(case)
    texts = {number: _texts(case, (number,)) for number in STATES}
    placed = decision_place.load(case)
    checks, documents, sections = source_check.load(case), source_check.plain(
        " ".join(_check_texts(case, state).values())), _sections(case)
    out = []
    for item in items(case):
        entry, record = ledger["entries"].get(item["key"]), checks.get(item["key"])
        row = {**item, "by": None, "fate": None, "open": None, "at": [], "unchecked": False,
               "cited": _named(item, texts, places)}
        aside = _set_aside(entry, item, ledger.get("release"), state) if entry else None
        if entry and not aside:
            row.update({name: value for name, value in entry.items() if name != "sha256"}, by="ledger",
                       open=invalid(entry, places, tests))
        elif item["authority"] == "state0":
            if (found := REPLACED.search(item["text"])) and found[1] in places:
                row.update(by="text", fate="replaced", at=[found[1]])
            elif row["cited"] and not aside:
                row.update(by="text", fate=CITED)
            else:
                row["open"] = aside or "nothing says what became of it"
        elif item["authority"] == "delegated" and not decision_place.unplaced(item, placed.get(item["key"])) \
                and not decision_place.written(item, placed[item["key"]]):
            row.update(by="place", fate="outside", reason="later states own all it decides")
        elif not source_check.holds(record, item, documents, state):
            row.update(unchecked=True, open=aside or ("it was not checked against the texts" if row["cited"]
                                                      else "nothing says what became of it"))
        elif missing := source_check.gaps(record):
            row.update(by="check", open="the texts do not say " + "; ".join(
                f"«{gap['statement']}» ({gap['verdict']}: {gap['note'].rstrip('.')})" for gap in missing))
        else:
            quotes = [kept["quote"] for kept in record["rows"] if kept["verdict"] == "carried"]
            later = [kept["state"] for kept in record["rows"] if kept["verdict"] == "later"]
            row.update(by="check", fate="later" if later else "recorded" if quotes else "outside",
                       at=sorted({name for name, text in sections if any(quote in text for quote in quotes)}),
                       **({"state": min(later)} if later else {}))
        out.append(row)
    return out


def _asked(case: Path, state: int) -> bool:
    """An item without a place is asked of the last state written: a decision taken at State 2 reopens no State 0."""
    return state >= last_written(case)


def due(row: dict[str, Any], state: int) -> str | None:
    """Why the item keeps this state open; None when it does not."""
    if row["authority"] == "state0" and state < STATES[-1]:
        return None  # States 1 and 2 together carry it
    if row["open"]:
        return row["open"]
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
    waits = 0
    findings: list[dict[str, Any]] = []
    try:
        findings = [{"code": "SOURCE-UNDECLARED", "severity": "block", "message": message} for message in undeclared(case)]
        if not findings:
            findings = [{"code": "SOURCE-UNPLACED", "severity": "block", "key": item["key"], "source": item["source"],
                         "message": f"{item['key']} — {item['title']}: {why}. The orchestrator took it: before it is written "
                                    "in, run python tools/source_ledger.py place examples/<case>."}
                        for item, why in _unplaced(case)]
        if not findings:
            rows = fates(case, state)
            for row in rows:
                name = "unchecked" if row["unchecked"] else "open" if row["open"] else row["fate"]
                counts[name] = counts.get(name, 0) + 1
            waits = _asked(case, state) and counts.get("unchecked", 0)
            for row in rows if _asked(case, state) and not waits else ():
                if why := due(row, state):
                    findings.append({"code": "SOURCE-OPEN", "severity": "block", "key": row["key"], "source": row["source"],
                                     "message": f"{row['key']} — {row['title']}: {why}."})
    except (research.ResearchError, LedgerError, source_check.CheckError) as error:
        findings = [{"code": "SOURCE-INVALID", "severity": "block", "message": str(error)}]
    return {"schema_version": STATUS_SCHEMA, "project_root": case.resolve().name, "state": state,
            "ready": dormant or not (findings or waits), "dormant": dormant,
            "summary": {**counts, "due": sum(item["code"] == "SOURCE-OPEN" for item in findings)}, "findings": findings}


def owed(case: Path, state: int) -> list[dict[str, str]]:
    """The items this state has to answer, each with its text: what an author is given without asking."""
    if status(case, state)["dormant"] or undeclared(case) or _unplaced(case) or not _asked(case, state):
        return []
    return [{"key": row["key"], "source": row["source"], "why": why, "text": written(case, row)}
            for row in fates(case, state) if (why := due(row, state)) and not (row["unchecked"] and row["cited"])]


def check(case: Path, state: int, provider: Any, only: list[str] | None = None) -> dict[str, Any]:
    """Ask a model about every decision whose standing in the texts is not known."""
    if problems := undeclared(case):
        raise LedgerError(problems[0])
    if state != last_written(case):
        raise LedgerError(f"State {last_written(case)} is the last one written: the check reads the texts up to it")
    if waiting := _unplaced(case):
        raise LedgerError(f"{waiting[0][0]['key']}: {waiting[0][1]}; run source_ledger.py place")
    pending = [{**row, "text": written(case, row)} for row in fates(case, state)
               if row["unchecked"] and (not only or row["key"] in only)]
    notes = {source["path"]: source["note"] for source in (research.declaration(case) or {}).get("sources", [])}
    return source_check.ask(case, state, pending, _check_texts(case, state), notes, provider)


def place(case: Path, provider: Any) -> dict[str, Any]:
    """Ask a model which part of every delegated decision without a place belongs to States 0-2."""
    if problems := undeclared(case):
        raise LedgerError(problems[0])
    notes = {source["path"]: source["note"] for source in (research.declaration(case) or {}).get("sources", [])}
    return decision_place.ask(case, [item for item, _ in _unplaced(case)], _check_texts(case, STATES[-1]), notes, provider)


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
    for name in ("status", "open", "place", "check", "set", "begin", "tests"):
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
        if name == "check":
            command.add_argument("--only", nargs="+", metavar="KEY")
        if name in ("place", "check"):
            command.add_argument("--provider", choices=("codex", "openai"), default="codex")
        if name in ("status", "open", "check", "set"):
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
        if args.command in ("place", "check"):
            from questions_workbench.provider import CodexCliProvider, OpenAIProvider

            provider = {"codex": CodexCliProvider, "openai": OpenAIProvider}[args.provider]()
            done = place(args.case, provider) if args.command == "place" else check(
                args.case, args.state, provider, args.only)
            print(json.dumps(done, ensure_ascii=False, indent=2))
            return 1 if done["failed"] else 0
        if args.command == "set":
            payload: Any = settle(args.case, args.key, {name: getattr(args, name) for name in (
                "fate", "at", "tests", "reason", "release", "state")})
        elif args.command == "begin":
            payload = {**load(args.case), "release": args.release}
            _write(args.case, payload)
            payload = [key for key, entry in payload["entries"].items() if entry.get("release") == args.release]
        else:
            payload = to_show(args.case) if args.command == "tests" else owed(args.case, args.state)
        if args.command == "open" and not args.json:
            print("\n\n".join(f"## {item['key']} ({item['source']})\n{item['why']}\n\n{item['text']}" for item in payload))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (research.ResearchError, LedgerError, source_check.CheckError, RuntimeError, OSError) as error:
        print(f"source_ledger: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
