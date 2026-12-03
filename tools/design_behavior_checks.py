#!/usr/bin/env python3
"""Behaviour checks closure: every function the Factory can call is decided.

The Factory runs a required, blocking properties and determinism gate
(``verification/properties_checker.py``). It calls each function the
specification marks ``determinism: true`` twice with arguments built from the
contract's types, and checks each ``properties`` expression on generated
inputs. A specification that declares neither leaves that gate with nothing to
check, and OTK holds the build under CONTROL_CAUTION after the whole route has
run (Registry, OTK 20261128_223258). Nothing before Stage 9 asked for the
decision, because SPEC_STANDARD §14 lets the section be empty.

This closure asks for it where the material exists: after the contracts and
the notes, before the imports closure. A function is a *candidate* when the
Factory can build its arguments from its contract alone — every parameter a
primitive, a list of one, or a State 1 model that is not an interface; a method
only on such a model; a result that is not ``None``. Every candidate is decided:

- ``determinism`` true or false in ``60_data_closure.json`` (SPEC_STANDARD §14:
  false is nondeterminism the contract requires, never "not checked"); or
- excluded in ``72_behavior_checks.json`` with a reason from a closed set: its
  answer depends on state the arguments do not carry, the Factory cannot
  build its inputs, or its result compares by identity, so two equal answers
  are never ``==`` (an exception, a framework response or application object).

The last is not "not checked" in disguise. The Factory's checker compares two
calls with ``==``; a function that answers a new exception or ``Response`` on
each call is deterministic in meaning, yet ``true`` fails that required gate
and ``false`` would claim nondeterminism the contract requires. The reason is
refused for a result the Factory compares by value — a primitive type, or a
list or optional of one.

A ``true`` on a function the Factory cannot call is refused here: the
Factory's checker would count it an evidence gap and fail its required gate.
And when the case has candidates, at least one ``determinism: true`` or one
``properties`` entry must remain, so the gate checks something.

Each ``properties`` expression is read statically, as the Factory's checker
will evaluate it: every attribute ``<name>.<field>`` where ``<name>`` is a
parameter of the function, ``self`` of a method, or ``result``, and its
contract type is a State 1 model, must name a field (or a contracted method)
of that model, following chains through model-typed fields. A property that
reads a field its model lost passed every gate before and failed only at
Route B verify with an AttributeError, after a whole generation
(client-portal ``_context_from_validation``, 2026-12-02).

    python tools/design_behavior_checks.py examples/<case> [--json]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

import design_stage6_data
from spec_projection_workbench import projected_spec
from spec_projection_workbench.model import SpecProjectionError

CLOSURE_FILE = "72_behavior_checks.json"
SCHEMA = "spec_workbench_behavior_checks.v1"

# Why a candidate is not declared deterministic. Each names state the
# arguments do not carry, or the Factory's inability to call the function.
EXCLUSION_REASONS = {
    "reads_store": "its answer depends on the store's contents",
    "reads_files": "its answer depends on files outside its arguments",
    "reads_environment": "its answer depends on the process environment or configuration",
    "reads_clock": "its answer depends on the time of the call",
    "reads_random": "its answer depends on a random source",
    "holds_process_state": "its answer depends on state the process keeps between calls",
    "inputs_not_constructible": "the Factory cannot build valid arguments from the contract's types",
    "result_compares_by_identity": (
        "its result compares by identity (an exception, a framework response or application object), "
        "so the Factory's double run cannot compare two answers"
    ),
}

# Contract result types the Factory compares by value: an identity exclusion of one is refused.
_IDENTITY_REASON = "result_compares_by_identity"

# Contract type names the Factory's sample_for_type_string builds without a model.
PRIMITIVE_TYPES = {
    "any", "bool", "int", "float", "str", "bytes", "decimal", "datetime", "date", "time", "uuid", "list",
}

_SIGNATURE = re.compile(r"^\s*\((?P<params>.*)\)\s*->\s*(?P<result>.+?)\s*$", re.S)


def _split_params(text: str) -> list[str]:
    parts, depth, current = [], 0, []
    for char in text:
        if char in "[(":
            depth += 1
        elif char in "])":
            depth -= 1
        if char == "," and depth == 0:
            parts.append("".join(current).strip())
            current = []
            continue
        current.append(char)
    if "".join(current).strip():
        parts.append("".join(current).strip())
    return parts


def _model_kind(models: dict[str, Any], name: str) -> str | None:
    model = models.get(name)
    if not isinstance(model, dict):
        return None
    return str(model.get("kind") or "model")


def _type_constructible(type_text: str, models: dict[str, Any]) -> bool:
    """Whether the Factory's sample_for_type_string can build this type string."""
    text = type_text.strip()
    lowered = text.replace(" ", "").lower()
    if lowered.endswith("|none"):
        return _type_constructible(text.rsplit("|", 1)[0], models)
    if lowered.startswith("optional[") and lowered.endswith("]"):
        return _type_constructible(text[text.find("[") + 1:-1], models)
    if text.startswith("list[") and text.endswith("]"):
        return _type_constructible(text[5:-1], models)
    if lowered in PRIMITIVE_TYPES:
        return True
    kind = _model_kind(models, text)
    return kind is not None and kind != "interface"


