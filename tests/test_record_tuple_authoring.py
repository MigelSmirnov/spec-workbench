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


PINNED = Path(__file__).parent / "fixtures" / "data_room" / "pinned_tables.json"


def registry_fixture(tmp_path, name):
    data = json.loads(PINNED.read_text(encoding="utf-8"))["snapshots"][name]
    root = tmp_path / name
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    provider = data["provider"]
    provider["backend_ir"]["backend"] = {"emitter": "python_constant_data_v1"}
    write(root / tables.DATA_PROVIDER_CLOSURE, provider)
    write(root / "70_field_projection_closure.json", data["projection"])
    write(root / "60_model_closure_domain.json", {
        "schema_version": "spec_workbench_model_closure.v1", "status": "closed",
        "models": data["models"]})
    (root / "01_models.md").write_text(data["model_source_excerpt"], encoding="utf-8")
    return root


def registry_add(root, row):
    form = author.template(root, author.ADD, "OWNER_ACTION_FIELDS")
    form.update(rows=[row], source_refs=["01_models.md M35"], basis="M35 supplies this row.")
    return form


def test_real_registry_fix_and_missing_codec_refusal(tmp_path):
    root = registry_fixture(tmp_path, "registry_before")
    original = contents(root)
    invalid = registry_add(root, {"action": "sign_out", "field": "not_a_codec", "source": "page"})
    preview = author.preview(root, invalid)
    assert preview["status"] == "blocked"
    assert "approval_digest" not in preview
    assert [f["code"] for f in preview["projection_reconciliation"]["added_findings"]] == [
        "action_field_without_codec"]
    with pytest.raises(ValueError, match="blocked by projection reconciliation"):
        author.apply(root, invalid, "anything")
    assert contents(root) == original
    form = registry_add(root, {"action": "show_confirmation", "field": "confirm_action", "source": "page"})
    preview = author.preview(root, form)
    impact = preview["projection_reconciliation"]
    assert impact["status"] == "checked" and not impact["added_findings"]
    assert [f["pattern"] for f in impact["removed_findings"]] == ["confirm_action"]
    assert preview["row_order"] == "append_only"
    assert author.apply(root, form, preview["approval_digest"])["status"] == "applied"
    after = cli.open_table(root, "OWNER_ACTION_FIELDS")["table"]
    expected = json.loads(PINNED.read_text())["snapshots"]["registry_after"]["provider"]["backend_ir"]["constants"]["OWNER_ACTION_FIELDS"]
    assert after["key"] == expected["key"]
    assert sorted(after["value"], key=lambda row: (row["action"], row["field"])) == sorted(
        expected["value"], key=lambda row: (row["action"], row["field"]))
    assert after["value"][-1] == form["rows"][0]
    assert {f["pattern"] for f in cli.reconcile_tables(root)["findings"]} == {
        "stated_version", "confirmation_value"}


def test_real_registry_create_round_trip(tmp_path):
    root = registry_fixture(tmp_path, "registry_after")
    path = root / tables.DATA_PROVIDER_CLOSURE
    provider = tables.read(path)
    expected = provider["backend_ir"]["constants"].pop("OWNER_ACTION_FIELDS")
    write(path, provider)
    form = author.template(root, author.CREATE, "OWNER_ACTION_FIELDS",
                           row_model=expected["row_model"], key=expected["key"])
    form.update(rows=expected["value"], source_refs=["01_models.md M35"], basis="M35 table.")
    preview = author.preview(root, form)
    assert preview["status"] == "preview"
    assert preview["projection_reconciliation"]["before"]["status"] == "invalid"
    assert preview["projection_reconciliation"]["baseline_comparable"] is False
    assert preview["projection_reconciliation"]["added_findings"] == []
    assert preview["projection_reconciliation"]["removed_findings"] == []
    assert {f["pattern"] for f in preview["projection_reconciliation"]["after"]["findings"]} == {"stated_version", "confirmation_value"}
    assert author.apply(root, form, preview["approval_digest"])["status"] == "applied"
    assert tables.read(path)["backend_ir"]["constants"]["OWNER_ACTION_FIELDS"] == expected


