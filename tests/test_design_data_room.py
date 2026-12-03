"""W1: read-only table cards and independent reconciliation regressions."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import design_data_room as room
from canonical_cases import canonical_case

FIXTURE = Path(__file__).parent / "fixtures" / "data_room" / "pinned_tables.json"


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False) + "\n", encoding="utf-8")


def materialize(tmp_path, name):
    snapshot = json.loads(FIXTURE.read_text(encoding="utf-8"))["snapshots"][name]
    root = tmp_path / name
    root.mkdir()
    write(root / "70_data_provider_closure.json", snapshot["provider"])
    if snapshot["projection"] is not None:
        write(root / "70_field_projection_closure.json", snapshot["projection"])
    write(root / "60_model_closure_values.json", {
        "schema_version": "spec_workbench_model_closure.v1",
        "status": "closed", "models": snapshot["models"]})
    return root


def contents(root):
    return {str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def unused(report):
    return {(f["carrier"], f["pattern"]) for f in report["findings"]
            if f["code"] == "codec_without_action_reference"}


def test_pinned_registry_regression(tmp_path):
    before = materialize(tmp_path, "registry_before")
    after = materialize(tmp_path, "registry_after")
    expected_envelope = {("request", "stated_version"), ("request", "confirmation_value")}
    previous = contents(before), contents(after)
    first, second = room.reconcile_tables(before), room.reconcile_tables(after)
    assert first["counts"] == {"codec_rows": 44, "action_rows": 68,
                               "resolved_action_references": 68, "unreferenced_codecs": 3}
    assert second["counts"] == {"codec_rows": 44, "action_rows": 69,
                                "resolved_action_references": 69, "unreferenced_codecs": 2}
    assert unused(first) == expected_envelope | {("values", "confirm_action")}
    assert unused(second) == expected_envelope
    for report in (first, second):
        assert report["status"] == "findings"
        assert report["consumer_coverage"] == "not_judged"
        assert report["composition_coverage"] == "not_judged"
        assert report["enum_membership"] == "not_judged"
        assert all(x["disposition"] == "unresolved" for x in report["findings"])
    assert previous == (contents(before), contents(after))


def test_cards_on_both_pinned_cases(tmp_path):
    registry = materialize(tmp_path, "registry_after")
    kernel = materialize(tmp_path, "kernel")
    previous = contents(registry), contents(kernel)
    card = room.open_table(registry, "OWNER_ACTION_FIELDS")
    assert card["table"]["key"] == ["action", "field"]
    assert len(card["table"]["value"]) == 69
    assert card["row_model"]["status"] == "resolved"
    assert card["row_model"]["name"] == "OwnerActionField"
    assert any(e["kind"] == "backend_ir" and e["consumer"] == "owner_form_fields"
               for e in card["consumers"])
    assert card["return_to"]["working_copy"] == str(registry.resolve())
    other = room.open_table(kernel, "WAIT_REASON_RESTING_STATUSES")
    assert other["table"]["key"] == ["reason"]
    assert len(other["table"]["value"]) == 3
    assert other["row_model"]["name"] == "WaitReasonRestingStatus"
    assert room.reconcile_tables(kernel)["status"] == "not_applicable"
    assert room.list_tables(kernel)["tables"][0]["symbol"] == "WAIT_REASON_RESTING_STATUSES"
    assert previous == (contents(registry), contents(kernel))


def test_live_canonical_registry_card():
    root = canonical_case("registry")
    card = room.open_table(root, "OWNER_ACTION_FIELDS")
    assert card["table"]["key"] == ["action", "field"]
    assert card["row_model"]["status"] == "resolved"


def test_live_canonical_kernel_card():
    root = canonical_case("cabinet-kernel")
    card = room.open_table(root, "WAIT_REASON_RESTING_STATUSES")
    assert card["table"]["key"] == ["reason"]
    assert card["row_model"]["status"] == "resolved"


def test_reconcile_uses_roles_not_registry_names(tmp_path):
    root = materialize(tmp_path, "registry_after")
    p = root / "70_data_provider_closure.json"
    f = root / "70_field_projection_closure.json"
    provider, projection = json.loads(p.read_text()), json.loads(f.read_text())
    tables = provider["backend_ir"]["constants"]
    ir = projection["backend_ir"]
    for old, new, section, names in [
        ("OWNER_FORM_FIELDS", "WIRE_FIELDS", "codecs",
         {"name": "wire", "carrier": "root", "reads_as": "codec"}),
        ("OWNER_ACTION_FIELDS", "OP_FIELDS", "action_fields",
         {"action": "operation", "field": "wire", "source": "origin"}),
    ]:
        table = tables.pop(old)
        table["key"] = [names[k] for k in table["key"]]
        table["value"] = [{names[k]: v for k, v in row.items()} for row in table["value"]]
        tables[new] = table
        role = ir[section]
        role["constant"] = new
        for key, value in list(role.items()):
            if key != "constant":
                role[key] = names[value]
    write(p, provider)
    write(f, projection)
    report = room.reconcile_tables(root)
    assert unused(report) == {("request", "stated_version"), ("request", "confirmation_value")}
    assert report["tables"] == {"codecs": "WIRE_FIELDS", "action_fields": "OP_FIELDS"}
    # An unresolved forward reference is independently detected.
    tables["OP_FIELDS"]["value"].append({"operation": "test", "wire": "no_such_field", "origin": "page"})
    write(p, provider)
    report = room.reconcile_tables(root)
    assert any(f["code"] == "action_field_without_codec" and f["pattern"] == "no_such_field"
               for f in report["findings"])


def test_absent_incomplete_and_invalid_are_not_pass(tmp_path, capsys):
    root = materialize(tmp_path, "registry_after")
    path = root / "70_field_projection_closure.json"
    complete = json.loads(path.read_text())
    draft = copy.deepcopy(complete)
    draft["status"] = "in_progress"
    write(path, draft)
    assert room.reconcile_tables(root)["status"] == "not_judged"
    draft["status"] = "closed"
    draft["backend_ir"]["roots"] = {}
    write(path, draft)
    assert room.main([str(root), "reconcile"]) == 2
    assert json.loads(capsys.readouterr().out)["status"] == "invalid"
    path.unlink()
    assert room.reconcile_tables(root)["status"] == "not_applicable"
    assert room.reconcile_tables(root)["consumer_coverage"] == "not_judged"


def test_source_ref_resolution():
    location = {"path": "01_models.md", "start_line": 1, "end_line": 4}
    catalog = [("M35", location)]
    assert room._resolve_ref("01_models.md M35", catalog)["status"] == "resolved"
    assert room._resolve_ref("01_models.md M36", catalog)["status"] == "dangling"
    assert room._resolve_ref("owner: a decision in prose", catalog)["status"] == "unsupported"
    assert room._resolve_ref("M35", catalog * 2)["status"] == "ambiguous"


def test_invalid_keys_and_duplicate_patterns(tmp_path):
    root = materialize(tmp_path, "registry_after")
    p = root / "70_data_provider_closure.json"
    provider = json.loads(p.read_text())
    constants = provider["backend_ir"]["constants"]
    constants["OWNER_FORM_FIELDS"]["value"].append(constants["OWNER_FORM_FIELDS"]["value"][0])
    write(p, provider)
    with pytest.raises(room.DataRoomError, match="duplicate pattern"):
        room.reconcile_tables(root)


def test_v1_keyless_card(tmp_path):
    root = materialize(tmp_path, "flow")
    previous = contents(root)
    report = room.list_tables(root)
    assert report["status"] == "closed"
    assert report["tables"] == [{
        "symbol": "AUTHENTICATION_FAILURE_DELAYS", "status": "listed",
        "row_model": "AuthenticationFailureDelayRule",
        "key": None, "key_status": "absent", "row_count": 9, "total": None}]
    card = room.open_table(root, "AUTHENTICATION_FAILURE_DELAYS")
    assert card["key_status"] == "absent"
    assert "key" not in card["table"]
    assert "total" not in card["table"]
    assert card["row_model"]["status"] == "resolved"
    assert len(card["table"]["value"]) == 9
    assert room.reconcile_tables(root)["status"] == "not_applicable"
    assert previous == contents(root)


@pytest.mark.parametrize("bad_key", [None, [], ["reason", "reason"], "reason"])
def test_invalid_table_does_not_hide_other_tables(tmp_path, bad_key):
    root = materialize(tmp_path, "kernel")
    p = root / "70_data_provider_closure.json"
    provider = json.loads(p.read_text())
    tables = provider["backend_ir"]["constants"]
    tables["BROKEN"] = copy.deepcopy(tables["WAIT_REASON_RESTING_STATUSES"])
    tables["BROKEN"]["key"] = bad_key
    write(p, provider)
    report = room.list_tables(root)
    assert report["status"] == "partial"
    assert {t["symbol"]: t["status"] for t in report["tables"]} == {
        "BROKEN": "invalid", "WAIT_REASON_RESTING_STATUSES": "listed"}
    assert room.open_table(root, "WAIT_REASON_RESTING_STATUSES")["key_status"] == "declared"
    with pytest.raises(room.DataRoomError, match="malformed record_tuple key"):
        room.open_table(root, "BROKEN")


@pytest.mark.parametrize("symbol", ["OWNER_FORM_FIELDS", "OWNER_ACTION_FIELDS"])
def test_reconciliation_requires_declared_keys(tmp_path, symbol):
    root = materialize(tmp_path, "registry_after")
    p = root / "70_data_provider_closure.json"
    provider = json.loads(p.read_text())
    del provider["backend_ir"]["constants"][symbol]["key"]
    write(p, provider)
    assert room.open_table(root, symbol)["key_status"] == "absent"
    with pytest.raises(room.DataRoomError, match="unsupported field projection table keys"):
        room.reconcile_tables(root)


def projection_v2(root, choices=None):
    path = root / "70_field_projection_closure.json"
    doc = json.loads(path.read_text())
    doc["backend_ir"]["schema_version"] = 2
    doc["backend_ir"]["choices"] = choices if choices is not None else {
        "field": "choices", "member": "member",
        "types": {"values": "OwnerValues", "request": "OwnerRequest"}}
    write(path, doc)
    return path


def test_field_projection_v2_is_read(tmp_path):
    # registry's spec moved to v2 (spec-workbench #229, code-factory #289):
    # every operation of the room failed on it as an unsupported IR version.
    root = materialize(tmp_path, "registry_after")
    v1 = room.reconcile_tables(root)
    assert v1["choices"]["status"] == "not_applicable"
    projection_v2(root)
    previous = contents(root)
    report = room.reconcile_tables(root)
    assert report["counts"] == v1["counts"]
    assert unused(report) == unused(v1)
    choices = report["choices"]
    assert choices["status"] == "declared"
    assert choices["field"] == "choices" and choices["member"] == "member"
    codecs = room._constants(json.loads((root / "70_data_provider_closure.json").read_text())["backend_ir"])
    assert choices["member_codecs"] == sorted(
        row["name"] for row in codecs["OWNER_FORM_FIELDS"]["value"] if row["reads_as"] == "member")
    assert choices["members"] == "not_judged"
    card = room.open_table(root, "OWNER_ACTION_FIELDS")
    assert any(e["kind"] == "backend_ir" for e in card["consumers"])
    assert previous == contents(root)


@pytest.mark.parametrize("choices, message", [
    ({"field": "choices", "member": "member"}, "exactly field, member and types"),
    ({"field": "choices", "member": "member", "types": {"values": "OwnerValues"}}, "one root model for each carrier"),
    ({"field": "", "member": "member", "types": {"values": "V", "request": "R"}}, "choices.field"),
])
def test_field_projection_v2_choices_must_be_whole(tmp_path, choices, message):
    root = materialize(tmp_path, "registry_after")
    projection_v2(root, choices)
    with pytest.raises(room.DataRoomError, match=message):
        room.reconcile_tables(root)


def test_unknown_field_projection_version_is_invalid(tmp_path):
    root = materialize(tmp_path, "registry_after")
    path = projection_v2(root)
    doc = json.loads(path.read_text())
    doc["backend_ir"]["schema_version"] = 3
    write(path, doc)
    with pytest.raises(room.DataRoomError, match="unsupported backend IR version"):
        room.reconcile_tables(root)


def test_live_canonical_flow_card():
    root = canonical_case("cabinet-flow")
    card = room.open_table(root, "AUTHENTICATION_FAILURE_DELAYS")
    assert card["row_model"]["status"] == "resolved"