def _compares_by_value(type_text: str) -> bool:
    """Whether a result of this type string is a primitive the Factory compares with ``==`` by value."""
    text = type_text.strip()
    lowered = text.replace(" ", "").lower()
    if lowered.endswith("|none"):
        return _compares_by_value(text.rsplit("|", 1)[0])
    if lowered.startswith("optional[") and lowered.endswith("]"):
        return _compares_by_value(text[text.find("[") + 1:-1])
    if text.startswith("list[") and text.endswith("]"):
        return _compares_by_value(text[5:-1])
    return lowered in PRIMITIVE_TYPES - {"any"}


def candidate(name: str, signature: str, models: dict[str, Any]) -> tuple[bool, str]:
    """(is a candidate, why not) for one contract."""
    match = _SIGNATURE.match(signature or "")
    if not match:
        return False, "the contract is not a signature"
    if match.group("result").strip() == "None":
        return False, "it answers nothing"
    params = _split_params(match.group("params"))
    if "." in name:
        owner = name.split(".", 1)[0]
        kind = _model_kind(models, owner)
        if kind is None or kind == "interface":
            return False, f"its owner {owner} is not a State 1 model the Factory can build"
    for param in params:
        if param in {"self", "cls"} or param.startswith("*"):
            continue
        if ":" not in param:
            return False, f"parameter {param!r} has no type"
        type_text = param.split(":", 1)[1].split("=", 1)[0]
        if not _type_constructible(type_text, models):
            return False, f"parameter {param.split(':', 1)[0].strip()} of type {type_text.strip()} cannot be built"
    return True, ""


def _strip_optional(type_text: str) -> str:
    text = type_text.strip()
    if text.replace(" ", "").lower().endswith("|none"):
        return _strip_optional(text.rsplit("|", 1)[0])
    lowered = text.replace(" ", "").lower()
    if lowered.startswith("optional[") and lowered.endswith("]"):
        return _strip_optional(text[text.find("[") + 1:-1])
    return text


def _record_model(models: dict[str, Any], type_text: str | None) -> str | None:
    """The State 1 record model a type string names (through ``| None``), or None."""
    if not type_text:
        return None
    name = _strip_optional(type_text)
    model = models.get(name)
    if not isinstance(model, dict) or model.get("kind") in {"enum", "interface"}:
        return None
    return name if isinstance(model.get("fields"), dict) else None


def _signature_types(name: str, signature: str) -> dict[str, str]:
    """Parameter and ``result`` types of one contract, as type strings."""
    match = _SIGNATURE.match(signature or "")
    if not match:
        return {}
    types: dict[str, str] = {"result": match.group("result").strip()}
    if "." in name:
        types["self"] = name.split(".", 1)[0]
    for param in _split_params(match.group("params")):
        if ":" not in param or param.startswith("*"):
            continue
        param_name, type_text = param.split(":", 1)
        types[param_name.strip()] = type_text.split("=", 1)[0].strip()
    return types


def _bound_names(tree: ast.AST) -> set[str]:
    """Names an expression binds itself (comprehension targets, lambda parameters, walrus)."""
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.comprehension):
            bound.update(n.id for n in ast.walk(node.target) if isinstance(n, ast.Name))
        elif isinstance(node, ast.Lambda):
            bound.update(arg.arg for arg in node.args.args + node.args.kwonlyargs)
        elif isinstance(node, ast.NamedExpr) and isinstance(node.target, ast.Name):
            bound.add(node.target.id)
    return bound


