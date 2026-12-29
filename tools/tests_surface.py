#!/usr/bin/env python3
"""The one surface the tests of a case enter by: what may be called, where it enters, which tests lean on it.

``tests/semantic/RUNTIME_SURFACE.md`` lists it in tables, before the authors of the tests start. A table whose first
column is `call` or `capability` is part of the list; that column names the calls, with their parameters:

    | call | reaches | ... |                      through the application's public surfaces
    | capability | enters | reaches | ... |       beside or below them

`enters` says how a capability gets there: `outside` (the environment, files, a start and a stop), or the seams it takes,
by the names State 6 gives them under "Test seams". No model is asked: names are held to names, and calls to parameters.

On Registry's first run 14 of 26 failed witnesses had no point named in the specification where the fixture could enter.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from questions_workbench.documents import design_documents

SURFACE = "tests/semantic/RUNTIME_SURFACE.md"
FIXTURE = "semantic_runtime"
FILE = "tests_surface.json"
SCHEMA = "spec_workbench_tests_surface.v1"
STATUS_SCHEMA = "spec_workbench_tests_surface_status.v1"
CONVENTIONS = "the conventions"


class SurfaceError(ValueError):
    pass


def _digest(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _ticked(text: str) -> list[str]:
    return re.findall(r"`([^`]+)`", text)


def rows(text: str) -> list[dict[str, Any]]:
    """Every row of the list: its calls with their parameters (None when it names none), and its other columns."""
    found, header = [], None
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            header = None
            continue
        cells = _cells(line)
        if header is None:
            header = [cell.lower() for cell in cells]
        elif header[0] in ("call", "capability") and not re.fullmatch(r"[\s|:-]+", line):
            calls = {}
            # a name after an arrow is part of the answer, not a call: `hold()` → gate with `release()`
            for name in re.findall(r"(?:^|[;,/]\s+)`([^`]+)`(?=\s*(?:→|[;,/]|$))", cells[0]):
                if match := re.fullmatch(r"([A-Za-z_][\w.]*)(\(.*\))?", name):
                    calls.setdefault(match[1], []).append(match[2])
            row = dict(zip(header, cells))
            found.append({"calls": calls, "name": ", ".join(calls) or cells[0], "reaches": row.get("reaches", ""), "enters": row.get("enters"),
                          "below": header[0] != "call", "sha256": _digest(line),
                          "told": any(re.match(r"\w+\(", said) for cell in cells[1:] for said in _ticked(cell))})
    return found


def unread(text: str) -> list[str]:
    """Calls the list means to give and `rows` cannot read: words stand between the call and its arrow."""
    found, table = [], False
    for line in text.splitlines():
        if not line.lstrip().startswith("|"):
            table = False
            continue
        first = _cells(line)[0]
        if not table and first.lower() not in ("call", "capability"):
            continue
        table = True
        found += re.findall(r"(?:^|[;,/]\s+)`([A-Za-z_][\w.]*\([^`]*\))`(?!\s*(?:→|[;,/]|$))", first)
    return found


def seams(case: Path) -> dict[str, str]:
    """The points State 6 names under "Test seams", by the first words in bold of each item."""
    found = {}
    for state, path in design_documents(case, 6):
        if state == 6 and (section := re.search(r"(?ms)^(#+) Test seams\s*$(.*?)(?=^#{1,2} |\Z)", path.read_text(encoding="utf-8"))):
            for item in re.findall(r"(?m)^[-*] \*\*(.+?)\*\*", section[2]):
                names = _ticked(item) or [item.strip(" .")]
                found.update({name: item for name in names})
    return found


def _accepts(signature: str | None, call: ast.Call, common: set[str]) -> bool:
    """`common` are the parameters the conventions give every call, as in `actor=…`."""
    if signature is None:
        return True
    try:
        args = ast.parse(f"def f{signature.replace('…', 'None')}: pass").body[0].args
    except SyntaxError:
        return True  # prose, not parameters
    names = [arg.arg for arg in (*args.posonlyargs, *args.args)]
    spread = any(isinstance(arg, ast.Starred) for arg in call.args) or any(word.arg is None for word in call.keywords)
    given = {word.arg for word in call.keywords if word.arg}
    own = {*names, *(arg.arg for arg in args.kwonlyargs)}
    if not args.vararg and len(call.args) > len(names):
        return False
    if not args.kwarg and given - own - common:
        return False
    needed = {*names[:len(names) - len(args.defaults)],
              *(arg.arg for arg, value in zip(args.kwonlyargs, args.kw_defaults) if value is None)}
    return spread or not needed - given - set(names[:len(call.args)])


def _chain(node: ast.AST, known: dict[str, str]) -> str | None:
    """`rt.clock.set` as `clock.set`; "" for the fixture itself; None for anything else."""
    if isinstance(node, ast.Name):
        return known.get(node.id)
    if isinstance(node, ast.Attribute) and (base := _chain(node.value, known)) is not None:
        return f"{base}.{node.attr}" if base else node.attr
    return None


def _known(tree: ast.Module) -> dict[str, str]:
    """The names a file gives the fixture: the parameter, what it is assigned to, the parameters it is handed to."""
    functions = {node.name: [arg.arg for arg in node.args.args] for node in ast.walk(tree)
                 if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    known = {FIXTURE: ""}
    while True:
        size = len(known)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, (ast.Name, ast.Attribute)) \
                    and _chain(node.value, known) is not None:
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        known.setdefault(target.id, _chain(node.value, known))
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in functions:
                given = [*zip(functions[node.func.id], node.args), *((word.arg, word.value) for word in node.keywords if word.arg)]
                for name, value in given:
                    if (chain := _chain(value, known)) is not None:
                        known.setdefault(name, chain)
        if len(known) == size:
            return known


def of_file(name: str, text: str) -> dict[str, dict[str, Any]]:
    """Every test of a file with the calls it makes, its helpers' included, as [name, line, the call itself or None]."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError) as error:
        raise SurfaceError(f"{name}: {error}") from error
    found, known = {}, _known(tree)
    bodies = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    used: dict[str, list[tuple[str, int, ast.Call | None]]] = {}
    names: dict[str, set[str]] = {}
    for one, body in bodies.items():
        calls = {id(node.func): node for node in ast.walk(body) if isinstance(node, ast.Call)}
        inner = {id(node.value) for node in ast.walk(body) if isinstance(node, ast.Attribute)}
        used[one] = [(chain, node.lineno, calls.get(id(node))) for node in ast.walk(body)
                     if isinstance(node, ast.Attribute) and id(node) not in inner and (chain := _chain(node, known))]
        names[one] = {node.id for node in ast.walk(body) if isinstance(node, ast.Name)} & bodies.keys()
    for test in bodies:
        if test.startswith("test_"):
            reached, queue = set(), [test]
            while queue:
                if (one := queue.pop()) not in reached:
                    reached.add(one)
                    queue += names[one]
            found[f"{Path(name).stem}::{test}"] = {"file": name, "calls": [call for one in sorted(reached) for call in used[one]]}
    return found


