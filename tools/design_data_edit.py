#!/usr/bin/env python3
"""Change a property or a determinism flag together with its rationale.

A property (``sections.properties.<function>``: executable invariants) and a
determinism flag (``sections.determinism.<function>``) live in
``60_data_closure.json``; each value has a placement (``placements``: address,
reason, source_refs) that says why it is there, and the function's purpose
lives in ``60_contract_plan.json``. Changing one without the others was
manual JSON surgery: on 2026-12-02 (client-portal, ``573db18a``) the property
of ``_context_from_validation`` was edited by hand and its new source ref was
written on the previous line, and earlier a whole file was reordered by a
rewrite.

This tool changes the value, its placement and optionally the purpose in one
step and writes both files in their canonical form (two-space JSON, key and
list order kept). It refuses a change without a reason, a function the
contract plan does not declare, and a property expression that does not parse.
It does not project: run ``design_spec_projection.py --apply`` afterwards, as
the output says.

    python tools/design_data_edit.py examples/<case> property <function> \\
        --set "<expr>" [--index N] --reason "<why>" --ref decision:A5 [--ref ...]
    python tools/design_data_edit.py examples/<case> property <function> --add "<expr>" --reason ... --ref ...
    python tools/design_data_edit.py examples/<case> property <function> --remove [--index N]
    python tools/design_data_edit.py examples/<case> determinism <function> --set true|false --reason ... --ref ...
    python tools/design_data_edit.py examples/<case> determinism <function> --remove
"""
from __future__ import annotations

import argparse
import ast
import difflib
import json
import sys
from pathlib import Path
from typing import Any

import design_stage6_data as data_closure

CONTRACT_PLAN = "60_contract_plan.json"


class EditError(ValueError):
    pass


