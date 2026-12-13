from __future__ import annotations

import json
from pathlib import Path

from persistence_workbench import coverage, validate


def _backend() -> dict:
    return {
        "kind": "persistence_backend",
        "schema_version": 2,
        "backend": {"engine": "sqlite", "emitter": "sqlite_sync_v2"},
        "conventions": {
            "assert_open": "inside_try",
            "guard_reraise": "unchanged",
            "codec_naming": "row_to_snake_model",
            "primary_key_not_null": "always",
        },
        "tables": [],
        "aggregates": [],
        "repositories": [],
    }


def _table_backend() -> dict:
    payload = _backend()
    payload["tables"] = [{
        "table": "invoices",
        "table_name_ref": "config.storage.invoice_table",
        "model": "Invoice",
        "read_by": "invoice_repository",
        "columns": [{
            "column": "invoice_id",
            "field": "invoice_id",
            "storage": "text",
            "nullable": False,
            "check": None,
            "element_model": None,
        }],
        "primary_key": ["invoice_id"],
        "unique": [],
    }]
    payload["repositories"] = [{
        "repository": "InvoiceRepository",
        "module": "invoice_repository",
        "schema_function": "create_invoice_schema",
        "emission": "table",
        "methods": [{
            "method": "get_invoice",
            "query": "get_by_key",
            "table": "invoices",
            "filter": {"invoice_id": "opaque-until-closed-registry-is-specified"},
            "select": ["invoice_id"],
        }],
    }]
    return payload


def _write_project(
    tmp_path: Path,
    *,
    persistence_backend: dict | None,
    rules: object | None = None,
    contracts: dict | None = None,
    module_functions: dict | None = None,
    config: dict | None = None,
    models: dict | None = None,
    write_closure: bool = True,
) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    if rules is None:
        rules_payload: object = {}
        if persistence_backend is not None:
            rules_payload = {"persistence_backend": persistence_backend}
    else:
        rules_payload = rules
    payload = {
        "standard_version": 2,
        "rules": rules_payload,
        "config": config or {"role": "data", "schema_version": 1},
        "models": models or {"role": "data", "schema_version": 1},
        "contracts": contracts or {},
        "module_functions": module_functions or {},
    }
    (project / "global_spec.json").write_text(json.dumps(payload), encoding="utf-8")
    if persistence_backend is not None and write_closure:
        (project / "70_persistence_closure.json").write_text(
            json.dumps({
                "schema_version": "spec_workbench_persistence_closure.v1",
                "status": "closed",
                "backend_ir": persistence_backend,
            }),
            encoding="utf-8",
        )
    return project


def _invoice_projection() -> dict:
    return {
        "config": {
            "role": "data",
            "schema_version": 1,
            "storage": {"invoice_table": "invoices"},
        },
        "models": {
            "role": "data",
            "schema_version": 1,
            "Invoice": {
                "identity": "entity",
                "fields": {"invoice_id": "str"},
            },
        },
    }


def test_absent_backend_keeps_llm_path_ready(tmp_path: Path) -> None:
    report = coverage(_write_project(tmp_path, persistence_backend=None))
    assert report["enabled"] is False
    assert report["ready"] is True
    assert report["summary"]["handoff_ready"] is True
    assert report["findings"] == []


def test_empty_v2_backend_is_structurally_valid(tmp_path: Path) -> None:
    report = coverage(_write_project(tmp_path, persistence_backend=_backend()))
    assert report["enabled"] is True
    assert report["ready"] is True
    assert report["summary"] == {
        "tables": 0,
        "aggregates": 0,
        "repositories": 0,
        "deterministic_repositories": 0,
        "irregular_repositories": 0,
        "errors": 0,
        "handoff_ready": True,
    }


def test_assembled_backend_without_authoring_closure_is_blocked(tmp_path: Path) -> None:
    report = coverage(_write_project(
        tmp_path,
        persistence_backend=_backend(),
        write_closure=False,
    ))
    assert report["ready"] is False
    assert any(
        item["code"] == "untracked_assembled_persistence_backend"
        for item in report["findings"]
    )


