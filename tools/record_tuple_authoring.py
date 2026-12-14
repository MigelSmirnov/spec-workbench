"""Author-facing create/add_rows/add_column forms over the shared record_tuple service.

No finding dispatch, automatic semantic inference or permission policy.
create and add_rows write only the provider closure; add_column also adds the
field to the row model's closure, in the same patch, because a table's rows
must match its row model exactly. Apply requires an explicitly approved
preview digest.
"""
from __future__ import annotations

import copy
import hashlib
import json
import keyword
import re
from pathlib import Path

import authoring_form as forms
from identity_workbench.sources import load_state1
from record_tuple_workbench import (
    DATA_PROVIDER_CLOSURE, unique_object, read, check_key, validate_records,
    domain, declare_record_tuple, prepare_patch, apply_patch,
    identity_findings, identity_trial,
)

SCHEMA = "spec_workbench_record_tuple_form.v1"
CREATE = "record_tuple.create"
ADD = "record_tuple.add_rows"
ADD_COLUMN = "record_tuple.add_column"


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


def _row_model_uses(case, ir, models, row_model, symbol):
    """Every place besides this table that would see a new field of its row model."""
    uses = [f"table {name}" for name, constant in sorted(ir["constants"].items())
            if name != symbol and isinstance(constant, dict) and constant.get("row_model") == row_model]
    token = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(row_model) + r"(?![A-Za-z0-9_])")
    uses += [f"field type of model {name}" for name, model in sorted(models.items())
             if name != row_model and isinstance(model, dict)
             and token.search(json.dumps(model.get("fields") or {}))]
    contracts = case / "60_contracts.json"
    if contracts.is_file() and token.search(contracts.read_text(encoding="utf-8")):
        uses.append("60_contracts.json")
    record = load_state1(case)[0].get(row_model)
    if record is not None:
        uses.append(f"State 1 model record {record.location}")
    return uses


def _column_fields(case, ir, models, row_model, symbol, column, column_type, key, total):
    """The row model's fields with the new column last; refuse what this form cannot own."""
    fields = models[row_model]["fields"]
    if not isinstance(column, str) or not re.fullmatch(r"[a-z_][a-z0-9_]*", column) or keyword.iskeyword(column):
        raise ValueError("column must be a lower_snake field name")
    if not isinstance(column_type, str) or not column_type.strip():
        raise ValueError("column_type must name a supported field type")
    if column in fields:
        raise ValueError(f"{row_model} already has a field {column}")
    uses = _row_model_uses(case, ir, models, row_model, symbol)
    if uses:
        raise ValueError(f"{row_model} is not only the row model of {symbol}: {'; '.join(uses)}. "
                         "A new field would change those too; this form adds a column to a table whose "
                         "row model it alone uses")
    after = {**fields, column: column_type}
    # Same supported cell types as every record_tuple field (§6.10 v2).
    check_key(models, after, key, total)
    return after


