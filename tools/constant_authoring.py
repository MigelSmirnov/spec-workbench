"""Author forms for the scalar constants of the data provider (data room).

A scalar constant (`string`, `positive_integer`, `boolean`, `string_tuple`,
`string_mapping`, SPEC_STANDARD 6.10) lives in one place,
``70_data_provider_closure.json``, but is named in several: the
``data_provider`` export list of State 3, the notes of its consumers, their
rows in ``65_imports.json``, the decision that owns it and the closure's own
rationale. On 2026-12-02 (client-portal, Registry v2) four path constants were
renamed into operation names and four literals of the notes became constants,
all of it by hand, because the data room knew only ``record_tuple`` tables.

``constant.set`` declares a new constant or changes one's value,
``constant.rename`` renames one (and may change its value),
``constant.remove`` removes one. Like the table forms, each is a template the
author fills, a preview with a digest and an apply with that digest, and each
needs source_refs and a basis.

The form writes only the provider closure. Every other place that names the
constant is listed in the preview as ``follow_up`` work (owner 2026-12-03: a
typo in a new name must stay in one file, where the preview shows it, and
not be copied into the notes, the modules and the imports).
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import authoring_form as forms
from record_tuple_workbench import (
    DATA_PROVIDER_CLOSURE, unique_object, prepare_patch, apply_patch,
    identity_findings, identity_trial,
)
import record_tuple_authoring as tables

SCHEMA = "spec_workbench_constant_form.v1"
SET = "constant.set"
RENAME = "constant.rename"
REMOVE = "constant.remove"
OPERATIONS = (SET, RENAME, REMOVE)
SCALAR_TYPES = ("string", "positive_integer", "boolean", "string_tuple", "string_mapping")
SYMBOL = re.compile(r"[A-Z][A-Z0-9_]*")
# Question rounds and reviews are history: they keep the names they were asked about.
HISTORY_DIRS = ("questions",)


def check_value(value_type, value):
    """SPEC_STANDARD 6.10 value types of a scalar constant."""
    if value_type not in SCALAR_TYPES:
        raise ValueError(f"value_type must be one of {', '.join(SCALAR_TYPES)}; "
                         "a record_tuple is a table: use create/add_rows")
    if value_type == "string":
        ok = isinstance(value, str) and value != ""
    elif value_type == "positive_integer":
        ok = type(value) is int and value > 0
    elif value_type == "boolean":
        ok = isinstance(value, bool)
    elif value_type == "string_tuple":
        ok = (isinstance(value, list) and value and all(isinstance(x, str) and x for x in value)
              and len(set(value)) == len(value))
    else:
        ok = (isinstance(value, dict) and value
              and all(isinstance(k, str) and k and isinstance(v, str) for k, v in value.items()))
    if not ok:
        raise ValueError(f"value {value!r} is not a valid {value_type} (SPEC_STANDARD 6.10)")


def _symbol(name, what="symbol"):
    if not isinstance(name, str) or not SYMBOL.fullmatch(name):
        raise ValueError(f"{what} must be an UPPER_SNAKE identifier, got {name!r}")
    return name


def _load(case):
    provider = case / DATA_PROVIDER_CLOSURE
    raw = provider.read_bytes()
    doc = json.loads(raw, object_pairs_hook=unique_object)
    ir = doc.get("backend_ir", {})
    if (doc.get("schema_version") != "spec_workbench_data_provider_backend_closure.v1"
            or doc.get("status") != "closed"
            or ir.get("kind") != "data_provider_backend"
            or ir.get("backend") != {"emitter": "python_constant_data_v1"}
            or not isinstance(ir.get("constants"), dict)):
        raise ValueError("expected a closed constant data-provider declaration")
    return provider, raw, doc, ir


def _scalar(ir, symbol):
    old = ir["constants"].get(symbol)
    if old is None:
        return None
    if not isinstance(old, dict) or old.get("value_type") not in SCALAR_TYPES:
        raise ValueError(f"{symbol} is not a scalar constant; a table is edited by create/add_rows")
    return old


def _reopen(case, symbol):
    return forms.return_address(case, "rules.data_provider_backend.constants." + symbol,
                                forms.command("design_data_room.py", case, "open", symbol))


def template(case: Path, operation, symbol):
    case = case.resolve()
    _symbol(symbol)
    before = tables._snapshot(case)
    _, _, doc, ir = _load(case)
    old = _scalar(ir, symbol)
    if operation not in OPERATIONS:
        raise ValueError("unsupported operation")
    if operation in (RENAME, REMOVE) and old is None:
        raise ValueError(f"{symbol}: no such constant to {operation.split('.')[1]}")
    current = tables._snapshot(case)
    forms.require_current(before, current, "generate the template again")
    form = {"schema_version": SCHEMA, "operation": operation, "symbol": symbol,
            "working_copy": str(case), "expected_constant": old,
            "value_types": list(SCALAR_TYPES),
            "read_set": current, "revision": forms.revision(current),
            "source_refs": [], "source_attestations": {}, "basis": "",
            "available_closure_refs": doc.get("source_refs", []),
            "return_to": _reopen(case, symbol)}
    if operation != REMOVE:
        form["value_type"] = None if old is None else old["value_type"]
        form["value"] = None if old is None else copy.deepcopy(old["value"])
    if operation == RENAME:
        form["new_symbol"] = ""
    return form


def _named(name, text):
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text) is not None


def _markdown(case):
    return sorted(p for p in case.rglob("*.md")
                  if not set(p.relative_to(case).parts[:-1]) & set(HISTORY_DIRS))


def _mentions(case, doc, name):
    """Every place of the case, but the provider's constants, that names ``name``."""
    places = []
    for path in _markdown(case):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _named(name, line):
                places.append({"path": path.relative_to(case).as_posix(), "line": number,
                               "text": line.strip()[:240]})
    imports = case / "65_imports.json"
    if imports.is_file():
        table = json.loads(imports.read_text(encoding="utf-8"))
        for scope, entry in sorted((table.get("scopes") or {}).items()):
            # a rejected row already says why the consumer does not read it: history
            for field in ("uses", "pending"):
                for row in (entry or {}).get(field) or []:
                    if isinstance(row, dict) and row.get("symbol") == name:
                        places.append({"path": "65_imports.json", "scope": scope, "field": field,
                                       "provider": row.get("provider"), "basis": row.get("basis")})
    for number, paragraph in enumerate(str(doc.get("rationale") or "").split("\n\n"), 1):
        if _named(name, paragraph):
            places.append({"path": DATA_PROVIDER_CLOSURE, "field": "rationale", "paragraph": number})
    return places