def test_closed_closure_must_match_assembled_backend_exactly(tmp_path: Path) -> None:
    project = _write_project(tmp_path, persistence_backend=_backend())
    closure = json.loads((project / "70_persistence_closure.json").read_text(encoding="utf-8"))
    closure["backend_ir"]["conventions"]["guard_reraise"] = "changed"
    (project / "70_persistence_closure.json").write_text(json.dumps(closure), encoding="utf-8")
    report = coverage(project)
    assert report["ready"] is False
    assert any(
        item["code"] == "persistence_backend_handoff_mismatch"
        for item in report["findings"]
    )


def test_closed_closure_without_assembled_backend_is_blocked(tmp_path: Path) -> None:
    project = _write_project(tmp_path, persistence_backend=None)
    (project / "70_persistence_closure.json").write_text(
        json.dumps({
            "schema_version": "spec_workbench_persistence_closure.v1",
            "status": "closed",
            "backend_ir": _backend(),
        }),
        encoding="utf-8",
    )
    report = coverage(project)
    assert report["ready"] is False
    assert any(
        item["code"] == "missing_assembled_persistence_backend"
        for item in report["findings"]
    )


def test_backend_root_is_closed() -> None:
    payload = _backend()
    payload["steps"] = []
    findings = validate(payload)
    assert any(item.code == "unknown_persistence_backend_field" for item in findings)


def test_table_identity_and_columns_are_resolved() -> None:
    payload = _backend()
    payload["tables"] = [{
        "table": "invoices",
        "table_name_ref": "config.storage.invoice_table",
        "model": "Invoice",
        "read_by": "invoice_repository",
        "columns": [{
            "column": "invoice_id",
            "field": "invoice_id",
            "storage": "text",
            "nullable": False,
            "check": None,
            "element_model": None,
        }],
        "primary_key": ["missing_column"],
        "unique": [["invoice_id"]],
    }]
    findings = validate(payload)
    assert any(item.code == "unknown_primary_key_column" for item in findings)
    assert not any(item.code == "unknown_unique_column" for item in findings)


def test_valid_table_repository_and_method() -> None:
    findings = validate(_table_backend())
    assert findings == []


def test_repository_module_cannot_be_split() -> None:
    payload = _backend()
    payload["repositories"] = [
        {
            "repository": "FirstRepository",
            "module": "storage",
            "schema_function": "create_first_schema",
            "emission": "irregular",
            "irregular_reason": "requires unsupported guarded mutation",
        },
        {
            "repository": "SecondRepository",
            "module": "storage",
            "schema_function": "create_second_schema",
            "emission": "irregular",
            "irregular_reason": "requires unsupported guarded mutation",
        },
    ]
    findings = validate(payload)
    assert any(item.code == "duplicate_repository_module" for item in findings)


def test_method_query_registry_is_closed() -> None:
    payload = _backend()
    payload["repositories"] = [{
        "repository": "InvoiceRepository",
        "module": "invoice_repository",
        "schema_function": "create_invoice_schema",
        "emission": "table",
        "methods": [{"method": "run_sql", "query": "sql", "sql": "DELETE FROM invoices"}],
    }]
    findings = validate(payload)
    assert any(item.code == "unsupported_query" for item in findings)


def test_aggregate_relation_shape_is_closed() -> None:
    payload = _backend()
    payload["tables"] = [
        {
            "table": "parents",
            "table_name_ref": "config.storage.parents_table",
            "model": "Parent",
            "read_by": "aggregate_repository",
            "columns": [{
                "column": "parent_id", "field": "parent_id", "storage": "text",
                "nullable": False, "check": None, "element_model": None,
            }],
            "primary_key": ["parent_id"],
            "unique": [],
        },
        {
            "table": "children",
            "table_name_ref": "config.storage.children_table",
            "model": "Child",
            "read_by": "aggregate_repository",
            "columns": [{
                "column": "parent_id", "field": "parent_id", "storage": "text",
                "nullable": False, "check": None, "element_model": None,
            }],
            "primary_key": ["parent_id"],
            "unique": [],
        },
    ]
    payload["aggregates"] = [{
        "aggregate": "ParentAggregate",
        "root": {"field": "parent", "model": "Parent", "table": "parents", "key": "parent_id"},
        "relations": [{
            "field": "children",
            "model": "Child",
            "table": "children",
            "cardinality": "many",
            "root_columns": ["parent_id"],
            "related_columns": ["parent_id", "extra"],
            "order_by": [],
        }],
    }]
    findings = validate(payload)
    assert any(item.code == "relation_column_arity_mismatch" for item in findings)


