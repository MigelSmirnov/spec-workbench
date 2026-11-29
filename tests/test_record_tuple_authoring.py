"""W4 author forms, real single-file git apply, independent synthetic data."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import design_data_room as cli
import record_tuple_authoring as author
import record_tuple_workbench as tables


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def case(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    root = tmp_path / "examples" / "synthetic"
    root.mkdir(parents=True)
    (root / "02_rules.md").write_text("# State 2\n\n## Accepted decision A01 — Routing\n\nEach permitted route has a label.\n")
    write(root / "60_model_closure_values.json", {
        "schema_version": "spec_workbench_model_closure.v1", "status": "closed",
        "identity_scope": "contract_only", "models": {
            "Operation": {"kind": "enum", "values": ["read", "write"]},
            "Origin": {"kind": "enum", "members": {"PAGE": "page", "USER": "user"}},
            "Route": {"identity": "value", "fields": {"operation": "Operation",
                        "field": "str", "origin": "Origin", "priority": "int", "enabled": "bool"}},
            "Finite": {"identity": "value", "fields": {"operation": "Operation",
                       "enabled": "bool", "origin": "Origin | None"}}}})
    write(root / tables.DATA_PROVIDER_CLOSURE, {
        "schema_version": "spec_workbench_data_provider_backend_closure.v1", "status": "closed",
        "source_refs": ["decision:A01"], "rationale": "Accepted routing.",
        "backend_ir": {"kind": "data_provider_backend", "schema_version": 2,
                       "backend": {"emitter": "python_constant_data_v1"},
                       "wiring": {"module": "data", "models_module": "synthetic.models"},
                       "constants": {"UNRELATED": {"value_type": "string", "value": "keep me"}}}})
    return root


def contents(root):
    return {p.name: p.read_bytes() for p in root.iterdir() if p.is_file()}


def row(operation="read", field="id", origin="page", priority=0, enabled=True):
    return dict(operation=operation, field=field, origin=origin, priority=priority, enabled=enabled)


def create_form(case, rows=None):
    return {**author.template(case, author.CREATE, "ROUTES", row_model="Route",
                              key=["operation", "field"]),
            "rows": rows if rows is not None else [row(), row("write")],
            "source_refs": ["decision:A01"], "basis": "Accepted decision A01 gives these routes."}


def add_form(case, rows):
    return {**author.template(case, author.ADD, "ROUTES"), "rows": rows,
            "source_refs": ["decision:A01"], "basis": "Accepted routing table, remaining rows."}


def perform(case, form):
    report = author.preview(case, form)
    return author.apply(case, form, report.get("approval_digest"))


def test_create_preview_apply_and_retry(case):
    original = contents(case)
    form = create_form(case)
    assert form["finite_domains"]["origin"] == ["page", "user"]
    assert form["expected_table"] is None
    preview = author.preview(case, form)
    assert preview["status"] == "preview" and preview["rows_after"] == 2
    assert "ROUTES" in preview["patch"] and preview["identity_check"] == "no_new_findings"
    assert contents(case) == original
    for approval in (None, "wrong"):
        with pytest.raises(ValueError, match="approval"):
            author.apply(case, form, approval)
        assert contents(case) == original
    modified = {**form, "rows": [row(priority=1)]}
    with pytest.raises(ValueError, match="approval"):
        author.apply(case, modified, preview["approval_digest"])
    assert contents(case) == original
    result = author.apply(case, form, preview["approval_digest"])
    assert result["status"] == "applied"
    current = contents(case)
    assert {k for k in current if current[k] != original[k]} == {tables.DATA_PROVIDER_CLOSURE}
    card = cli.open_table(case, "ROUTES")
    assert card["table"]["key"] == ["operation", "field"]
    assert card["table"]["value"] == form["rows"]
    assert tables.read(case / tables.DATA_PROVIDER_CLOSURE)["backend_ir"]["constants"]["UNRELATED"]["value"] == "keep me"
    assert author.apply(case, form, preview["approval_digest"])["status"] == "no_op"
    assert contents(case) == current


def test_append_only_and_conflict(case):
    perform(case, create_form(case))
    form = add_form(case, [row(), row("read", "other", "user", -2, False)])
    before = contents(case)
    preview = author.preview(case, form)
    assert preview["rows_before"] == 2 and preview["rows_after"] == 3
    assert contents(case) == before
    assert author.apply(case, form, preview["approval_digest"])["status"] == "applied"
    assert cli.open_table(case, "ROUTES")["table"]["value"] == [row(), row("write"), form["rows"][1]]
    before = contents(case)
    assert perform(case, form)["status"] == "no_op"
    with pytest.raises(ValueError, match="conflicting existing key"):
        author.preview(case, add_form(case, [row(priority=4)]))
    with pytest.raises(ValueError, match="model, key or coverage"):
        author.preview(case, {**add_form(case, [row("write", "new")]), "key": ["field"]})
    assert contents(case) == before


@pytest.mark.parametrize("rows", [
    [row(), row()], [row(priority=True)], [row(enabled=1)], [row(origin="unknown")],
    [row(operation="delete")], [row(field="")], [{"operation": "read"}], [],
])
def test_invalid_rows_never_write(case, rows):
    original = contents(case)
    with pytest.raises(ValueError):
        author.preview(case, create_form(case, rows))
    assert contents(case) == original


def test_stale_sources_and_appeared_symbol(case):
    form = create_form(case)
    p = case / "02_rules.md"
    preview = author.preview(case, form)
    p.write_text(p.read_text() + "\nA later edit.\n")
    with pytest.raises(ValueError, match="stale form"):
        author.apply(case, form, preview["approval_digest"])
    assert "ROUTES" not in tables.read(case / tables.DATA_PROVIDER_CLOSURE)["backend_ir"]["constants"]
    stale = create_form(case)
    perform(case, create_form(case, [row(priority=3)]))
    before = contents(case)
    with pytest.raises(ValueError, match="appeared or conflicts"):
        author.preview(case, stale)
    assert contents(case) == before


def test_reject_unresolved_basis_and_cross_working_copy(case):
    form = create_form(case)
    before = contents(case)
    for bad in ({**form, "source_refs": ["decision:A99"]}, {**form, "basis": ""},
                {**form, "working_copy": "/different/copy"}):
        with pytest.raises(ValueError):
            author.preview(case, bad)
    assert contents(case) == before


def test_total_cartesian_key_and_optional_enum(case):
    form = author.template(case, author.CREATE, "FINITE", row_model="Finite",
                           key=["operation", "enabled"], total=True)
    form.update(source_refs=["decision:A01"], basis="Complete finite routing.",
                rows=[dict(operation=op, enabled=b, origin=None)
                      for op in ("read", "write") for b in (False, True)])
    with pytest.raises(ValueError, match="total key misses"):
        author.preview(case, {**form, "rows": form["rows"][:-1]})
    assert perform(case, form)["status"] == "applied"
    assert cli.open_table(case, "FINITE")["table"]["total"] is True


def test_v1_upgrade_requires_explicit_choice(case):
    p = case / tables.DATA_PROVIDER_CLOSURE
    doc = tables.read(p)
    doc["backend_ir"]["schema_version"] = 1
    write(p, doc)
    form = create_form(case)
    with pytest.raises(ValueError, match="allow_upgrade_v1"):
        author.preview(case, form)
    assert perform(case, {**form, "allow_upgrade_v1": True})["status"] == "applied"
    assert tables.read(p)["backend_ir"]["schema_version"] == 2


def test_cli_single_entry(case, tmp_path, capsys):
    assert cli.main([str(case), "create", "ROUTES", "--row-model", "Route",
                     "--key", "operation", "field"]) == 0
    form = json.loads(capsys.readouterr().out)
    form.update(rows=[row()], source_refs=["decision:A01"], basis="Approved.")
    path = tmp_path / "form.json"
    write(path, form)
    assert cli.main([str(case), "preview", str(path)]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert cli.main([str(case), "apply", str(path), "--approve", preview["approval_digest"]]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "applied"
    assert cli.main([str(case), "open", "ROUTES"]) == 0
    assert json.loads(capsys.readouterr().out)["table"]["value"] == [row()]
