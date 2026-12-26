"""Scalar data-provider constants in the data room: set, rename, remove (single-file apply)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import constant_authoring as constants
import design_data_room as cli
import record_tuple_workbench as tables


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def case(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    root = tmp_path / "examples" / "synthetic"
    root.mkdir(parents=True)
    (root / "02_rules.md").write_text(
        "# State 2\n\n## Accepted decision A01 — Gateway\n\nThe gateway reads the path PATH_SEGMENT.\n")
    (root / "30_modules.md").write_text("# State 3\n\ndata owns:\n\nPATH_SEGMENT\nTIMEOUT_SECONDS\n")
    (root / "80_notes.md").write_text(
        "gateway.read: MUST request the imported PATH_SEGMENT constant within the imported "
        "TIMEOUT_SECONDS constant.\n"
        "gateway.read: MUST send the header \"Authorization\" and treat 404 as not found.\n")
    history = root / "questions" / "state2" / "round-01"
    history.mkdir(parents=True)
    (history / "summary.md").write_text("asked about PATH_SEGMENT\n")
    write(root / "65_imports.json", {"schema_version": "x", "scopes": {
        "gateway.read": {"uses": [{"symbol": "PATH_SEGMENT", "provider": "data", "as": "reads",
                                   "basis": "note:gateway.read#1"}],
                         "rejected": [{"symbol": "PATH_SEGMENT", "provider": "data",
                                       "reason": "history"}]}}})
    write(root / tables.DATA_PROVIDER_CLOSURE, {
        "schema_version": "spec_workbench_data_provider_backend_closure.v1", "status": "closed",
        "source_refs": ["decision:A01"], "rationale": "Accepted gateway. PATH_SEGMENT is the path.",
        "backend_ir": {"kind": "data_provider_backend", "schema_version": 2,
                       "backend": {"emitter": "python_constant_data_v1"},
                       "wiring": {"module": "data", "models_module": "synthetic.models"},
                       "constants": {
                           "PATH_SEGMENT": {"value_type": "string", "value": "projects"},
                           "TIMEOUT_SECONDS": {"value_type": "positive_integer", "value": 5}}}})
    return root


def provider(case):
    return json.loads((case / tables.DATA_PROVIDER_CLOSURE).read_text())


def form(case, operation, symbol, **fields):
    return {**constants.template(case, operation, symbol),
            "source_refs": ["decision:A01"], "basis": "Accepted decision A01.", **fields}


def perform(case, filled):
    report = constants.preview(case, filled)
    return report, constants.apply(case, filled, report.get("approval_digest"))


def test_set_declares_a_new_constant_and_lists_the_work_it_leaves(case):
    before = (case / "80_notes.md").read_bytes()
    filled = form(case, constants.SET, "AUTHORIZATION_HEADER", value_type="string", value="Authorization")
    report = constants.preview(case, filled)
    assert report["status"] == "preview" and report["writes"] == [tables.DATA_PROVIDER_CLOSURE]
    work = {item["what"]: item for item in report["follow_up"]}
    assert work["export"]["path"] == "30_modules.md"
    assert work["literal"]["path"] == "80_notes.md" and work["literal"]["line"] == 2
    _, applied = perform(case, filled)
    assert applied["status"] == "applied"
    declared = provider(case)["backend_ir"]["constants"]
    assert declared["AUTHORIZATION_HEADER"] == {"value_type": "string", "value": "Authorization"}
    assert list(declared) == sorted(declared)  # 6.10: alphabetical
    assert "AUTHORIZATION_HEADER: Accepted decision A01." in provider(case)["rationale"]
    assert (case / "80_notes.md").read_bytes() == before  # the room writes the provider only


def test_set_finds_an_integer_literal_and_a_value_already_at_home(case):
    report = constants.preview(case, form(case, constants.SET, "NOT_FOUND_STATUS",
                                          value_type="positive_integer", value=404))
    assert [item["line"] for item in report["follow_up"] if item["what"] == "literal"] == [2]
    report = constants.preview(case, form(case, constants.SET, "OTHER_PATH",
                                          value_type="string", value="projects"))
    assert [item["constant"] for item in report["follow_up"] if item["what"] == "same_value"] == ["PATH_SEGMENT"]


def test_set_changes_a_value_and_names_its_readers(case):
    filled = form(case, constants.SET, "TIMEOUT_SECONDS", value_type="positive_integer", value=10)
    report = constants.preview(case, filled)
    assert {(item["what"], item["path"]) for item in report["follow_up"] if item["what"] == "reader"} == {
        ("reader", "30_modules.md"), ("reader", "80_notes.md")}
    perform(case, filled)
    assert provider(case)["backend_ir"]["constants"]["TIMEOUT_SECONDS"]["value"] == 10
    same = form(case, constants.SET, "TIMEOUT_SECONDS", value_type="positive_integer", value=10)
    assert constants.preview(case, same)["status"] == "no_op"


def test_rename_writes_one_file_and_lists_every_mention(case):
    filled = form(case, constants.RENAME, "PATH_SEGMENT", new_symbol="CONTEXT_OPERATION",
                  value="read_project_context")
    report = constants.preview(case, filled)
    places = {(item["path"], item.get("line"), item.get("field")) for item in report["follow_up"]
              if item["what"] == "mention"}
    assert places == {("02_rules.md", 5, None), ("30_modules.md", 5, None), ("80_notes.md", 1, None),
                      ("65_imports.json", None, "uses"), (tables.DATA_PROVIDER_CLOSURE, None, "rationale")}
    # question rounds keep the names they asked about; a rejected import row is history
    assert not any("questions" in str(item.get("path")) for item in report["follow_up"])
    export = next(item for item in report["follow_up"] if item.get("path") == "30_modules.md")
    assert "CONTEXT_OPERATION" in export["do"]
    perform(case, filled)
    declared = provider(case)["backend_ir"]["constants"]
    assert "PATH_SEGMENT" not in declared
    assert declared["CONTEXT_OPERATION"] == {"value_type": "string", "value": "read_project_context"}
    assert "PATH_SEGMENT" in (case / "80_notes.md").read_text()  # not rewritten: the author does it


def test_remove_lists_what_still_names_the_constant(case):
    filled = form(case, constants.REMOVE, "TIMEOUT_SECONDS")
    report = constants.preview(case, filled)
    export = next(item for item in report["follow_up"] if item.get("path") == "30_modules.md")
    assert export["do"] == "remove it from what data_provider owns"
    perform(case, filled)
    assert list(provider(case)["backend_ir"]["constants"]) == ["PATH_SEGMENT"]
    with pytest.raises(ValueError, match="no constants"):
        constants.preview(case, form(case, constants.REMOVE, "PATH_SEGMENT"))


@pytest.mark.parametrize("value_type,value", [
    ("string", ""), ("positive_integer", 0), ("positive_integer", True), ("boolean", 1),
    ("string_tuple", ["a", "a"]), ("string_mapping", {}), ("record_tuple", []), ("float", 1.5)])
def test_values_follow_the_standard(case, value_type, value):
    with pytest.raises(ValueError):
        constants.preview(case, form(case, constants.SET, "NEW_VALUE", value_type=value_type, value=value))


def test_refusals(case):
    with pytest.raises(ValueError, match="source_refs"):
        constants.preview(case, form(case, constants.SET, "NEW_VALUE", value_type="boolean", value=True,
                                     source_refs=[]))
    with pytest.raises(ValueError, match="already exists"):
        constants.preview(case, form(case, constants.RENAME, "PATH_SEGMENT", new_symbol="TIMEOUT_SECONDS"))
    with pytest.raises(ValueError, match="UPPER_SNAKE"):
        constants.preview(case, form(case, constants.RENAME, "PATH_SEGMENT", new_symbol="pathSegment"))
    with pytest.raises(ValueError, match="no such constant"):
        constants.template(case, constants.REMOVE, "MISSING")
    filled = form(case, constants.SET, "TIMEOUT_SECONDS", value_type="positive_integer", value=7)
    report = constants.preview(case, filled)
    with pytest.raises(ValueError, match="approval"):
        constants.apply(case, filled, "wrong")
    perform(case, form(case, constants.SET, "TIMEOUT_SECONDS", value_type="positive_integer", value=9))
    with pytest.raises(ValueError, match="changed since the template"):
        constants.apply(case, filled, report["approval_digest"])


def test_a_table_is_left_to_the_table_forms(case):
    data = provider(case)
    data["backend_ir"]["constants"]["ROWS"] = {"value_type": "record_tuple", "row_model": "Row", "value": []}
    write(case / tables.DATA_PROVIDER_CLOSURE, data)
    with pytest.raises(ValueError, match="create/add_rows"):
        constants.template(case, constants.SET, "ROWS")


def test_the_data_room_lists_opens_and_edits_constants(case, capsys, tmp_path):
    assert cli.main([str(case), "list"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert [item["symbol"] for item in listed["constants"]] == ["PATH_SEGMENT", "TIMEOUT_SECONDS"]
    assert cli.main([str(case), "open", "PATH_SEGMENT"]) == 0
    card = json.loads(capsys.readouterr().out)
    assert card["constant"]["value"] == "projects" and "rename" in card["forms"]
    assert cli.main([str(case), "set_constant", "TIMEOUT_SECONDS"]) == 0
    filled = {**json.loads(capsys.readouterr().out), "value": 8,
              "source_refs": ["decision:A01"], "basis": "Accepted decision A01."}
    path = tmp_path / "form.json"
    write(path, filled)
    assert cli.main([str(case), "preview", str(path)]) == 0
    digest = json.loads(capsys.readouterr().out)["approval_digest"]
    assert cli.main([str(case), "apply", str(path), "--preview-digest", digest]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "applied"
    assert provider(case)["backend_ir"]["constants"]["TIMEOUT_SECONDS"]["value"] == 8