def tests(case: Path) -> dict[str, dict[str, Any]]:
    """Every test of the case, as ``of_file`` reads it."""
    return {test: body for path in sorted((case / "tests/semantic").glob("test_*.py"))
            for test, body in of_file(path.name, path.read_text(encoding="utf-8")).items()}


def _listed(chain: str, listed: dict[str, dict[str, Any]]) -> str | None:
    parts = chain.split(".")
    return next((name for size in range(len(parts), 0, -1) if (name := ".".join(parts[:size])) in listed), None)


def _made(body: dict[str, Any], listed: Any) -> list[tuple[str, int, ast.Call | None]]:
    """The calls of a test; `ticking = rt.clock` alone is none while the list has `clock.set`."""
    return [(chain, line, call) for chain, line, call in body["calls"]
            if call is not None or chain in listed or not any(name.startswith(f"{chain}.") for name in listed)]


def _conventions(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("|"))


def load(case: Path) -> dict[str, Any]:
    path = case / FILE
    if not path.is_file():
        return {"schema_version": SCHEMA, "tests": {}}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise SurfaceError(f"{FILE} is not JSON: {error}") from error
    if not isinstance(record, dict) or record.get("schema_version") != SCHEMA or not isinstance(record.get("tests"), dict):
        raise SurfaceError(f"{FILE} must carry schema_version {SCHEMA} and tests")
    return record