def _literal(value_type, value):
    """A pattern for the value written as a literal in a note, or None."""
    if value_type == "string":
        quoted = re.escape(value)
        return re.compile(rf"([\"'`]){quoted}\1")
    if value_type == "positive_integer":
        return re.compile(rf"(?<![\w.]){value}(?![\w.])")
    return None


def _literals(case, value_type, value):
    pattern = _literal(value_type, value)
    if pattern is None:
        return []
    return [{"path": path.name, "line": number, "text": line.strip()[:240]}
            for path in sorted(case.glob("80_notes*.md"))
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
            if pattern.search(line)]


def _follow_up(case, doc, op, symbol, target, old, new):
    """What the author edits by hand after the provider closure (never written here)."""
    work = []
    modules = case / "30_modules.md"
    exported = modules.is_file() and _named(target, modules.read_text(encoding="utf-8"))
    if new is not None:
        for other, constant in sorted(doc["backend_ir"]["constants"].items()):
            if other not in (symbol, target) and isinstance(constant, dict) and constant == new:
                work.append({"what": "same_value", "constant": other,
                             "do": f"{other} already holds this value: if it is the same value, the one "
                                   f"home is {other} (SPEC_STANDARD 15.4); if the match is chance, keep both"})
    if op == SET and old is None:
        if not exported:
            work.append({"what": "export", "path": "30_modules.md",
                         "do": f"add {target} to what data_provider owns (State 3), then its question round"})
        for place in _literals(case, new["value_type"], new["value"]):
            work.append({"what": "literal", **place,
                         "do": f"if the note means this value, name it: the imported {target} constant; "
                               f"then add the consumer's reads row for {target} in 65_imports.json"})
    elif op == SET:
        for place in _mentions(case, doc, symbol):
            work.append({"what": "reader", **place,
                         "do": f"check that the new value of {symbol} still holds here"})
    else:
        for place in _mentions(case, doc, symbol):
            if place.get("field") == "rationale":
                do = "a paragraph of history: leave it, or add why the constant changed"
            elif place["path"] == "65_imports.json":
                do = (f"use {target}" if op == RENAME else
                      "reject the row with the decision that removes the constant")
            elif place["path"] == "30_modules.md" and place.get("text") == symbol:
                do = (f"list {target} in its place among what data_provider owns" if op == RENAME
                      else "remove it from what data_provider owns")
            elif op == RENAME:
                do = f"name {target} instead of {symbol}"
            else:
                do = f"say what replaces {symbol}, or remove the sentence"
            work.append({"what": "mention", **place, "do": do})
        if op == RENAME and new is not None and old is not None and new["value"] != old["value"]:
            for place in _literals(case, old["value_type"], old["value"]):
                work.append({"what": "old_literal", **place,
                             "do": f"the old value of {symbol} written as a literal: check it"})
    work.append({"what": "then", "do": "propagate notes, reproject global_spec.json and run the rounds "
                 "authoring next names; the export reports the Factory verification files that "
                 "name the constant (verification_impact)"})
    return work