def template(case: Path, operation, symbol, *, row_model=None, key=None, total=False,
             column=None, column_type=None):
    case = case.resolve()
    before = _snapshot(case)
    _, _, doc, ir, old, models, owners, row_model = _load(case, symbol, row_model)
    if operation == CREATE:
        if old is not None:
            raise ValueError(f"{symbol} already exists; open it or use add_rows")
        if row_model is None:
            raise ValueError("create needs a declared row model")
    elif operation in (ADD, ADD_COLUMN):
        if old is None or old.get("value_type") != "record_tuple" or "key" not in old:
            raise ValueError(f"{operation.split('.')[-1]} requires an existing keyed record_tuple")
        key, total = old["key"], old.get("total", False)
        if "total" in old and total is not True:
            raise ValueError("existing total must be absent or true")
    else:
        raise ValueError("unsupported operation")
    fields = models[row_model]["fields"]
    check_key(models, fields, key, total)
    column_form = {}
    if operation == ADD_COLUMN:
        if ir["schema_version"] != 2:
            raise ValueError("add_column requires a v2 provider")
        after = _column_fields(case, ir, models, row_model, symbol, column, column_type, key, total)
        # The existing rows in table order, without the new cell: a prefilled
        # null would pass silently for an optional type. The author adds it to every row.
        column_form = {"column": column, "column_type": column_type,
                       "column_domain": domain(models, column_type),
                       "fields_after": after,
                       "fill": f"add {column} to every row of rows; nothing else in a row may change",
                       "rows": copy.deepcopy(old["value"])}
    elif column is not None or column_type is not None:
        raise ValueError("column and column_type are for add_column only")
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
            "return_to": _reopen(case, symbol), **column_form}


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
    if op not in (CREATE, ADD, ADD_COLUMN):
        raise ValueError("only create, add_rows and add_column are supported")
    if not isinstance(row_model, str) or not row_model:
        raise ValueError("row_model is required")
    seen = form.get("read_set")
    if not isinstance(seen, dict) or form.get("revision") != forms.revision(seen):
        raise ValueError("form revision is invalid; generate a fresh template")
    current = _snapshot(case)
    provider, raw, doc, ir, old, models, owners, _ = _load(case, symbol, row_model)
    fields = models[row_model]["fields"]
    key, total, rows = form.get("key"), form.get("total"), form.get("rows")
    model_update = None
    if op == ADD_COLUMN:
        column, column_type = form.get("column"), form.get("column_type")
        if (isinstance(column, str) and column in fields and fields[column] == column_type
                and list(fields) == [*(form.get("fields") or {}), column] and old is not None
                and isinstance(rows, list) and _same(old["value"], rows)):
            # Retrying the exact completed operation is harmless and writes nothing.
            return {"status": "no_op", "operation": op, "symbol": symbol,
                    "return_to": _reopen(case, symbol)}, None
        if form.get("fields") != fields:
            raise ValueError(f"{row_model} changed since the template; generate it again")
        fields = _column_fields(case, ir, models, row_model, symbol, column, column_type, key, total)
        models = {**models, row_model: {**models[row_model], "fields": fields}}
        model_path = case / owners[row_model]
        model_raw = model_path.read_bytes()
        model_doc = json.loads(model_raw, object_pairs_hook=unique_object)
        model_doc["models"][row_model]["fields"] = fields
        model_update = (model_path, model_raw, model_doc)
    validate_records(models, fields, key, rows, total if op in (CREATE, ADD_COLUMN) else False)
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
    elif op == ADD_COLUMN:
        if not isinstance(expected, dict) or old is None or not _same(old, expected):
            raise ValueError("existing table changed; refresh the form")
        if old.get("total", False) is not total or old.get("key") != key:
            raise ValueError("add_column cannot change the key or coverage")
        existing = old["value"]
        if len(rows) != len(existing) or any(
                {name: cell for name, cell in row.items() if name != column} != before
                for row, before in zip(rows, existing)):
            raise ValueError(f"add_column keeps every existing row and its order; only {column} is filled in")
        combined = rows
        noop = False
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
    if op in (ADD, ADD_COLUMN) and ir["schema_version"] != 2:
        raise ValueError(f"{op.split('.')[-1]} requires a v2 provider")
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
    originals, docs = {provider: raw}, {provider: updated}
    if model_update is not None:
        model_path, model_raw, model_doc = model_update
        originals[model_path], docs[model_path] = model_raw, model_doc
    root, patch, changed = prepare_patch(case, originals, docs)
    if set(changed) != set(originals):
        raise ValueError("expected a patch of " + " and ".join(sorted(p.name for p in originals)))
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
    column_report = {}
    if op == ADD_COLUMN:
        # A reader gets the new field through the row model; whether a note
        # reads it is the author's next step, not this writer's.
        column_report = {"column": column, "column_type": column_type,
                         "row_model_file": owners[row_model],
                         "row_model_mentions": [
                             {"path": p.name, "line": n}
                             for p in sorted(case.glob("80_notes*.md"))
                             for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                             if imports.named(row_model, line)],
                         "follow_up": ["name the new column by its address in the note of each reader "
                                       "that must read it", "assemble, export, and run the question "
                                       "rounds authoring next names: the readers' prompts change"]}
    forms.require_current(current, _snapshot(case), "generate the template again")
    report = {"status": "blocked" if impact["status"] == "blocked" else "preview",
              "operation": op, "symbol": symbol,
              "working_copy": str(case), "revision": forms.revision(current),
              "source_refs": resolution, "basis": basis.strip(),
              "rows_before": 0 if old is None else len(old["value"]),
              "rows_after": len(combined),
              "row_order": {ADD: "append_only", ADD_COLUMN: "unchanged"}.get(op, "as_supplied"),
              "projection_reconciliation": impact, "declared_importers": readers,
              "notes_mentions": notes, "question_round_impact": "not_judged",
              "full_import_validation": "not_judged",
              "identity_check": "no_new_findings", "patch": patch,
              "return_to": _reopen(case, symbol), **column_report}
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