def test_existing_unsupported_source_requires_attestation(case):
    p = case / tables.DATA_PROVIDER_CLOSURE
    doc = tables.read(p)
    ref = "owner: accepted routing rule"
    doc["source_refs"].append(ref)
    write(p, doc)
    form = {**create_form(case), "source_refs": [ref]}
    with pytest.raises(ValueError, match="source_refs"):
        author.preview(case, form)
    form["source_attestations"] = {ref: "I checked the accepted owner rule."}
    report = author.preview(case, form)
    assert report["source_refs"][0]["status"] == "unsupported"
    assert report["source_refs"][0]["evidence_status"] == "author_attested_not_machine_resolved"
    for bad_ref in ("decision:A99", "owner: invented reference"):
        bad = {**form, "source_refs": [bad_ref], "source_attestations": {bad_ref: "Claimed"}}
        with pytest.raises(ValueError, match="source_refs"):
            author.preview(case, bad)
    assert author.apply(case, form, report["approval_digest"])["status"] == "applied"


def test_same_basis_is_not_appended_again(case):
    form = create_form(case)
    perform(case, form)
    path = case / tables.DATA_PROVIDER_CLOSURE
    rationale = tables.read(path)["rationale"]
    extra = add_form(case, [row("read", "new")])
    extra["basis"] = form["basis"]
    assert perform(case, extra)["status"] == "applied"
    assert tables.read(path)["rationale"] == rationale


# add_column: a new row-model field and its cell in every row, one patch.

def column_form(case, column="weight", column_type="int", fill=None):
    form = author.template(case, author.ADD_COLUMN, "ROUTES", column=column, column_type=column_type)
    values = fill if fill is not None else list(range(len(form["rows"])))
    form["rows"] = [{**r, column: v} for r, v in zip(form["rows"], values)]
    form.update(source_refs=["decision:A01"], basis="Accepted decision A01 weighs each route.")
    return form


def model_fields(case):
    return tables.read(case / "60_model_closure_values.json")["models"]["Route"]["fields"]


def test_add_column_preview_apply_and_retry(case):
    perform(case, create_form(case))
    template = author.template(case, author.ADD_COLUMN, "ROUTES", column="weight", column_type="int")
    # The existing rows, in order, without the new cell: nothing is prefilled.
    assert template["rows"] == [row(), row("write")]
    assert template["fields_after"] == {**model_fields(case), "weight": "int"}
    assert template["column_domain"] is None
    before = contents(case)
    form = column_form(case)
    preview = author.preview(case, form)
    assert preview["status"] == "preview" and preview["row_order"] == "unchanged"
    assert preview["column"] == "weight" and preview["row_model_file"] == "60_model_closure_values.json"
    assert "60_model_closure_values.json" in preview["patch"]
    assert tables.DATA_PROVIDER_CLOSURE in preview["patch"]
    assert contents(case) == before
    assert author.apply(case, form, preview["approval_digest"])["status"] == "applied"
    current = contents(case)
    assert {k for k in current if current[k] != before[k]} == {
        tables.DATA_PROVIDER_CLOSURE, "60_model_closure_values.json"}
    assert list(model_fields(case))[-1] == "weight"
    assert cli.open_table(case, "ROUTES")["table"]["value"] == [
        {**row(), "weight": 0}, {**row("write"), "weight": 1}]
    # Retrying the completed column form writes nothing.
    assert author.preview(case, form)["status"] == "no_op"
    assert contents(case) == current
    # The new field's rows still append through add_rows; the old form is then stale.
    assert perform(case, add_form(case, [{**row("read", "x"), "weight": 5}]))["status"] == "applied"
    with pytest.raises(ValueError, match="changed since the template"):
        author.preview(case, form)


def test_add_column_optional_enum_needs_every_cell(case):
    perform(case, create_form(case))
    form = author.template(case, author.ADD_COLUMN, "ROUTES", column="fallback", column_type="Origin | None")
    assert form["column_domain"] == ["page", "user", None]
    form.update(source_refs=["decision:A01"], basis="Fallback origins.")
    # An unfilled row is refused even where null is a legal value.
    with pytest.raises(ValueError, match="fields must exactly match"):
        author.preview(case, form)
    form["rows"] = [{**form["rows"][0], "fallback": None}, {**form["rows"][1], "fallback": "user"}]
    assert perform(case, form)["status"] == "applied"