def _model_attributes(models: dict[str, Any], contracts: dict[str, Any], model: str) -> set[str]:
    fields = models[model].get("fields") or {}
    methods = {key.split(".", 1)[1] for key in contracts if key.startswith(model + ".")}
    return set(fields) | methods


def property_field_findings(
    function: str, expressions: list[Any], contracts: dict[str, Any], models: dict[str, Any]
) -> list[dict[str, Any]]:
    """Blocking findings for attributes a property reads that its argument's model does not have."""
    findings: list[dict[str, Any]] = []
    types = _signature_types(function, str(contracts.get(function) or ""))
    for position, expression in enumerate(expressions):
        if not isinstance(expression, str):
            continue
        edit = (f"python tools/design_data_edit.py <case> property {function} --set '<corrected expression>' "
                + (f"--index {position} " if len(expressions) > 1 else "")
                + "--reason '<why the invariant is what it is>' --ref <decision or source>")
        # The Factory's checker evaluates "A implies B" as two Python expressions.
        parts = expression.split(" implies ", 1) if " implies " in expression else [expression]
        for part in parts:
            try:
                tree = ast.parse(part.strip(), mode="eval")
            except SyntaxError as exc:
                findings.append({"code": "BC010", "severity": "block", "function": function,
                                 "expression": expression, "edit": edit,
                                 "message": (f"properties.{function}: {expression!r} is not a Python expression "
                                             f"the Factory's checker can evaluate: {exc.msg}")})
                continue
            bound = _bound_names(tree)
            reported: set[tuple[str, str]] = set()
            for node in ast.walk(tree):
                if not isinstance(node, ast.Attribute):
                    continue
                chain: list[str] = []
                base: ast.AST = node
                while isinstance(base, ast.Attribute):
                    chain.append(base.attr)
                    base = base.value
                if not isinstance(base, ast.Name) or base.id in bound or base.id not in types:
                    continue
                chain.reverse()
                model = _record_model(models, types[base.id])
                path = base.id
                for attr in chain:
                    if model is None:
                        break
                    if attr not in _model_attributes(models, contracts, model):
                        key = (path, attr)
                        if key not in reported:
                            reported.add(key)
                            findings.append({
                                "code": "BC009", "severity": "block", "function": function,
                                "expression": expression, "missing_field": f"{model}.{attr}", "edit": edit,
                                "message": (f"properties.{function}: {expression!r} reads {path}.{attr}, but "
                                            f"{path} is {model}, whose fields are "
                                            f"{sorted(models[model].get('fields') or {})}: the Factory's "
                                            "checker would fail with AttributeError at Route B verify"),
                            })
                        break
                    path = f"{path}.{attr}"
                    model = _record_model(models, (models[model].get("fields") or {}).get(attr))
    return findings