def test_coverage_binds_table_repository_to_canonical_contracts(tmp_path: Path) -> None:
    projection = _invoice_projection()
    project = _write_project(
        tmp_path,
        persistence_backend=_table_backend(),
        contracts={
            "create_invoice_schema": "() -> None",
            "InvoiceRepository.get_invoice": "(self, invoice_id: str) -> Invoice | None",
        },
        module_functions={
            "invoice_repository": ["InvoiceRepository", "create_invoice_schema"],
        },
        **projection,
    )
    report = coverage(project)
    assert report["ready"] is True
    assert report["deterministic_modules"] == ["invoice_repository"]
    assert report["summary"]["errors"] == 0


def test_unresolved_table_projection_blocks_coverage(tmp_path: Path) -> None:
    projection = _invoice_projection()
    projection["models"]["Invoice"]["fields"] = {"other_id": "str"}
    project = _write_project(
        tmp_path,
        persistence_backend=_table_backend(),
        contracts={
            "create_invoice_schema": "() -> None",
            "InvoiceRepository.get_invoice": "(self, invoice_id: str) -> Invoice | None",
        },
        module_functions={
            "invoice_repository": ["InvoiceRepository", "create_invoice_schema"],
        },
        **projection,
    )
    report = coverage(project)
    assert report["ready"] is False
    assert any(item["code"] == "unknown_model_field" for item in report["findings"])


def test_missing_repository_method_contract_blocks_coverage(tmp_path: Path) -> None:
    projection = _invoice_projection()
    project = _write_project(
        tmp_path,
        persistence_backend=_table_backend(),
        contracts={"create_invoice_schema": "() -> None"},
        module_functions={
            "invoice_repository": ["InvoiceRepository", "create_invoice_schema"],
        },
        **projection,
    )
    report = coverage(project)
    assert report["ready"] is False
    assert any(item["code"] == "missing_repository_method_contract" for item in report["findings"])


def test_transaction_methods_are_not_deterministic_backend_owned(tmp_path: Path) -> None:
    payload = _table_backend()
    payload["repositories"][0]["methods"][0]["method"] = "commit"
    projection = _invoice_projection()
    project = _write_project(
        tmp_path,
        persistence_backend=payload,
        contracts={
            "create_invoice_schema": "() -> None",
            "InvoiceRepository.commit": "(self) -> None",
        },
        module_functions={
            "invoice_repository": ["InvoiceRepository", "create_invoice_schema"],
        },
        **projection,
    )
    report = coverage(project)
    assert report["ready"] is False
    assert any(item["code"] == "backend_owns_transaction_method" for item in report["findings"])


# --- persistence_backend/v3 (SPEC_STANDARD §6.3) ---------------------------


def _v3_backend() -> dict:
    payload = _table_backend()
    payload["schema_version"] = 3
    payload["backend"] = {"engine": "postgres", "emitter": "postgres_sync_v1"}
    payload["repositories"][0]["transaction"] = "owned"
    payload["repositories"][0]["methods"].append(
        {"method": "lock_invoice", "query": "lock", "scope": "invoice", "keys": ["invoice_id"]},
    )
    return payload


def test_v3_postgres_owned_transaction_with_lock_is_valid() -> None:
    assert validate(_v3_backend()) == []


def test_v3_keeps_sqlite_pair() -> None:
    payload = _v3_backend()
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    assert validate(payload) == []


def test_v2_rejects_postgres_pair_transaction_cell_and_lock() -> None:
    payload = _v3_backend()
    payload["schema_version"] = 2
    codes = {item.code for item in validate(payload)}
    assert "unsupported_persistence_engine" in codes
    assert "unsupported_query" in codes
    assert "unknown_repository_field" in codes


def test_v3_requires_transaction_cell() -> None:
    payload = _v3_backend()
    del payload["repositories"][0]["transaction"]
    assert any(item.code == "invalid_repository_transaction" for item in validate(payload))