def _plan(case, form):
    case = case.resolve()
    if form.get("schema_version") != SCHEMA or form.get("working_copy") != str(case):
        raise ValueError("form schema or working copy does not match")
    op, symbol = form.get("operation"), _symbol(form.get("symbol"))
    if op not in OPERATIONS:
        raise ValueError(f"operation must be one of {', '.join(OPERATIONS)}")
    seen = form.get("read_set")
    if not isinstance(seen, dict) or form.get("revision") != forms.revision(seen):
        raise ValueError("form revision is invalid; generate a fresh template")
    current = tables._snapshot(case)
    provider, raw, doc, ir = _load(case)
    old = _scalar(ir, symbol)
    expected = form.get("expected_constant")
    if not tables._same(old, expected):
        raise ValueError(f"{symbol} changed since the template; generate it again")
    target = symbol
    new = None
    if op != REMOVE:
        new = {"value_type": form.get("value_type"), "value": form.get("value")}
        check_value(new["value_type"], new["value"])
    if op == RENAME:
        target = _symbol(form.get("new_symbol"), "new_symbol")
        if target == symbol:
            raise ValueError("new_symbol equals symbol; change the value with constant.set")
        if target in ir["constants"]:
            raise ValueError(f"{target} already exists; rename never overwrites")
    if op == REMOVE and len(ir["constants"]) == 1:
        raise ValueError("the provider would have no constants (SPEC_STANDARD 6.10)")
    if op == SET and old is not None and tables._same(old, new):
        return {"status": "no_op", "operation": op, "symbol": symbol,
                "return_to": _reopen(case, symbol)}, None
    forms.require_current(seen, current, "generate the template again")
    refs, basis = form.get("source_refs"), form.get("basis")
    if (not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r for r in refs)
            or len(set(refs)) != len(refs) or not isinstance(basis, str) or not basis.strip()):
        raise ValueError("provide exact source_refs (the decision that owns the value) and a basis")
    resolution = tables.resolve_source_refs(case, doc, refs, form.get("source_attestations", {}))

    updated = copy.deepcopy(doc)
    constants = dict(updated["backend_ir"]["constants"])
    constants.pop(symbol, None)
    if new is not None:
        constants[target] = new
    # 6.10: constants are emitted in alphabetical order; the closure keeps that order.
    updated["backend_ir"]["constants"] = dict(sorted(constants.items()))
    updated["source_refs"] = list(dict.fromkeys([*updated.get("source_refs", []), *refs]))
    rationale = updated.get("rationale", "")
    if not isinstance(rationale, str):
        raise ValueError("invalid provider rationale")
    lead = {SET: target, RENAME: f"{symbol} renamed {target}", REMOVE: f"{symbol} removed"}[op]
    paragraph = f"{lead}: {basis.strip()}"
    if paragraph not in rationale.split("\n\n"):
        updated["rationale"] = (rationale + "\n\n" if rationale else "") + paragraph

    originals = {provider: raw}
    root, patch, changed = prepare_patch(case, originals, {provider: updated})
    if set(changed) != {provider}:
        raise ValueError("expected a single provider-file patch")
    added = identity_trial(case, changed) - identity_findings(case)
    if added:
        raise ValueError("identity check would add findings: " + repr(sorted(added, key=str)))
    follow_up = _follow_up(case, doc, op, symbol, target, old, new)
    forms.require_current(current, tables._snapshot(case), "generate the template again")
    report = {"status": "preview", "operation": op, "symbol": symbol, "target": target,
              "before": old, "after": new, "working_copy": str(case),
              "revision": forms.revision(current), "source_refs": resolution,
              "basis": basis.strip(), "writes": [DATA_PROVIDER_CLOSURE],
              "follow_up": follow_up, "patch": patch,
              "return_to": _reopen(case, target if new is not None else symbol)}
    report["approval_digest"] = tables._digest({"report": report, "read_set": current, "form": form})
    return report, (root, patch, originals, changed, current)


def preview(case, form):
    return _plan(case, form)[0]


def apply(case, form, approval):
    report, plan = _plan(case, form)
    if plan is None:
        return report
    if not isinstance(approval, str) or approval != report["approval_digest"]:
        raise ValueError("explicit approval of this exact preview digest is required; nothing written")
    root, patch, originals, changed, current = plan
    forms.require_current(current, tables._snapshot(case.resolve()), "generate the template again")
    apply_patch(root, patch, originals, changed)
    return {**report, "status": "applied"}
