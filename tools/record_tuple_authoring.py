"""Author-facing create/add_rows forms over the shared record_tuple service.

No finding dispatch, automatic semantic inference, permission policy or
multi-file writing. Apply requires an explicitly approved preview digest.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

import authoring_form as forms
from record_tuple_workbench import (
    DATA_PROVIDER_CLOSURE, unique_object, read, check_key, validate_records,
    domain, declare_record_tuple, prepare_patch, apply_patch,
    identity_findings, identity_trial,
)

SCHEMA = "spec_workbench_record_tuple_form.v1"
CREATE = "record_tuple.create"
ADD = "record_tuple.add_rows"


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def _paths(case):
    # The stage parsers read Markdown recursively; the identity check and
    # declared consumers use these JSON artifacts. Do not digest the form itself.
    result = set(case.rglob("*.md"))
    for pattern in ("60_model_closure_*.json", "60_contracts.json",
                    "60_contract_plan.json", "65_imports.json", "70_*closure.json",
                    "global_spec.json"):
        result.update(case.glob(pattern))
    return sorted(p for p in result if p.is_file())


def _snapshot(case):
    paths = _paths(case)
    if any(p.is_symlink() for p in paths):
        raise ValueError("symlinked authoring sources are not supported")
    return forms.read_set(case, paths)


def _load(case, symbol, row_model=None):
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", symbol):
        raise ValueError("expected an UPPER_SNAKE table symbol")
    provider = case / DATA_PROVIDER_CLOSURE
    raw = provider.read_bytes()
    doc = json.loads(raw, object_pairs_hook=unique_object)
    ir = doc.get("backend_ir", {})
    if (doc.get("schema_version") != "spec_workbench_data_provider_backend_closure.v1"
            or doc.get("status") != "closed"
            or ir.get("kind") != "data_provider_backend"
            or type(ir.get("schema_version")) is not int
            or ir["schema_version"] not in (1, 2)
            or ir.get("backend") != {"emitter": "python_constant_data_v1"}
            or not isinstance(ir.get("constants"), dict)):
        raise ValueError("expected a closed v1/v2 constant data-provider declaration")
    old = ir["constants"].get(symbol)
    if symbol in ir["constants"] and not isinstance(old, dict):
        raise ValueError(f"{symbol}: invalid existing constant")
    if row_model is None:
        if old is None or old.get("value_type") != "record_tuple":
            raise ValueError(f"{symbol}: no existing record_tuple")
        row_model = old.get("row_model")
    models, owners = {}, {}
    for path in sorted(case.glob("60_model_closure_*.json")):
        declared = read(path)
        if declared.get("schema_version") != "spec_workbench_model_closure.v1" or declared.get("status") != "closed":
            raise ValueError(f"{path.name}: expected closed model declaration")
        for name, model in declared["models"].items():
            if name in models and models[name] != model:
                raise ValueError(f"conflicting declarations for {name}")
            models[name], owners[name] = model, path.name
    model = models.get(row_model)
    if not isinstance(model, dict) or not isinstance(model.get("fields"), dict) or not model["fields"]:
        raise ValueError(f"{row_model}: declare the row model in its owning room first")
    if model.get("identity") not in ("value", "entity"):
        raise ValueError(f"{row_model}: accepted row identity is required")
    return provider, raw, doc, ir, old, models, owners, row_model


def _reopen(case, symbol):
    return forms.return_address(case, "rules.data_provider_backend.constants." + symbol,
        forms.command("design_data_room.py", case, "open", symbol))


def template(case: Path, operation, symbol, *, row_model=None, key=None, total=False):
    case = case.resolve()
    before = _snapshot(case)
    _, _, doc, ir, old, models, owners, row_model = _load(case, symbol, row_model)
    if operation == CREATE:
        if old is not None:
            raise ValueError(f"{symbol} already exists; open it or use add_rows")
        if row_model is None:
            raise ValueError("create needs a declared row model")
    elif operation == ADD:
        if old is None or old.get("value_type") != "record_tuple" or "key" not in old:
            raise ValueError("add_rows requires an existing keyed record_tuple")
        key, total = old["key"], old.get("total", False)
        if "total" in old and total is not True:
            raise ValueError("existing total must be absent or true")
    else:
        raise ValueError("unsupported operation")
    fields = models[row_model]["fields"]
    check_key(models, fields, key, total)
    current = _snapshot(case)
    forms.require_current(before, current, "generate the template again")
    return {"schema_version": SCHEMA, "operation": operation, "symbol": symbol,
            "working_copy": str(case), "row_model": row_model, "key": key, "total": total,
            "row_model_source": owners[row_model], "row_identity": models[row_model]["identity"],
            "fields": fields, "finite_domains": {k: domain(models, v) for k, v in fields.items()
                                                  if domain(models, v) is not None},
            "existing_rows": [] if old is None else old["value"], "rows": [],
            "expected_table": old, "read_set": current, "revision": forms.revision(current),
            "allow_upgrade_v1": False, "provider_version": ir["schema_version"],
            "source_refs": [], "source_attestations": {}, "basis": "", "row_identity_reason": "",
            "available_closure_refs": doc.get("source_refs", []),
            "return_to": _reopen(case, symbol)}


def _same(a, b):
    return _digest(a) == _digest(b)


def _projection_impact(case, before, after, symbol):
    from design_data_room import _backend, _projection_references, reconcile_ir, DataRoomError, PROJECTION
    _, ir, status = _backend(case, PROJECTION)
    if ir is None:
        return {"status": "not_applicable" if status == "absent" else "not_judged",
                "reason": "field projection closure " + status}
    supplier = after["wiring"]["module"]
    if not _projection_references(ir, symbol, supplier):
        return {"status": "not_applicable", "reason": "table has no declared projection role"}

    def report(provider):
        try:
            return reconcile_ir(case, provider, ir)
        except DataRoomError as exc:
            return {"status": "invalid", "error": str(exc), "findings": []}

    previous, proposed = report(before), report(after)
    comparable = previous["status"] != "invalid" and proposed["status"] != "invalid"
    old = {_digest(f): f for f in previous["findings"]}
    new = {_digest(f): f for f in proposed["findings"]}
    added = [f for k, f in new.items() if k not in old] if comparable else []
    removed = [f for k, f in old.items() if k not in new] if comparable else []
    # When a missing table is restored, there is no valid baseline. Do not
    # describe the existing unresolved observations as newly introduced.
    # Still refuse a missing codec in the proposed state: it cannot be
    # established as pre-existing when comparison is unavailable.
    blocked = proposed["status"] == "invalid" or any(
        f["code"] == "action_field_without_codec"
        for f in (added if comparable else proposed["findings"]))
    return {"status": "blocked" if blocked else "checked",
            "before": previous, "after": proposed, "added_findings": added,
            "removed_findings": removed, "baseline_comparable": comparable}


def resolve_source_refs(case, doc, refs, attestations):
    """Resolve the author's source_refs against the case; shared by the data-room forms."""
    from design_data_room import _source_catalog, _resolve_ref
    catalog = _source_catalog(case)
    resolution = [_resolve_ref(ref, catalog) for ref in refs]
    if not isinstance(attestations, dict) or set(attestations) - set(refs):
        raise ValueError("source_attestations must name only selected source_refs")
    # Existing owner/carried references are legitimate historical evidence
    # even when the current address resolver cannot interpret their syntax.
    # Only the human author can attest them; dangling/ambiguous refs still fail.
    existing_refs = doc.get("source_refs", [])
    for item in resolution:
        ref = item["reference"]
        if item["status"] == "resolved":
            if ref in attestations:
                raise ValueError("source attestation is only for unsupported existing refs")
            continue
        reason = attestations.get(ref)
        if (item["status"] != "unsupported" or ref not in existing_refs
                or not isinstance(reason, str) or not reason.strip()):
            raise ValueError("source_refs must resolve uniquely or have an explicit attestation of an existing unsupported ref: "
                             + json.dumps(item, ensure_ascii=False))
        item["author_attestation"] = reason.strip()
        item["evidence_status"] = "author_attested_not_machine_resolved"
    return resolution