def test_v3_lock_has_no_table_and_needs_scope_and_keys() -> None:
    payload = _v3_backend()
    lock = payload["repositories"][0]["methods"][1]
    lock["table"] = "invoices"
    lock["keys"] = [""]
    codes = {item.code for item in validate(payload)}
    assert "invalid_lock_keys" in codes
    assert any("method" in code for code in codes - {"invalid_lock_keys"})


def test_v3_nested_storage_forms_are_version_keyed() -> None:
    payload = _v3_backend()
    payload["tables"][0]["columns"].append({
        "column": "actor", "field": "actor", "storage": "json_model",
        "nullable": False, "check": None, "element_model": "ActorReference",
    })
    assert validate(payload) == []
    payload["schema_version"] = 2
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    del payload["repositories"][0]["transaction"]
    payload["repositories"][0]["methods"].pop()
    assert any(item.code == "invalid_column_storage" or "storage" in item.message for item in validate(payload))


def test_v3_unique_paths_and_extra_kinds_are_version_keyed() -> None:
    payload = _v3_backend()
    payload["tables"][0]["columns"].append({
        "column": "card_revision", "field": "card_revision", "storage": "json_model",
        "nullable": False, "check": None, "element_model": "InvoiceCardRevisionReference",
    })
    payload["tables"][0]["unique"] = [[{"column": "card_revision", "path": ["invoice_id"]}, "invoice_id"]]
    payload["repositories"][0]["methods"] += [
        {"method": "all_invoices", "query": "list_all", "table": "invoices", "select": ["invoice_id"],
         "order_by": [{"column": "invoice_id", "direction": "asc"}]},
        {"method": "upsert_invoices", "query": "upsert_many", "table": "invoices",
         "columns": ["invoice_id", "card_revision"], "conflict": ["invoice_id"], "updates": ["card_revision"]},
    ]
    assert validate(payload) == []
    payload["schema_version"] = 2
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    codes = {item.code for item in validate(payload)}
    assert "unsupported_query" in codes


def _selected_backend() -> dict:
    payload = _v3_backend()
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    payload["tables"][0]["columns"].append({
        "column": "status", "field": "status", "storage": "enum",
        "nullable": False, "check": None, "element_model": None,
    })
    payload["repositories"][0]["methods"].append({
        "method": "page_invoice_rows", "query": "list_selected", "table": "invoices",
        "selector": {
            "enum": "InvoiceFilterField", "field_argument": "field", "value_argument": "value",
            "cases": [{"member": "invoice_id", "column": "invoice_id"}, {"member": "status", "column": "status"}],
        },
        "select": ["invoice_id", "status"],
        "order_by": [{"column": "invoice_id", "direction": "asc"}],
    })
    return payload


def _selector(payload: dict) -> dict:
    return payload["repositories"][0]["methods"][-1]["selector"]


def test_v3_list_selected_is_valid_and_version_keyed() -> None:
    payload = _selected_backend()
    assert validate(payload) == []
    _selector(payload)["cases"] = []
    assert validate(payload) == []
    payload["schema_version"] = 2
    assert "unsupported_query" in {item.code for item in validate(payload)}


def test_v3_list_selected_refuses_a_missing_selector_and_a_filter() -> None:
    payload = _selected_backend()
    method = payload["repositories"][0]["methods"][-1]
    del method["selector"]
    method["filter"] = {"invoice_id": "invoice_id"}
    codes = {item.code for item in validate(payload)}
    assert {"missing_method_field", "unknown_method_field"} <= codes


def test_v3_list_selected_refuses_malformed_cases() -> None:
    payload = _selected_backend()
    _selector(payload)["cases"] = {"member": "status"}
    assert "invalid_selector_cases" in {item.code for item in validate(payload)}

    payload = _selected_backend()
    _selector(payload)["cases"].append({"member": "status", "column": "status"})
    codes = {item.code for item in validate(payload)}
    assert {"invalid_selector_member", "invalid_selector_column"} <= codes

    payload = _selected_backend()
    _selector(payload)["cases"].append({"member": "total", "column": "total"})
    assert "unknown_method_column" in {item.code for item in validate(payload)}

    payload = _selected_backend()
    _selector(payload)["value_argument"] = "field"
    assert "invalid_selector_field" in {item.code for item in validate(payload)}


