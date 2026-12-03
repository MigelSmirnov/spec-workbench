"""Which Factory verification files name what an export changes (export advisory).

A specification change that renames a field, drops a function or changes a
constant also invalidates the project's hand-written verification in the
Factory: the checks and stubs under ``verification/`` that its verify config
runs, and the behaviour fixtures beside the canonical spec. Nothing told the
author so; on 2026-12-02 Q32 (Registry v2, client-portal) changed
``ProjectValidationResult`` and removed ``list_active_projects``, and the
fixtures and the Registry stubs were found stale only by a full verify after
generation.

This module compares the Factory's accepted spec with the one being exported,
collects the names that changed, and lists every verification file that names
one of them as a whole identifier. It is advice for the author, never a gate:
the files live in the Factory and are repaired there after the export.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "spec_workbench_verification_impact.v1"
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
VERIFY_PATH = re.compile(r"verification/[A-Za-z0-9_./-]+\.(?:py|json|yaml|yml)")
SCANNED_SUFFIXES = (".py", ".json", ".yaml", ".yml")


def _named(name: str, text: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text) is not None


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _exported(spec: dict[str, Any]) -> set[str]:
    names: set[str] = set()
    for symbols in _dict(_dict(spec.get("imports")).get("internal")).values():
        if isinstance(symbols, list):
            names.update(symbol for symbol in symbols if isinstance(symbol, str))
    return names


def _constants(spec: dict[str, Any]) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for rule in _dict(spec.get("rules")).values():
        found.update(_dict(_dict(rule).get("constants")))
    return found


def _environment(spec: dict[str, Any]) -> dict[str, Any]:
    variables = _dict(_dict(spec.get("config")).get("runtime_environment_variables")).get("variables")
    return _dict(variables)


def changed_names(previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """The names an export changes, each with why, and the changed fields of changed models."""
    names: dict[str, str] = {}

    def mark(name: str, kind: str) -> None:
        names.setdefault(name, kind)

    old_contracts, new_contracts = _dict(previous.get("contracts")), _dict(current.get("contracts"))
    for name in sorted(set(old_contracts) - set(new_contracts)):
        mark(name.rsplit(".", 1)[-1], "removed function")
    for name in sorted(set(old_contracts) & set(new_contracts)):
        if old_contracts[name] != new_contracts[name]:
            mark(name.rsplit(".", 1)[-1], "changed signature")

    fields: dict[str, list[str]] = {}
    old_models, new_models = _dict(previous.get("models")), _dict(current.get("models"))
    for name in sorted(set(old_models) - set(new_models)):
        mark(name, "removed model")
    for name in sorted(set(old_models) & set(new_models)):
        if old_models[name] == new_models[name]:
            continue
        mark(name, "changed model")
        old_fields = _dict(_dict(old_models[name]).get("fields"))
        new_fields = _dict(_dict(new_models[name]).get("fields"))
        dropped = set(old_fields) - set(new_fields)
        retyped = {field for field in set(old_fields) & set(new_fields) if old_fields[field] != new_fields[field]}
        if dropped | retyped:
            fields[name] = sorted(dropped | retyped)

    old_constants, new_constants = _constants(previous), _constants(current)
    for name in sorted(set(old_constants) | set(new_constants)):
        if name not in new_constants:
            mark(name, "removed constant")
        elif name in old_constants and old_constants[name] != new_constants[name]:
            mark(name, "changed constant")

    old_env, new_env = _environment(previous), _environment(current)
    for name in sorted(set(old_env) | set(new_env)):
        if name not in old_env:
            mark(name, "added environment variable")
        elif name not in new_env:
            mark(name, "removed environment variable")
        elif old_env[name] != new_env[name]:
            mark(name, "changed environment variable")

    # last: whatever a module stopped exporting that no kind above named (a class, a constant
    # of a module without a backend rule)
    for name in sorted(_exported(previous) - _exported(current)):
        mark(name, "removed symbol")

    return {"names": dict(sorted(names.items())), "fields": fields}


def verification_files(factory_root: Path, project: str, project_root: Path) -> tuple[list[Path], str | None]:
    """The verify config's files, the verification modules they name (also by module or file
    stem: importlib, matrices), and the JSON beside the canonical spec but the spec itself."""
    verification = factory_root / "verification"
    config = verification / "configs" / f"{project}.yaml"
    files: set[Path] = set()
    base = project_root / "specs" / "base"
    if base.is_dir():
        files.update(path for path in base.glob("*.json") if path.name != "global_spec.json")
    if not config.is_file():
        return sorted(files), f"no verify config verification/configs/{project}.yaml"
    by_stem = {path.stem: path for path in verification.iterdir()
               if path.is_file() and path.suffix in SCANNED_SUFFIXES} if verification.is_dir() else {}
    found: set[Path] = set()
    todo: list[Path] = []

    def add(path: Path) -> None:
        if path.is_file() and path not in found:
            found.add(path)
            todo.append(path)

    for match in VERIFY_PATH.findall(config.read_text(encoding="utf-8", errors="replace")):
        add(factory_root / match)
    while todo:
        text = todo.pop().read_text(encoding="utf-8", errors="replace")
        for token in set(IDENTIFIER.findall(text)):
            if token in by_stem:
                add(by_stem[token])
    return sorted(files | found), None


def impact(factory_root: Path, project: str, project_root: Path,
           previous: dict[str, Any], current: dict[str, Any]) -> dict[str, Any]:
    """The verification files that name a changed name, for the export report."""
    if not previous:
        return {"schema_version": SCHEMA, "status": "not_applicable",
                "reason": "the project has no accepted specification yet", "changed": {}, "files": []}
    changed = changed_names(previous, current)
    files, note = verification_files(factory_root, project, project_root)
    hits: list[dict[str, Any]] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        named = [name for name in changed["names"] if _named(name, text)]
        # a field name is common ("status", "project_id"): only beside its model
        named += [f"{model}.{field}" for model, model_fields in changed["fields"].items()
                  if _named(model, text) for field in model_fields if _named(field, text)]
        if named:
            hits.append({"path": str(path.relative_to(factory_root)), "names": named})
    report: dict[str, Any] = {
        "schema_version": SCHEMA,
        "status": "checked",
        "changed": changed,
        "scanned": len(files),
        "files": hits,
    }
    if note:
        report["note"] = note
    return report


def summary_lines(report: dict[str, Any]) -> list[str]:
    """Human lines for the export output."""
    if report.get("status") != "checked":
        return []
    if not report["files"]:
        return [f"verification impact: none of {report['scanned']} verification files names a changed name"]
    lines = [f"verification impact: {len(report['files'])} of {report['scanned']} verification files name "
             "what this export changes; update them in the Factory before verify:"]
    for item in report["files"]:
        lines.append(f"  {item['path']}: {', '.join(item['names'])}")
    if report.get("note"):
        lines.append(f"  ({report['note']})")
    return lines


if __name__ == "__main__":  # pragma: no cover - manual inspection
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--factory-root", type=Path, required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--previous", type=Path, required=True, help="accepted global_spec.json")
    parser.add_argument("--current", type=Path, required=True, help="global_spec.json being exported")
    args = parser.parse_args()
    root = args.factory_root.resolve()
    result = impact(root, args.project, root / "projects" / args.project,
                    json.loads(args.previous.read_text(encoding="utf-8")),
                    json.loads(args.current.read_text(encoding="utf-8")))
    print(json.dumps(result, ensure_ascii=False, indent=2))