def _leans(case: Path) -> dict[str, dict[str, str]]:
    """What each test rests on: the rows of its calls, by digest."""
    text = (case / SURFACE).read_text(encoding="utf-8")
    listed = {name: row for row in rows(text) for name in row["calls"]}
    return {test: {CONVENTIONS: _digest(_conventions(text)),
                   **{name: listed[name]["sha256"] for chain, _, _ in _made(body, listed) if (name := _listed(chain, listed))}}
            for test, body in tests(case).items()}


def align(case: Path, only: list[str] | None = None) -> int:
    """The author has read the surface as it stands against these tests (all of them, or by file or name)."""
    leans, record = _leans(case), load(case)
    chosen = [test for test in leans if not only or any(name in (test, *test.split("::")) for name in only)]
    if not chosen:
        raise SurfaceError("no such tests")
    record["tests"] = dict(sorted({**{test: kept for test, kept in record["tests"].items() if test in leans},
                                   **{test: dict(sorted(leans[test].items())) for test in chosen}}.items()))
    (case / FILE).write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(chosen)


def _list_findings(case: Path, listed: list[dict[str, Any]], stop: Any) -> None:
    documents = [(state, path.read_text(encoding="utf-8")) for state, path in design_documents(case, 7) if state >= 3]
    modules = set(re.findall(r"(?m)^#+ .*?`?([a-z][a-z0-9_]*)`?\s*$", "\n".join(text for state, text in documents if state in (3, 7))))
    words = set(re.findall(r"\w+", "\n".join(text for state, text in documents if state > 3)))
    points, taken = seams(case), set()
    for call in unread((case / SURFACE).read_text(encoding="utf-8")):
        stop("SURFACE-UNREAD-CALL", f"`{call}` is followed by words: write `call` → answer, and the rest in a column of its own", call)
    for row in listed:
        name = row["name"]
        for reached in _ticked(row["reaches"]):
            if (match := re.fullmatch(r"([a-z][a-z0-9_]*)\.(\w+)(?:\.\w+)*", reached)) and match[1] in modules and match[2] not in words:
                stop("SURFACE-UNKNOWN-NAME", f"{name} reaches `{reached}`, which States 4 to 7 do not name", name)
        if not row["below"]:
            continue
        if not row["enters"]:
            stop("SURFACE-NO-ENTRY", f"{name} does not say where it enters: `outside`, or a seam of State 6", name)
            continue
        for entry in _ticked(row["enters"]) or [row["enters"]]:
            taken.add(entry)
            if entry != "outside" and entry not in points:
                stop("SURFACE-NO-SEAM", f"{name} enters by `{entry}`, which State 6 does not name under \"Test seams\"", name)
    for point in points.keys() - taken if any(row["enters"] for row in listed) else ():
        stop("SURFACE-SEAM-UNUSED", f"no capability enters by the seam `{point}`", point, "warning")


def _call_findings(known: dict[str, dict[str, Any]], text: str, by_name: dict[str, list[str | None]], stop: Any) -> None:
    """What the tests call beside the list, or with other parameters than it gives."""
    common = set(re.findall(r"`(\w+)=", _conventions(text)))
    unlisted: dict[str, set[str]] = {}
    wrong: dict[str, set[str]] = {}
    for test, body in known.items():
        for chain, line, call in _made(body, by_name):
            if (name := _listed(chain, by_name)) is None:
                unlisted.setdefault(chain, set()).add(test)
            elif call is not None and name == chain and not any(_accepts(one, call, common) for one in by_name[name]):
                wrong.setdefault(name, set()).add(f"{body['file']}:{line}")
    for chain, users in sorted(unlisted.items()):
        stop("TESTS-UNLISTED-CALL", f"{chain} is in no table of the surface; {len(users)} tests call it", chain, tests=sorted(users))
    for name, places in sorted(wrong.items()):
        stop("TESTS-WRONG-CALL", f"{name} is called with other parameters than the surface gives it: "
                                 f"{', '.join(sorted(places))}", name)


def _told_findings(known: dict[str, dict[str, Any]], listed: dict[str, dict[str, Any]], stop: Any) -> None:
    """Calls of an object whose row gives them in its text: nothing holds them to a name or to parameters."""
    told: dict[str, set[str]] = {}
    for body in known.values():
        for chain, _, call in body["calls"]:
            name = _listed(chain, listed)
            if call is not None and name and name != chain and listed[name]["told"]:
                told.setdefault(name, set()).add(chain)
    for name, chains in sorted(told.items()):
        stop("SURFACE-CALLS-IN-TEXT", f"{name} gives its calls in the text of its row, where nothing is checked: write each "
                                      f"in the first column: {', '.join(sorted(chains))}", name, "warning")


