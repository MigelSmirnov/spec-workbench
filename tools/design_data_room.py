#!/usr/bin/env python3
"""Data-room inspection, reconciliation and explicit author table forms.

No Factory execution or product-specific bindings. Canonical closures are
sources; the author-facing write commands require a reviewed preview.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import subprocess
from dataclasses import asdict
from pathlib import Path

import authoring_form
import design_index
import design_stage3
import design_stage5
from imports_workbench import service as imports
from model_surface_workbench.index import ModelIndex
from standard_backends import standard_backends

SCHEMA = "spec_workbench_data_room.v1"
PROVIDER = "data_provider"
PROJECTION = "field_projection"
# The IR versions each backend's emitter accepts (code-factory
# tools/generate_*_draft.py). Field projection v2 adds `choices`: the members
# a field read as an enumeration member may take, resolved at emission.
IR_VERSIONS = {PROVIDER: (1, 2), PROJECTION: (1, 2)}


class DataRoomError(ValueError):
    pass


def _object(value, where):
    if not isinstance(value, dict):
        raise DataRoomError(f"{where}: expected object")
    return value


def _text(value, where):
    if not isinstance(value, str) or not value:
        raise DataRoomError(f"{where}: expected nonempty string")
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise DataRoomError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _read(path):
    return _object(json.loads(path.read_text(encoding="utf-8"),
                              object_pairs_hook=_unique), path.name)


def _backend(project, kind):
    """Read an authored backend, distinguishing absent, incomplete and invalid."""
    entry = next(b for b in standard_backends() if b.id == kind)
    path = project / entry.closure_file
    if not path.is_file():
        return None, None, "absent"
    doc = _read(path)
    if doc.get("schema_version") != entry.closure_schema:
        raise DataRoomError(f"{path.name}: unsupported closure schema")
    if doc.get("status") != "closed":
        return doc, None, "not_closed"
    ir = _object(doc.get("backend_ir"), path.name + ".backend_ir")
    if ir.get("kind") != entry.rule_key:
        raise DataRoomError(f"{path.name}: unexpected backend kind")
    version = ir.get("schema_version")
    if type(version) is not int or version not in IR_VERSIONS.get(kind, (1,)):
        raise DataRoomError(f"{path.name}: unsupported backend IR version")
    if kind == PROJECTION and ir.get("backend") != {"emitter": "python_field_projection_v1"}:
        raise DataRoomError(f"{path.name}: unsupported field projection emitter")
    return doc, ir, "closed"


def _constants(ir):
    return _object(ir.get("constants"), "data_provider.constants")


def _table(constants, symbol):
    table = _object(constants.get(symbol), f"constant {symbol}")
    if table.get("value_type") != "record_tuple":
        raise DataRoomError(f"{symbol}: expected record_tuple")
    rows = table.get("value")
    if not isinstance(rows, list) or not all(isinstance(x, dict) for x in rows):
        raise DataRoomError(f"{symbol}: malformed record_tuple rows")
    # §6.10: key is optional (v1 tables have no key). A declared but
    # malformed key is different from an absent key.
    if "key" in table:
        key = table["key"]
        if (not isinstance(key, list) or not key
                or not all(isinstance(x, str) and x for x in key)
                or len(set(key)) != len(key)):
            raise DataRoomError(f"{symbol}: malformed record_tuple key")
    _text(table.get("row_model"), symbol + ".row_model")
    return table


def _base(project):
    return {"schema_version": SCHEMA, "working_copy": str(project.resolve()),
            "mode": "read_only"}


def list_tables(project: Path):
    doc, ir, status = _backend(project, PROVIDER)
    result = {**_base(project), "status": status, "tables": [], "constants": []}
    if ir is not None:
        constants = _constants(ir)
        for symbol, value in sorted(constants.items()):
            if isinstance(value, dict) and value.get("value_type") != "record_tuple":
                result.setdefault("constants", []).append(
                    {"symbol": symbol, "value_type": value.get("value_type"), "value": value.get("value")})
                continue
            if not isinstance(value, dict):
                continue
            try:
                table = _table(constants, symbol)
            except DataRoomError as exc:
                result["tables"].append({"symbol": symbol, "status": "invalid",
                                         "error": str(exc)})
                continue
            result["tables"].append({
                "symbol": symbol, "status": "listed", "row_model": table["row_model"],
                "key": table.get("key"),
                "key_status": "declared" if "key" in table else "absent",
                "row_count": len(table["value"]), "total": table.get("total")})
        if any(t["status"] == "invalid" for t in result["tables"]):
            result["status"] = "partial"
    return result


def _source_catalog(project):
    """Reuse the owning stage parsers; preserve multiple matches as ambiguity."""
    result = []
    for item in design_index.build_index(project)["items"]:
        result.append((item["key"], item["source"]))
    for item in design_stage3.parse_modules(project):
        result.append((item.key, asdict(item.source)))
    for item in design_stage5.parse_operations(project):
        result.append((item.key, asdict(item.source)))
    return result


def _resolve_ref(ref, catalog):
    """Resolve only exact supported structural addresses, never prose similarity."""
    if not isinstance(ref, str):
        return {"reference": ref, "status": "unsupported", "matches": []}
    path = None
    key = None
    if re.fullmatch(r"(?:decision:)?A\d+|(?:model:)?M\d+", ref):
        key = ref.split(":")[-1]
    elif re.fullmatch(r"(?:module|public_op):[a-z_][a-z0-9_.]*", ref):
        key = ref
    else:
        match = re.fullmatch(r"([^\s]+\.md)\s+(M\d+|A\d+|public_op:[a-z_][a-z0-9_.]*|[a-z_][a-z0-9_]*)", ref)
        if match:
            path, key = match.groups()
            if re.fullmatch(r"[a-z_][a-z0-9_]*", key):
                key = "module:" + key
    if key is None:
        return {"reference": ref, "status": "unsupported", "matches": []}
    matches = [source for address, source in catalog
               if address == key and (path is None or source["path"] == path)]
    return {"reference": ref, "status": "resolved" if len(matches) == 1 else
            "ambiguous" if matches else "dangling", "matches": matches}


def _source_refs(doc, catalog, artifact):
    refs = doc.get("source_refs")
    if not isinstance(refs, list):
        return {"artifact": artifact, "status": "not_judged", "scope": "closure", "references": []}
    return {"artifact": artifact, "status": "listed", "scope": "closure",
            "references": [_resolve_ref(ref, catalog) for ref in refs]}


def _projection_references(ir, symbol, supplier):
    if ir is None:
        return []
    wiring = _object(ir.get("wiring"), "field_projection.wiring")
    # A symbol is qualified by its provider; equal names alone are not edges.
    if _text(wiring.get("data_provider_module"), "field_projection.data_provider_module").rsplit(".", 1)[-1] != supplier:
        return []
    consumer = _text(wiring.get("module"), "field_projection.wiring.module")
    result = []
    for role in ("codecs", "action_fields"):
        if _object(ir.get(role), "field_projection." + role).get("constant") == symbol:
            result.append({"kind": "backend_ir", "consumer": consumer,
                           "address": "rules.field_projection_backend." + role + ".constant"})
    return result


def open_table(project: Path, symbol: str):
    project = project.resolve()
    doc, provider, status = _backend(project, PROVIDER)
    if provider is None:
        raise DataRoomError(f"data provider is {status}")
    found = _constants(provider).get(symbol)
    if isinstance(found, dict) and found.get("value_type") != "record_tuple":
        return _open_constant(project, doc, symbol, found)
    table = _table(_constants(provider), symbol)
    index = ModelIndex.load(project)
    model = index.classes.get(table["row_model"])
    model_data = None
    if model is not None and model.source in index.closure_files:
        declared = _read(project / model.source)["models"][model.name]
        model_data = {"name": model.name, "source": model.source,
                      "fields": model.fields, "identity": declared.get("identity"),
                      "kind": declared.get("kind"), "status": "resolved"}
    if model_data is None:
        model_data = {"name": table["row_model"], "status": "unresolved"}
    supplier = _text(_object(provider.get("wiring"), "data_provider.wiring").get("module"),
                     "data_provider.wiring.module")
    catalog = _source_catalog(project)
    refs = [_source_refs(doc, catalog, "70_data_provider_closure.json")]
    consumers = []
    import_status = "not_judged"
    try:
        imported = imports.load_table(project)
        if isinstance(imported, dict) and isinstance(imported.get("scopes"), dict):
            import_status = "declared"
            for module, edges in imports.derive(imported).items():
                if symbol in edges.get(supplier, []):
                    consumers.append({"kind": "declared_import", "consumer": module,
                                      "address": "65_imports.json"})
    except imports.ImportsError:
        import_status = "unreadable"
    fp_doc, fp, fp_status = _backend(project, PROJECTION)
    edges = _projection_references(fp, symbol, supplier)
    consumers.extend(edges)
    if edges:
        refs.append(_source_refs(fp_doc, catalog, "70_field_projection_closure.json"))
    mentions = [{"kind": "text_mention", "path": path.name, "line": n, "text": line.strip()}
                for path in sorted(project.glob("80_notes*.md"))
                for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
                if imports.named(symbol, line)]
    address = "rules.data_provider_backend.constants." + symbol
    return {**_base(project), "status": "listed", "symbol": symbol,
            "address": address, "provider": supplier, "table": table,
            "key_status": "declared" if "key" in table else "absent",
            "row_model": model_data, "source_refs": refs,
            "consumers": consumers, "notes_mentions": mentions,
            "coverage": {"imports": import_status, "field_projection": fp_status,
                         "other_backend_roles": "not_judged",
                         "consumer_completeness": "not_judged",
                         "question_round_impact": "not_judged"},
            "return_to": authoring_form.return_address(project, address,
                authoring_form.command("design_data_room.py", project, "open", symbol))}


def _open_constant(project, doc, symbol, constant):
    """A scalar constant's card: value, the places that name it, and its forms."""
    import constant_authoring
    address = "rules.data_provider_backend.constants." + symbol
    forms_ = {op: authoring_form.command("design_data_room.py", project, f"{op}_constant", symbol)
              for op in ("set", "rename", "remove")}
    return {**_base(project), "status": "listed", "symbol": symbol, "address": address,
            "constant": constant, "mentions": constant_authoring._mentions(project, doc, symbol),
            "forms": forms_,
            "return_to": authoring_form.return_address(project, address,
                authoring_form.command("design_data_room.py", project, "open", symbol))}