def canonical(payload: Any) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _read(path: Path) -> tuple[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise EditError(f"missing {path.name}") from exc
    try:
        return text, json.loads(text)
    except json.JSONDecodeError as exc:
        raise EditError(f"invalid JSON in {path.name}: {exc}") from exc


def _plan_functions(plan: Any) -> dict[str, dict[str, Any]]:
    entries = plan.get("functions") if isinstance(plan, dict) else None
    return {entry["function"]: entry for entry in entries or ()
            if isinstance(entry, dict) and isinstance(entry.get("function"), str)}


def _check_expression(expression: str) -> None:
    if not expression.strip():
        raise EditError("a property expression is empty")
    try:
        ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise EditError(f"the property does not parse as a Python expression: {exc.msg} "
                        f"(column {exc.offset}): {expression}") from exc


def _insert_sorted(mapping: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    """A new key goes where it sorts when the mapping is sorted, else at the end."""
    if key in mapping or list(mapping) != sorted(mapping):
        return {**mapping, key: value}
    items = sorted([*mapping.items(), (key, value)], key=lambda item: item[0])
    return dict(items)


def _placement_index(placements: list[Any], address: str) -> int | None:
    for index, entry in enumerate(placements):
        if isinstance(entry, dict) and entry.get("address") == address:
            return index
    return None


def _insert_placement(placements: list[Any], entry: dict[str, Any], section: str) -> None:
    """After the last placement of the same section, else at the end."""
    last = None
    for index, existing in enumerate(placements):
        if isinstance(existing, dict) and str(existing.get("address", "")).startswith(section + "."):
            last = index
    placements.insert(len(placements) if last is None else last + 1, entry)


def edit(project: Path, section: str, function: str, *, set_value: Any = None, add: str | None = None,
         remove: bool = False, index: int | None = None, reason: str | None = None,
         refs: list[str] | None = None, replace_refs: bool = False,
         purpose: str | None = None) -> dict[str, Any]:
    """Apply one change in memory and return the new texts and a summary (nothing written)."""
    refs = [ref.strip() for ref in refs or () if ref.strip()]
    closure_path, plan_path = project / data_closure.DEFAULT_FILE, project / CONTRACT_PLAN
    closure_text, closure = _read(closure_path)
    closure_before = canonical(closure)
    if not isinstance(closure, dict) or closure.get("schema_version") != data_closure.SCHEMA:
        raise EditError(f"{closure_path.name} is not a {data_closure.SCHEMA} file")
    plan_text, plan = _read(plan_path)
    plan_before = canonical(plan)
    functions = _plan_functions(plan)
    if function not in functions:
        raise EditError(f"{function} is not a function of {CONTRACT_PLAN}: a property or determinism flag "
                        "belongs to a declared function")
    sections = closure.get("sections")
    if not isinstance(sections, dict) or not isinstance(sections.get(section), dict):
        raise EditError(f"{closure_path.name} has no sections.{section} object")
    values: dict[str, Any] = sections[section]
    address = f"{section}.{function}"
    placements = closure.get("placements")
    if not isinstance(placements, list):
        raise EditError(f"{closure_path.name} placements must be a list")
    at = _placement_index(placements, address)
    before = values.get(function)

    if not remove and not (reason and reason.strip()):
        raise EditError("a change needs --reason: the rationale is the placement's reason")
    if at is None and not remove and not refs:
        raise EditError(f"{address} has no placement yet: give at least one --ref")

    if section == "properties":
        current = list(before) if isinstance(before, list) else []
        if remove:
            if not current:
                raise EditError(f"{function} has no property to remove")
            if index is None and len(current) > 1:
                raise EditError(f"{function} has {len(current)} properties: name one with --index")
            del current[index or 0]
        elif add is not None:
            _check_expression(add)
            if add in current:
                raise EditError(f"{function} already has this property")
            current.append(add)
        else:
            if not isinstance(set_value, str):
                raise EditError("property --set takes an expression")
            _check_expression(set_value)
            if not current:
                current = [set_value]
            else:
                if index is None and len(current) > 1:
                    raise EditError(f"{function} has {len(current)} properties: name one with --index or use --add")
                position = index or 0
                if not 0 <= position < len(current):
                    raise EditError(f"--index {position} is outside the {len(current)} properties of {function}")
                current[position] = set_value
        after: Any = current or None
    else:
        if add is not None or index is not None:
            raise EditError("determinism takes --set true|false or --remove")
        if remove:
            if function not in values:
                raise EditError(f"{function} has no determinism flag to remove")
            after = None
        else:
            if not isinstance(set_value, bool):
                raise EditError("determinism --set takes true or false")
            after = set_value

    if after is None:
        values.pop(function, None)
        if at is not None:
            del placements[at]
    else:
        sections[section] = values = _insert_sorted(values, function, after) if function not in values else {
            **values, function: after}
        if at is None:
            _insert_placement(placements, {"address": address, "reason": reason.strip(), "source_refs": refs},
                              section)
        else:
            entry = dict(placements[at])
            if reason and reason.strip():
                entry["reason"] = reason.strip()  # a removal of one of several values may keep the old reason
            old_refs = [] if replace_refs else list(entry.get("source_refs") or [])
            entry["source_refs"] = old_refs + [ref for ref in refs if ref not in old_refs]
            if not entry["source_refs"]:
                raise EditError(f"{address} would be left without source_refs")
            placements[at] = entry

    old_purpose = functions[function].get("purpose")
    if purpose is not None:
        if not purpose.strip():
            raise EditError("--purpose is empty")
        functions[function]["purpose"] = purpose.strip()

    if canonical(closure) == closure_before and canonical(plan) == plan_before:
        raise EditError(f"{address} already holds this value, reason and refs: nothing to change")

    return {
        "address": address,
        "before": before,
        "after": after,
        "placement": None if after is None else placements[_placement_index(placements, address)],
        "purpose": None if purpose is None else {"before": old_purpose, "after": purpose.strip()},
        "texts": {
            closure_path: (closure_text, canonical(closure)),
            **({plan_path: (plan_text, canonical(plan))} if purpose is not None else {}),
        },
    }


def _parse_bool(value: str) -> bool:
    lowered = value.strip().lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    raise EditError("determinism --set takes true or false")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("section", choices=["property", "determinism"])
    parser.add_argument("function")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--set", dest="set_value", help="property expression, or true/false for determinism")
    action.add_argument("--add", help="append one more property expression")
    action.add_argument("--remove", action="store_true", help="remove the value (and its placement when none is left)")
    parser.add_argument("--index", type=int, help="which property of the function, from 0")
    parser.add_argument("--reason", help="the placement's reason: why the value is what it is (replaces the old one)")
    parser.add_argument("--ref", action="append", default=[], help="a source ref (decision:A5, owner:..., state5:...)")
    parser.add_argument("--replace-refs", action="store_true", help="the given refs replace the old ones")
    parser.add_argument("--purpose", help=f"also set the function's purpose in {CONTRACT_PLAN}")
    parser.add_argument("--dry-run", action="store_true", help="show the change, write nothing")
    args = parser.parse_args(argv)
    project = args.project.resolve()
    section = "properties" if args.section == "property" else "determinism"
    try:
        set_value: Any = args.set_value
        if section == "determinism" and set_value is not None:
            set_value = _parse_bool(set_value)
        result = edit(project, section, args.function, set_value=set_value, add=args.add, remove=args.remove,
                      index=args.index, reason=args.reason, refs=args.ref, replace_refs=args.replace_refs,
                      purpose=args.purpose)
    except EditError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"{result['address']}:")
    print(f"  before: {json.dumps(result['before'], ensure_ascii=False)}")
    print(f"  after:  {json.dumps(result['after'], ensure_ascii=False)}")
    if result["placement"] is not None:
        print(f"  reason: {result['placement']['reason']}")
        print(f"  source_refs: {', '.join(result['placement']['source_refs'])}")
    else:
        print("  placement removed")
    if result["purpose"] is not None:
        print(f"  purpose: {result['purpose']['after']}")
    for path, (old, new) in result["texts"].items():
        diff = difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0)
        changed = sum(1 for line in diff if line[:1] in "+-" and not line.startswith(("+++", "---")))
        print(f"  {path.name}: {changed} line(s) removed or added")
    if args.dry_run:
        print("dry run: nothing written")
        return 0
    for path, (_, new) in result["texts"].items():
        path.write_text(new, encoding="utf-8")
    report = data_closure.lint(project)
    errors = report["summary"]["errors"]
    print(f"design_stage6_data lint: {errors} error(s)")
    for finding in report["findings"]:
        if finding.get("severity") == "error":
            print(f"  {finding['code']}: {finding['message']}")
    print("next: python tools/design_spec_projection.py "
          f"{args.project} --apply, then python tools/design_behavior_checks.py {args.project}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