def _load_closure(project: Path, findings: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    path = project / CLOSURE_FILE
    if not path.is_file():
        return {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        findings.append({"code": "BC000", "severity": "block", "message": f"invalid JSON in {CLOSURE_FILE}: {exc}"})
        return {}
    if not isinstance(payload, dict) or payload.get("schema_version") != SCHEMA:
        findings.append({"code": "BC000", "severity": "block",
                         "message": f"{CLOSURE_FILE} must declare schema_version {SCHEMA!r}"})
        return {}
    excluded = payload.get("excluded")
    if not isinstance(excluded, dict):
        findings.append({"code": "BC000", "severity": "block", "message": f"{CLOSURE_FILE} excluded must be an object"})
        return {}
    return excluded


def coverage(project: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    try:
        spec = projected_spec(project)
    except (SpecProjectionError, ValueError, OSError) as exc:
        return {
            "summary": {"handoff_ready": False, "blocks": 1, "candidates": 0},
            "findings": [{"code": "BC000", "severity": "block",
                          "message": f"the case does not project, so its contracts cannot be read: {exc}"}],
        }
    contracts = spec.get("contracts") if isinstance(spec.get("contracts"), dict) else {}
    models = spec.get("models") if isinstance(spec.get("models"), dict) else {}
    try:
        sections = design_stage6_data.load(project).get("sections") or {}
    except ValueError as exc:
        sections = {}
        findings.append({"code": "BC000", "severity": "block", "message": f"the data closure cannot be read: {exc}"})
    determinism = sections.get("determinism") if isinstance(sections.get("determinism"), dict) else {}
    properties = sections.get("properties") if isinstance(sections.get("properties"), dict) else {}
    excluded = _load_closure(project, findings)

    candidates: dict[str, bool] = {}
    reasons: dict[str, str] = {}
    for name, signature in sorted(contracts.items()):
        ok, why = candidate(name, str(signature), models)
        candidates[name] = ok
        reasons[name] = why

    for name, entry in sorted(excluded.items()):
        if name not in contracts:
            findings.append({"code": "BC003", "severity": "block", "function": name,
                             "message": f"{CLOSURE_FILE} excludes {name}, which no contract names"})
            continue
        if name in determinism:
            findings.append({"code": "BC004", "severity": "block", "function": name,
                             "message": f"{name} is both decided in determinism and excluded; keep one"})
        if not candidates.get(name):
            findings.append({"code": "BC007", "severity": "block", "function": name,
                             "message": f"{name} is excluded but is no candidate ({reasons[name]}); remove the exclusion"})
        reason = entry.get("reason") if isinstance(entry, dict) else None
        why = entry.get("why") if isinstance(entry, dict) else None
        if reason not in EXCLUSION_REASONS:
            findings.append({"code": "BC002", "severity": "block", "function": name,
                             "message": f"{name}: exclusion reason must be one of {sorted(EXCLUSION_REASONS)}"})
        if reason == _IDENTITY_REASON:
            match = _SIGNATURE.match(str(contracts[name]))
            result = match.group("result") if match else ""
            if result and _compares_by_value(result):
                findings.append({"code": "BC008", "severity": "block", "function": name,
                                 "message": (f"{name}: its result {result.strip()} compares by value, so "
                                             f"{_IDENTITY_REASON} does not apply; decide its determinism")})
        if not isinstance(why, str) or not why.strip():
            findings.append({"code": "BC002", "severity": "block", "function": name,
                             "message": f"{name}: an exclusion states why, naming what its notes read"})

    for name, value in sorted(determinism.items()):
        if name not in contracts:
            findings.append({"code": "BC003", "severity": "block", "function": name,
                             "message": f"determinism.{name} names no contract"})
            continue
        if value is True and not candidates.get(name):
            findings.append({"code": "BC005", "severity": "block", "function": name,
                             "message": (f"determinism.{name} is true but the Factory cannot call it "
                                         f"({reasons[name]}): its checker counts that an evidence gap and fails "
                                         "its required gate; remove the entry")})

    undecided = [name for name, ok in sorted(candidates.items())
                 if ok and name not in determinism and name not in excluded]
    for name in undecided:
        findings.append({"code": "BC001", "severity": "block", "function": name,
                         "message": (f"{name} {contracts[name]}: the Factory can call it; decide it — "
                                     "determinism true or false in 60_data_closure.json (SPEC_STANDARD §14), or an "
                                     f"exclusion in {CLOSURE_FILE} with a reason of {sorted(EXCLUSION_REASONS)}")})

    for name, expressions in sorted(properties.items()):
        if name not in contracts or not isinstance(expressions, list):
            continue
        findings.extend(property_field_findings(name, expressions, contracts, models))

    candidate_total = sum(1 for ok in candidates.values() if ok)
    checked = sum(1 for name, value in determinism.items() if value is True and candidates.get(name)) + len(properties)
    if candidate_total and not checked:
        findings.append({"code": "BC006", "severity": "block",
                         "message": ("no determinism: true and no properties entry remain: the Factory's required "
                                     "properties and determinism gate would check nothing and OTK would hold the "
                                     "build under CONTROL_CAUTION")})

    blocks = sum(1 for item in findings if item["severity"] == "block")
    return {
        "closure_file": CLOSURE_FILE,
        "summary": {
            "handoff_ready": blocks == 0,
            "blocks": blocks,
            "contracts": len(contracts),
            "candidates": candidate_total,
            "deterministic": sum(1 for value in determinism.values() if value is True),
            "nondeterministic": sum(1 for value in determinism.values() if value is False),
            "excluded": len(excluded),
            "undecided": len(undecided),
            "properties": len(properties),
        },
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.project.is_dir():
        print(f"design_behavior_checks: error: project directory not found: {args.project}", file=sys.stderr)
        return 2
    report = coverage(args.project)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        summary = report["summary"]
        print(
            "Behaviour checks: "
            + " ".join(f"{key}={str(value).lower() if isinstance(value, bool) else value}"
                       for key, value in sorted(summary.items()))
        )
        for finding in report["findings"]:
            print(f"  ✗ {finding['code']} {finding['message']}")
    return 0 if report["summary"]["handoff_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