def reconcile_tables(project: Path):
    """Join two declared tables by IR roles; report facts, not semantic repairs."""
    _, ir, status = _backend(project, PROJECTION)
    if ir is None:
        return reconcile_ir(project, None, None, projection_status=status)
    _, provider, provider_status = _backend(project, PROVIDER)
    return reconcile_ir(project, provider, ir, provider_status=provider_status)


def reconcile_ir(project: Path, provider, ir, *, projection_status="closed", provider_status="closed"):
    """The same read-only join over current or proposed in-memory declarations."""
    status = projection_status
    result = {**_base(project), "lens": "field_projection_table_reconciliation",
              "status": "not_applicable" if status == "absent" else "not_judged",
              "reason": "field_projection closure " + status, "findings": [],
              "consumer_coverage": "not_judged", "composition_coverage": "not_judged",
              "enum_membership": "not_judged",
              "enum_membership_owner": "State 6 data check"}
    if ir is None:
        return result
    if provider is None:
        result.update(status="not_judged", reason="data provider " + provider_status)
        return result
    constants = _constants(provider)
    wiring = _object(ir.get("wiring"), "field_projection.wiring")
    supplier = _text(_object(provider.get("wiring"), "data_provider.wiring").get("module"),
                     "data_provider.wiring.module")
    if _text(wiring.get("data_provider_module"), "field_projection.data_provider_module").rsplit(".", 1)[-1] != supplier:
        raise DataRoomError("field projection refers to a different provider")
    codec = _object(ir.get("codecs"), "field_projection.codecs")
    action = _object(ir.get("action_fields"), "field_projection.action_fields")
    c_symbol, a_symbol = (_text(role.get("constant"), "table symbol") for role in (codec, action))
    c_pattern, carrier, reads_as = (_text(codec.get(role), "codecs." + role)
                                    for role in ("pattern", "carrier", "reads_as"))
    a_pattern, a_action, source = (_text(action.get(role), "action_fields." + role)
                                   for role in ("pattern", "action", "source"))
    if len({c_pattern, carrier, reads_as}) != 3 or len({a_pattern, a_action, source}) != 3:
        raise DataRoomError("projection roles must refer to distinct columns")
    ct, at = _table(constants, c_symbol), _table(constants, a_symbol)
    if ct.get("key") != [c_pattern] or set(at.get("key", [])) != {a_action, a_pattern}:
        raise DataRoomError("unsupported field projection table keys")
    roots = _object(ir.get("roots"), "field_projection.roots")
    if not roots:
        raise DataRoomError("field projection roots are empty")
    if not all(isinstance(v, str) and v for v in roots.values()):
        raise DataRoomError("invalid field projection root parameter")
    by_pattern = {}
    for row in ct["value"]:
        pattern = _text(row.get(c_pattern), c_symbol + "." + c_pattern)
        root = _text(row.get(carrier), c_symbol + "." + carrier)
        _text(row.get(reads_as), c_symbol + "." + reads_as)
        if root not in roots:
            raise DataRoomError(f"{c_symbol}: undeclared carrier {root}")
        if pattern in by_pattern:
            raise DataRoomError(f"{c_symbol}: duplicate pattern {pattern}")
        by_pattern[pattern] = row
    used, pairs = set(), set()
    findings = []
    matched = 0
    def address(symbol):
        return "rules.data_provider_backend.constants." + symbol
    for row in at["value"]:
        pattern = _text(row.get(a_pattern), a_symbol + "." + a_pattern)
        member = _text(row.get(a_action), a_symbol + "." + a_action)
        _text(row.get(source), a_symbol + "." + source)
        if (member, pattern) in pairs:
            raise DataRoomError(f"{a_symbol}: duplicate action/field key")
        pairs.add((member, pattern))
        used.add(pattern)
        if pattern not in by_pattern:
            findings.append({"code": "action_field_without_codec", "pattern": pattern,
                "action": member, "table": a_symbol, "address": address(a_symbol),
                "row_key": {a_action: member, a_pattern: pattern},
                "disposition": "unresolved"})
        else:
            matched += 1
    for pattern, row in by_pattern.items():
        if pattern not in used:
            findings.append({"code": "codec_without_action_reference",
                "pattern": pattern, "carrier": row[carrier], "table": c_symbol,
                "address": address(c_symbol), "row_key": {c_pattern: pattern},
                "disposition": "unresolved"})
    result.update(status="findings" if findings else "no_structural_findings",
                  reason="table membership only; enum membership belongs to State 6 data check; not a proof of input coverage",
                  tables={"codecs": c_symbol, "action_fields": a_symbol},
                  counts={"codec_rows": len(by_pattern), "action_rows": len(pairs),
                          "resolved_action_references": matched,
                          "unreferenced_codecs": sum(p not in used for p in by_pattern)},
                  choices=_choices(ir, by_pattern, reads_as, roots),
                  findings=findings)
    return result