def _delete_backend() -> dict:
    payload = _v3_backend()
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    payload["repositories"][0]["transaction"] = "external"
    payload["repositories"][0]["methods"] = [
        method for method in payload["repositories"][0]["methods"] if method["query"] != "lock"
    ]
    payload["repositories"][0]["methods"].append({
        "method": "delete_invoice", "query": "delete_by", "table": "invoices",
        "filter": [{"column": "invoice_id", "bind": "argument", "argument": "invoice_id"}],
    })
    return payload


def _delete(payload: dict) -> dict:
    return payload["repositories"][0]["methods"][-1]


def test_v3_delete_by_is_valid_on_both_engines_and_version_keyed() -> None:
    payload = _delete_backend()
    assert validate(payload) == []
    owned = _v3_backend()
    owned["repositories"][0]["methods"].append(_delete(_delete_backend()))
    assert validate(owned) == []
    payload["schema_version"] = 2
    del payload["repositories"][0]["transaction"]
    assert "unsupported_query" in {item.code for item in validate(payload)}


def test_v3_delete_by_takes_exactly_table_and_filter() -> None:
    payload = _delete_backend()
    _delete(payload)["select"] = ["invoice_id"]
    _delete(payload)["require_existing"] = True
    assert "unknown_method_field" in {item.code for item in validate(payload)}

    payload = _delete_backend()
    _delete(payload)["table"] = "receipts"
    assert "unknown_method_table" in {item.code for item in validate(payload)}


def test_v3_delete_by_refuses_a_whole_table_delete() -> None:
    payload = _delete_backend()
    _delete(payload)["filter"] = []
    assert "invalid_delete_filter" in {item.code for item in validate(payload)}

    payload = _delete_backend()
    del _delete(payload)["filter"]
    codes = {item.code for item in validate(payload)}
    assert "missing_method_field" in codes and "invalid_delete_filter" not in codes


def _partial_unique_backend() -> dict:
    payload = _v3_backend()
    payload["tables"][0]["columns"] += [
        {"column": "owner_id", "field": "owner_id", "storage": "uuid",
         "nullable": False, "check": None, "element_model": None},
        {"column": "status", "field": "status", "storage": "enum",
         "nullable": False, "check": None, "element_model": "InvoiceStatus"},
    ]
    payload["tables"][0]["unique"] = [{
        "columns": ["owner_id"],
        "where": [{"column": "status", "bind": "constant", "enum": "InvoiceStatus", "member": "ACTIVE"}],
    }]
    return payload


def test_v3_partial_unique_group_is_valid() -> None:
    assert validate(_partial_unique_backend()) == []


def test_v2_rejects_partial_unique_group() -> None:
    payload = _partial_unique_backend()
    payload["schema_version"] = 2
    payload["backend"] = {"engine": "sqlite", "emitter": "sqlite_sync_v2"}
    del payload["repositories"][0]["transaction"]
    payload["repositories"][0]["methods"].pop()
    assert any(item.code == "invalid_name_list" for item in validate(payload))


def test_partial_unique_group_refuses_bad_predicates() -> None:
    payload = _partial_unique_backend()
    group = payload["tables"][0]["unique"][0]
    group["columns"] = ["nope"]
    group["where"][0]["bind"] = "argument"
    codes = {item.code for item in validate(payload)}
    assert {"unknown_unique_column", "invalid_unique_where_bind"} <= codes

    payload = _partial_unique_backend()
    payload["tables"][0]["unique"][0]["where"][0]["column"] = "owner_id"
    assert any(item.code == "invalid_unique_where_column" for item in validate(payload))

    payload = _partial_unique_backend()
    payload["tables"][0]["unique"][0]["where"] = []
    assert any(item.code == "invalid_unique_where" for item in validate(payload))

    payload = _partial_unique_backend()
    payload["tables"][0]["unique"][0]["name"] = "custom"
    assert any("unique_partial" in item.code for item in validate(payload))


# --- persistence_backend/v4: earlier_forms (SPEC_STANDARD §6.3) -------------