@pytest.mark.parametrize("change, message", [
    (lambda rows: [{**rows[0], "priority": 9}, rows[1]], "only weight is filled in"),
    (lambda rows: list(reversed(rows)), "only weight is filled in"),
    (lambda rows: rows[:1], "only weight is filled in"),
    (lambda rows: [{**rows[0], "weight": "heavy"}, rows[1]], "does not match int"),
])
def test_add_column_keeps_rows_and_order(case, change, message):
    perform(case, create_form(case))
    form = column_form(case)
    before = contents(case)
    with pytest.raises(ValueError, match=message):
        author.preview(case, {**form, "rows": change(form["rows"])})
    assert contents(case) == before


@pytest.mark.parametrize("column, column_type, message", [
    ("priority", "int", "already has a field priority"),
    ("Weight", "int", "lower_snake"),
    ("class", "int", "lower_snake"),
    ("weight", "float", "unsupported record_tuple field type"),
    ("weight", "Unknown", "unsupported record_tuple field type"),
])
def test_add_column_refuses_bad_columns(case, column, column_type, message):
    perform(case, create_form(case))
    with pytest.raises(ValueError, match=message):
        author.template(case, author.ADD_COLUMN, "ROUTES", column=column, column_type=column_type)


def test_add_column_refuses_a_shared_row_model(case):
    perform(case, create_form(case))
    perform(case, {**author.template(case, author.CREATE, "OTHER_ROUTES", row_model="Route",
                                     key=["operation", "field"]),
                   "rows": [row()], "source_refs": ["decision:A01"], "basis": "A second routing table."})
    with pytest.raises(ValueError, match="table OTHER_ROUTES"):
        author.template(case, author.ADD_COLUMN, "ROUTES", column="weight", column_type="int")


def test_add_column_refuses_a_row_model_used_as_a_field_type(case):
    perform(case, create_form(case))
    path = case / "60_model_closure_values.json"
    doc = tables.read(path)
    doc["models"]["Plan"] = {"identity": "value", "fields": {"route": "Route"}}
    write(path, doc)
    with pytest.raises(ValueError, match="field type of model Plan"):
        author.template(case, author.ADD_COLUMN, "ROUTES", column="weight", column_type="int")


def test_add_column_refuses_a_stale_model_or_table(case):
    perform(case, create_form(case))
    form = column_form(case)
    perform(case, add_form(case, [row("read", "x")]))
    with pytest.raises(ValueError, match="existing table changed|stale form"):
        author.preview(case, form)
    form = column_form(case)
    path = case / "60_model_closure_values.json"
    doc = tables.read(path)
    doc["models"]["Route"]["fields"]["note"] = "str"
    write(path, doc)
    with pytest.raises(ValueError, match="changed since the template"):
        author.preview(case, form)


def test_add_column_cli(case, tmp_path, capsys):
    perform(case, create_form(case))
    with pytest.raises(SystemExit):
        cli.main([str(case), "add_column", "ROUTES", "--column", "weight"])
    capsys.readouterr()
    with pytest.raises(SystemExit):
        cli.main([str(case), "add_rows", "ROUTES", "--column", "weight", "--type", "int"])
    capsys.readouterr()
    assert cli.main([str(case), "add_column", "ROUTES", "--column", "weight", "--type", "int"]) == 0
    form = json.loads(capsys.readouterr().out)
    form["rows"] = [{**r, "weight": 1} for r in form["rows"]]
    form.update(source_refs=["decision:A01"], basis="Weighted.")
    path = tmp_path / "column.json"
    write(path, form)
    assert cli.main([str(case), "preview", str(path)]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert cli.main([str(case), "apply", str(path), "--preview-digest", preview["approval_digest"]]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "applied"
    assert model_fields(case)["weight"] == "int"


def test_add_column_refuses_a_row_model_with_a_state1_record(case):
    perform(case, create_form(case))
    (case / "01_models.md").write_text("# State 1\n\n## Model M01 — Route\n\n### Identity\n\nvalue\n",
                                       encoding="utf-8")
    with pytest.raises(ValueError, match="State 1 model record 01_models.md:3"):
        author.template(case, author.ADD_COLUMN, "ROUTES", column="weight", column_type="int")