def _choices(ir, by_pattern, reads_as, roots):
    """v2's `choices` as declared: which codecs hold them. Their members are the emitter's to resolve."""
    if ir.get("schema_version") != 2:
        return {"status": "not_applicable", "reason": "field projection v1 declares no choices"}
    section = _object(ir.get("choices"), "field_projection.choices")
    if set(section) != {"field", "member", "types"}:
        raise DataRoomError("field_projection.choices must hold exactly field, member and types")
    field = _text(section["field"], "field_projection.choices.field")
    member = _text(section["member"], "field_projection.choices.member")
    types = _object(section["types"], "field_projection.choices.types")
    if set(types) != set(roots) or not all(isinstance(v, str) and v for v in types.values()):
        raise DataRoomError("field_projection.choices.types must name one root model for each carrier")
    return {"status": "declared", "field": field, "member": member, "types": types,
            "member_codecs": sorted(p for p, row in by_pattern.items() if row[reads_as] == member),
            "members": "not_judged", "members_owner": "the field_projection emitter, at emission"}


def main(argv=None):
    import constant_authoring as constants
    import record_tuple_authoring as author
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("operation", choices=("list", "open", "reconcile",
                                               "create", "add_rows", "add_column", "set_constant", "rename_constant",
                                               "remove_constant", "preview", "apply"))
    parser.add_argument("symbol", nargs="?", help="table symbol, or form path for preview/apply")
    parser.add_argument("--json", action="store_true", help="JSON report (default)")
    parser.add_argument("--row-model")
    parser.add_argument("--key", nargs="+")
    parser.add_argument("--total", action="store_true")
    parser.add_argument("--column", help="add_column: the new row field")
    parser.add_argument("--type", dest="column_type", help="add_column: its field type")
    parser.add_argument("--approve", "--preview-digest", dest="approve",
                        help="exact preview digest (integrity only, not independent authorization)")
    args = parser.parse_args(argv)
    if not args.project.is_dir():
        parser.error("project directory does not exist")
    if (args.operation not in ("list", "reconcile")) != (args.symbol is not None):
        parser.error("this operation requires exactly one symbol or form path")
    if args.operation == "create":
        if not args.row_model or not args.key:
            parser.error("create requires --row-model and --key")
    elif args.row_model or args.key or args.total:
        parser.error("row-model, key and total are specified only for create")
    if args.operation == "add_column":
        if not args.column or not args.column_type:
            parser.error("add_column requires --column and --type")
    elif args.column or args.column_type:
        parser.error("column and type are specified only for add_column")
    if args.operation == "apply":
        if not args.approve:
            parser.error("apply requires --preview-digest (or --approve) with the preview digest")
    elif args.approve:
        parser.error("--preview-digest (or --approve) is for apply only")
    try:
        if args.operation == "list":
            report = list_tables(args.project)
        elif args.operation == "open":
            report = open_table(args.project, args.symbol)
        elif args.operation == "reconcile":
            report = reconcile_tables(args.project)
        elif args.operation == "create":
            report = author.template(args.project, author.CREATE, args.symbol,
                                     row_model=args.row_model, key=args.key, total=args.total)
        elif args.operation == "add_rows":
            report = author.template(args.project, author.ADD, args.symbol)
        elif args.operation == "add_column":
            report = author.template(args.project, author.ADD_COLUMN, args.symbol,
                                     column=args.column, column_type=args.column_type)
        elif args.operation.endswith("_constant"):
            report = constants.template(args.project, "constant." + args.operation[:-len("_constant")],
                                        args.symbol)
        else:
            form = author.read(Path(args.symbol))
            # a scalar constant's form and a table's form share preview and apply
            writer = constants if form.get("schema_version") == constants.SCHEMA else author
            report = (writer.preview(args.project, form) if args.operation == "preview"
                      else writer.apply(args.project, form, args.approve))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
        print(json.dumps({**_base(args.project), "status": "invalid", "error": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    # Findings are diagnostic, not a gate.
    return 0


if __name__ == "__main__":
    sys.exit(main())