def _v4_backend() -> dict:
    payload = _table_backend()
    payload["schema_version"] = 4
    payload["repositories"][0]["transaction"] = "external"
    columns = payload["tables"][0]["columns"]
    columns.append({
        "column": "element", "field": "element", "storage": "json_model",
        "nullable": False, "check": None, "element_model": "ElementKey",
    })
    columns.append({
        "column": "flow", "field": "flow", "storage": "json_model",
        "nullable": False, "check": None, "element_model": "FlowVersion",
    })
    columns.append({
        "column": "enclosing_nodes", "field": "enclosing_nodes", "storage": "json_value",
        "nullable": False, "check": None, "element_model": None,
    })
    columns.append({
        "column": "note", "field": "note", "storage": "text",
        "nullable": True, "check": None, "element_model": None,
    })
    payload["earlier_forms"] = {
        "omitted_when_empty": [{"model": "ElementKey", "field": "enclosing"}],
        "value_forms": [{"model": "FlowVersion", "path": ["nodes", "map_over"], "form": "tuple_from_null_or_text"}],
        "added_columns": [
            {"table": "invoices", "column": "enclosing_nodes"},
            {"table": "invoices", "column": "note"},
        ],
    }
    return payload


def test_v4_earlier_forms_are_valid() -> None:
    assert validate(_v4_backend()) == []


def test_v4_with_empty_earlier_forms_is_valid() -> None:
    payload = _v4_backend()
    payload["earlier_forms"] = {"omitted_when_empty": [], "value_forms": [], "added_columns": []}
    assert validate(payload) == []


def test_v4_requires_earlier_forms_and_v3_refuses_them() -> None:
    payload = _v4_backend()
    del payload["earlier_forms"]
    assert any(item.code == "missing_persistence_backend_field" for item in validate(payload))

    payload = _v4_backend()
    payload["schema_version"] = 3
    assert any(item.code == "unknown_persistence_backend_field" for item in validate(payload))


def test_v4_declares_no_postgres_pair() -> None:
    payload = _v4_backend()
    payload["backend"] = {"engine": "postgres", "emitter": "postgres_sync_v1"}
    assert any(item.code == "unsupported_persistence_engine" for item in validate(payload))


def _codes(mutate) -> set[str]:
    payload = _v4_backend()
    mutate(payload)
    return {item.code for item in validate(payload)}


def test_v4_earlier_forms_refuse_what_would_be_a_migration() -> None:
    forms = lambda payload: payload["earlier_forms"]  # noqa: E731
    cases = {
        "unknown_earlier_forms_field": lambda p: forms(p).update(rename_columns=[]),
        "missing_earlier_forms_field": lambda p: forms(p).pop("value_forms"),
        "earlier_model_not_stored": lambda p: forms(p)["omitted_when_empty"][0].update(model="Invoice"),
        "unknown_earlier_value_form": lambda p: forms(p)["value_forms"][0].update(form="split_text"),
        "invalid_name_list": lambda p: forms(p)["value_forms"][0].update(path=[]),
        "unknown_earlier_table": lambda p: forms(p)["added_columns"][0].update(table="nope"),
        "unknown_earlier_column": lambda p: forms(p)["added_columns"][0].update(column="nope"),
        "earlier_key_column": lambda p: forms(p)["added_columns"][0].update(column="invoice_id"),
        "earlier_column_without_empty_value": lambda p: forms(p)["added_columns"][0].update(column="element"),
        "duplicate_earlier_form": lambda p: forms(p)["added_columns"].append({"table": "invoices", "column": "note"}),
        "unknown_earlier_omitted_when_empty_field": lambda p: forms(p)["omitted_when_empty"][0].update(default="[]"),
    }
    for code, mutate in cases.items():
        assert code in _codes(mutate), code


def test_v4_earlier_forms_are_not_lowered_for_aggregates() -> None:
    def into_aggregate(payload: dict) -> None:
        payload["aggregates"] = [{
            "aggregate": "invoice",
            "root": {"field": "invoice", "model": "Invoice", "table": "invoices", "key": ["invoice_id"]},
            "relations": [],
        }]
    assert "earlier_form_on_aggregate" in _codes(into_aggregate)
