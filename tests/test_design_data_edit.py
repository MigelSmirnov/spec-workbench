"""A property or determinism flag changes together with its rationale (tools/design_data_edit.py)."""
from __future__ import annotations

import difflib
import json
from pathlib import Path

import pytest

import design_data_edit as tool
import design_stage6_data as data_closure

PROPERTY = "result.project_id == validation.project_id"


def _case(tmp_path: Path) -> Path:
    project = tmp_path / "case"
    project.mkdir()
    closure = {
        "placements": [
            {"address": "determinism.build_context", "reason": "pure", "source_refs": ["decision:A1"]},
            {"address": "properties.build_context", "reason": "carried unchanged",
             "source_refs": ["accepted-spec:x#properties.build_context"]},
            {"address": "determinism.zeta", "reason": "reads only its arguments", "source_refs": ["decision:A2"]},
        ],
        "schema_version": data_closure.SCHEMA,
        "sections": {"config": {}, "rules": {}, "persistence": {},
                     "properties": {"build_context": [PROPERTY]},
                     "determinism": {"zeta": True, "build_context": True}},
        "status": "closed",
    }
    plan = {"schema_version": "x", "functions": [
        {"function": "build_context", "module": "module:guard", "purpose": "old purpose"},
        {"function": "alpha", "module": "module:guard", "purpose": "a"},
        {"function": "zeta", "module": "module:guard", "purpose": "z"},
    ]}
    (project / "60_data_closure.json").write_text(tool.canonical(closure), encoding="utf-8")
    (project / "60_contract_plan.json").write_text(tool.canonical(plan), encoding="utf-8")
    return project


def _closure(project: Path) -> dict:
    return json.loads((project / "60_data_closure.json").read_text(encoding="utf-8"))


def test_set_replaces_the_value_the_reason_and_adds_the_ref_in_one_canonical_write(tmp_path):
    project = _case(tmp_path)
    before = (project / "60_data_closure.json").read_text()
    assert tool.main([str(project), "property", "build_context", "--set", "result.project_id == project_id",
                      "--reason", "Registry v2: the answer names no project (A5)", "--ref", "decision:A5",
                      "--purpose", "new purpose"]) == 0
    after = (project / "60_data_closure.json").read_text()
    closure = json.loads(after)
    assert closure["sections"]["properties"]["build_context"] == ["result.project_id == project_id"]
    placement = closure["placements"][1]
    assert placement == {"address": "properties.build_context",
                         "reason": "Registry v2: the answer names no project (A5)",
                         "source_refs": ["accepted-spec:x#properties.build_context", "decision:A5"]}
    # only the value, the reason and the new ref changed: nothing reordered, nothing reformatted
    diff = [line for line in difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=0)
            if line[:1] in "+-" and not line.startswith(("+++", "---"))]
    assert sorted(diff) == sorted([
        '-        "result.project_id == validation.project_id"',
        '+        "result.project_id == project_id"',
        '-      "reason": "carried unchanged",',
        '+      "reason": "Registry v2: the answer names no project (A5)",',
        '-        "accepted-spec:x#properties.build_context"',
        '+        "accepted-spec:x#properties.build_context",',
        '+        "decision:A5"',
    ])
    plan = json.loads((project / "60_contract_plan.json").read_text())
    assert plan["functions"][0]["purpose"] == "new purpose"
    assert data_closure.lint(project)["summary"]["errors"] == 0


def test_a_change_without_a_reason_or_for_an_undeclared_function_is_refused(tmp_path, capsys):
    project = _case(tmp_path)
    before = (project / "60_data_closure.json").read_text()
    assert tool.main([str(project), "property", "build_context", "--set", "True", "--ref", "decision:A5"]) == 2
    assert "needs --reason" in capsys.readouterr().err
    assert tool.main([str(project), "determinism", "missing", "--set", "true", "--reason", "r",
                      "--ref", "decision:A1"]) == 2
    assert "is not a function of 60_contract_plan.json" in capsys.readouterr().err
    assert (project / "60_data_closure.json").read_text() == before


def test_a_property_that_does_not_parse_is_refused(tmp_path, capsys):
    project = _case(tmp_path)
    assert tool.main([str(project), "property", "build_context", "--set", "result.project_id ==",
                      "--reason", "r"]) == 2
    assert "does not parse" in capsys.readouterr().err


def test_a_new_value_needs_a_ref_and_gets_its_placement_beside_its_section(tmp_path, capsys):
    project = _case(tmp_path)
    assert tool.main([str(project), "property", "alpha", "--set", "result is not None", "--reason", "r"]) == 2
    assert "give at least one --ref" in capsys.readouterr().err
    assert tool.main([str(project), "property", "alpha", "--set", "result is not None", "--reason", "never None",
                      "--ref", "decision:A3"]) == 0
    closure = _closure(project)
    # properties is sorted: the new key sorts in; its placement follows the last properties placement
    assert list(closure["sections"]["properties"]) == ["alpha", "build_context"]
    assert [p["address"] for p in closure["placements"]] == [
        "determinism.build_context", "properties.build_context", "properties.alpha", "determinism.zeta"]
    # determinism is not sorted in the file: a new flag goes to the end
    assert tool.main([str(project), "determinism", "alpha", "--set", "false", "--reason", "reads the clock (A4)",
                      "--ref", "decision:A4"]) == 0
    assert list(_closure(project)["sections"]["determinism"]) == ["zeta", "build_context", "alpha"]
    assert data_closure.lint(project)["summary"]["errors"] == 0


def test_add_index_and_remove(tmp_path, capsys):
    project = _case(tmp_path)
    assert tool.main([str(project), "property", "build_context", "--add", "result is not None",
                      "--reason", "two invariants"]) == 0
    assert tool.main([str(project), "property", "build_context", "--set", "True", "--reason", "r"]) == 2
    assert "--index" in capsys.readouterr().err
    assert tool.main([str(project), "property", "build_context", "--remove", "--index", "0"]) == 0
    assert _closure(project)["sections"]["properties"]["build_context"] == ["result is not None"]
    assert tool.main([str(project), "property", "build_context", "--remove"]) == 0
    closure = _closure(project)
    assert "build_context" not in closure["sections"]["properties"]
    assert "properties.build_context" not in [p["address"] for p in closure["placements"]]
    assert data_closure.lint(project)["summary"]["errors"] == 0


def test_replace_refs_dry_run_and_no_op(tmp_path, capsys):
    project = _case(tmp_path)
    before = (project / "60_data_closure.json").read_text()
    assert tool.main([str(project), "determinism", "zeta", "--set", "false", "--reason", "reads the store",
                      "--ref", "decision:A9", "--replace-refs", "--dry-run"]) == 0
    assert (project / "60_data_closure.json").read_text() == before
    assert tool.main([str(project), "determinism", "zeta", "--set", "false", "--reason", "reads the store",
                      "--ref", "decision:A9", "--replace-refs"]) == 0
    placement = _closure(project)["placements"][2]
    assert placement["source_refs"] == ["decision:A9"] and _closure(project)["sections"]["determinism"]["zeta"] is False
    capsys.readouterr()
    assert tool.main([str(project), "determinism", "zeta", "--set", "false", "--reason", "reads the store",
                      "--ref", "decision:A9"]) == 2
    assert "nothing to change" in capsys.readouterr().err
    assert tool.main([str(project), "determinism", "zeta", "--set", "maybe", "--reason", "r"]) == 2