def _plan(case, form):
    case = case.resolve()
    if form.get("schema_version") != SCHEMA or form.get("working_copy") != str(case):
        raise ValueError("form schema or working copy does not match")
    op, symbol, row_model = form.get("operation"), form.get("symbol"), form.get("row_model")
    if op not in (CREATE, ADD):
        raise ValueError("only create and add_rows are supported")
    if not isinstance(row_model, str) or not row_model:
        raise ValueError("row_model is required")
    seen = form.get("read_set")
    if not isinstance(seen, dict) or form.get("revision") != forms.revision(seen):
        raise ValueError("form revision is invalid; generate a fresh template")
    current = _snapshot(case)
    provider, raw, doc, ir, old, models, _, _ = _load(case, symbol, row_model)
    fields = models[row_model]["fields"]
    key, total, rows = form.get("key"), form.get("total"), form.get("rows")
    validate_records(models, fields, key, rows, total if op == CREATE else False)
    if form.get("row_identity") != models[row_model]["identity"]:
        raise ValueError("row identity changed; reopen the model")
    if models[row_model]["identity"] == "entity" and not str(form.get("row_identity_reason") or "").strip():
        raise ValueError("explain why the entity model is appropriate for a constant table")
    expected = form.get("expected_table")
    if op == CREATE:
        if expected is not None:
            raise ValueError("create expects an absent symbol")
        proposed = {"value_type": "record_tuple", "row_model": row_model, "key": key, "value": rows}
        if total:
            proposed["total"] = True
        if old is not None and not _same(old, proposed):
            raise ValueError(f"{symbol} appeared or conflicts; create never overwrites")
        combined = rows
        noop = old is not None
    else:
        if (not isinstance(expected, dict) or set(expected) - {"value_type", "row_model", "key", "total", "value"}
                or expected.get("value_type") != "record_tuple"
                or expected.get("row_model") != row_model or expected.get("key") != key
                or expected.get("total", False) is not total
                or "total" in expected and expected["total"] is not True
                or old is None):
            raise ValueError("add_rows cannot change the model, key or coverage")
        existing = expected.get("value")
        validate_records(models, fields, key, existing, False)
        by_key = {tuple(r[k] for k in key): r for r in existing}
        combined = list(existing)
        for row in rows:
            identity = tuple(row[k] for k in key)
            if identity in by_key:
                if not _same(by_key[identity], row):
                    raise ValueError(f"conflicting existing key {identity!r}; no update is allowed")
            else:
                by_key[identity] = row
                combined.append(row)
        proposed = {**expected, "value": combined}
        validate_records(models, fields, key, combined, total)
        if not _same(old, expected) and not _same(old, proposed):
            raise ValueError("existing table changed; refresh the form")
        noop = _same(old, proposed)
    # Retrying the exact completed operation is harmless and writes nothing.
    if noop:
        return {"status": "no_op", "operation": op, "symbol": symbol,
                "return_to": _reopen(case, symbol)}, None
    forms.require_current(seen, current, "generate the template again")
    if ir["schema_version"] == 1 and form.get("allow_upgrade_v1") is not True:
        raise ValueError("creating a keyed table needs v2; explicitly allow_upgrade_v1 and review the diff")
    if op == ADD and ir["schema_version"] != 2:
        raise ValueError("add_rows requires a v2 provider")
    refs, basis = form.get("source_refs"), form.get("basis")
    if (not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r for r in refs)
            or len(set(refs)) != len(refs) or not isinstance(basis, str) or not basis.strip()):
        raise ValueError("provide exact source_refs and an author-approved basis for the rows")
    resolution = resolve_source_refs(case, doc, refs, form.get("source_attestations", {}))
    updated = copy.deepcopy(doc)
    declare_record_tuple(updated["backend_ir"], models, symbol, row_model, key, combined, total)
    existing_refs = updated.get("source_refs", [])
    rationale = updated.get("rationale", "")
    if not isinstance(existing_refs, list) or not isinstance(rationale, str):
        raise ValueError("invalid provider source_refs or rationale")
    updated["source_refs"] = list(dict.fromkeys([*existing_refs, *refs]))
    # Preserve accepted rationale; record a distinct basis once, not an
    # operation log. Historical paragraphs are not rewritten.
    paragraph = f"{symbol}: {basis.strip()}"
    if paragraph not in rationale.split("\n\n"):
        updated["rationale"] = (rationale + "\n\n" if rationale else "") + paragraph
    impact = _projection_impact(case, ir, updated["backend_ir"], symbol)
    originals = {provider: raw}
    root, patch, changed = prepare_patch(case, originals, {provider: updated})
    if set(changed) != {provider}:
        raise ValueError("expected a single provider-file patch")
    known = identity_findings(case)
    trial = identity_trial(case, changed)
    added = trial - known
    if added:
        raise ValueError("identity check would add findings: " + repr(sorted(added, key=str)))
    target_issues = [f for f in trial if f[1] == row_model]
    if target_issues:
        raise ValueError("row identity remains unresolved: " + repr(target_issues))
    # Reuse the existing import evidence; a full assembly/round impact check
    # belongs to the owning mechanism, not to this writer.
    from imports_workbench import service as imports
    supplier = ir["wiring"]["module"]
    declared = imports.load_table(case)
    readers = None if declared is None else sorted(m for m, edges in imports.derive(declared).items()
                                                   if symbol in edges.get(supplier, []))
    notes = [{"path": p.name, "line": n} for p in sorted(case.glob("80_notes*.md"))
             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
             if imports.named(symbol, line)]
    forms.require_current(current, _snapshot(case), "generate the template again")
    report = {"status": "blocked" if impact["status"] == "blocked" else "preview",
              "operation": op, "symbol": symbol,
              "working_copy": str(case), "revision": forms.revision(current),
              "source_refs": resolution, "basis": basis.strip(),
              "rows_before": 0 if old is None else len(old["value"]),
              "rows_after": len(combined), "row_order": "append_only" if op == ADD else "as_supplied",
              "projection_reconciliation": impact, "declared_importers": readers,
              "notes_mentions": notes, "question_round_impact": "not_judged",
              "full_import_validation": "not_judged",
              "identity_check": "no_new_findings", "patch": patch,
              "return_to": _reopen(case, symbol)}
    if report["status"] == "blocked":
        report["reason"] = "the proposed projection table has invalid structure or adds a missing codec reference"
        return report, None
    report["approval_digest"] = _digest({"report": report, "read_set": current, "form": form})
    return report, (root, patch, originals, changed, current)


def preview(case, form):
    return _plan(case, form)[0]


def apply(case, form, approval):
    report, plan = _plan(case, form)
    if report["status"] == "blocked":
        raise ValueError("preview is blocked by projection reconciliation; nothing written: "
                         + json.dumps(report["projection_reconciliation"], ensure_ascii=False))
    if plan is None:
        return report
    if not isinstance(approval, str) or approval != report["approval_digest"]:
        raise ValueError("explicit approval of this exact preview digest is required; nothing written")
    root, patch, originals, changed, current = plan
    forms.require_current(current, _snapshot(case.resolve()), "generate the template again")
    apply_patch(root, patch, originals, changed)
    return {**report, "status": "applied"}