def held(case: Path, name: str, text: str) -> list[str]:
    """What stops a file that is not in the case yet: its syntax and its calls."""
    said: list[str] = []
    listed = (case / SURFACE).read_text(encoding="utf-8")
    by_name = {call: signatures for row in rows(listed) for call, signatures in row["calls"].items()}
    _call_findings(of_file(name, text), listed, by_name, lambda code, message, key, **more: said.append(message))
    return said


def status(case: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    known: dict[str, dict[str, Any]] = {}
    listed: list[dict[str, Any]] = []

    def stop(code: str, message: str, key: str, severity: str = "block", **more: Any) -> None:
        findings.append({"code": code, "severity": severity, "key": key, "message": message, **more})

    exists = (case / SURFACE).is_file()
    try:
        if exists:
            text = (case / SURFACE).read_text(encoding="utf-8")
            listed = rows(text)
            if not listed:
                stop("SURFACE-NO-LIST", f"{SURFACE} has no table that begins with `call` or `capability`", SURFACE)
            _list_findings(case, listed, stop)
            known = tests(case) if listed else {}
            by_name = {name: signatures for row in listed for name, signatures in row["calls"].items()}
            _call_findings(known, text, by_name, stop)
            _told_findings(known, {name: row for row in listed for name in row["calls"]}, stop)
            used = {_listed(chain, by_name) for body in known.values() for chain, _, _ in body["calls"]}
            for name in sorted(by_name.keys() - used) if known else ():
                stop("SURFACE-UNUSED", f"no test calls {name}", name, "warning")
            leans, aligned = _leans(case) if listed else {}, load(case)["tests"]
            fresh = sorted(leans.keys() - aligned.keys())
            if fresh:
                stop("TESTS-NOT-ALIGNED", f"{len(fresh)} tests were never read against the surface", "align", tests=fresh)
            moved: dict[str, list[str]] = {}
            for test in leans.keys() & aligned.keys():
                for name in {name for name, sha in aligned[test].items() if leans[test].get(name, sha) != sha}:
                    moved.setdefault(name, []).append(test)
            for name, users in sorted(moved.items()):
                stop("SURFACE-MOVED", f"{name} changed since {len(users)} tests were read against it", name, tests=sorted(users))
    except (SurfaceError, OSError) as error:
        stop("SURFACE-INVALID", str(error), SURFACE)
    return {"schema_version": STATUS_SCHEMA, "project_root": case.resolve().name,
            "ready": exists and not any(item["severity"] == "block" for item in findings),
            "summary": {"calls": sum(len(row["calls"]) for row in listed), "tests": len(known)}, "findings": findings}


def uses(case: Path) -> dict[str, dict[str, list[str]]]:
    """For each test, the calls it makes and the seams they take."""
    listed = {name: row for row in rows((case / SURFACE).read_text(encoding="utf-8")) for name in row["calls"]}
    out = {}
    for test, body in tests(case).items():
        names = sorted({name for chain, _, _ in _made(body, listed) if (name := _listed(chain, listed))})
        entries = {entry for name in names for entry in _ticked(listed[name]["enters"] or "")}
        out[test] = {"calls": names, "seams": sorted(entries - {"outside"})}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "uses", "align"):
        command = commands.add_parser(name)
        command.add_argument("case", type=Path)
        if name == "align":
            command.add_argument("--only", nargs="+", metavar="TEST", help="a file's stem, a test's name or both, joined by ::")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.case.is_dir():
        parser.error(f"{args.case} is not a case directory")
    try:
        if args.command == "status":
            report = status(args.case)
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else
                  f"Surface: {'ready' if report['ready'] else 'open'} {report['summary']}"
                  + "".join(f"\n  {item['severity']:7} {item['message']}" for item in report["findings"]))
            return 0 if report["ready"] else 1
        payload: Any = {"aligned": align(args.case, args.only)} if args.command == "align" else uses(args.case)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    except (SurfaceError, OSError) as error:
        print(f"tests_surface: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
