"""Which Factory verification files name what an export changes (tools/verification_impact.py)."""
from __future__ import annotations

import json
from pathlib import Path

import verification_impact as vi


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


PREVIOUS = {
    "contracts": {"list_active_projects": "() -> list[ProjectReference]",
                  "_registry_url": "(path: str) -> str",
                  "Store.get": "(self, key: str) -> Item",
                  "kept": "() -> None"},
    "models": {"ProjectValidationResult": {"fields": {"project_id": "UUID", "status": "str", "exists": "bool"}},
               "RuntimeSettings": {"fields": {"database_url": "str"}},
               "Gone": {"fields": {}},
               "Same": {"fields": {"a": "int"}}},
    "imports": {"internal": {"data_provider": ["REGISTRY_PROJECTS_PATH", "TIMEOUT"]}},
    "rules": {"data_provider_backend": {"constants": {"REGISTRY_PROJECTS_PATH": "/projects", "TIMEOUT": 5}}},
    "config": {"runtime_environment_variables": {"variables": {"DATABASE_URL": {"target": "database_url"},
                                                                "REGISTRY_TOKEN": {"target": "token"}}}},
}
CURRENT = {
    "contracts": {"_registry_url": "() -> str", "Store.get": "(self, key: str, at: int) -> Item",
                  "kept": "() -> None"},
    "models": {"ProjectValidationResult": {"fields": {"exists": "bool", "status": "Status"}},
               "RuntimeSettings": {"fields": {"database_url": "str", "registry_credential": "str"}},
               "Same": {"fields": {"a": "int"}}},
    "imports": {"internal": {"data_provider": ["TIMEOUT"]}},
    "rules": {"data_provider_backend": {"constants": {"TIMEOUT": 10}}},
    "config": {"runtime_environment_variables": {"variables": {"DATABASE_URL": {"target": "database_url"},
                                                                "REGISTRY_CREDENTIAL": {"target": "token"}}}},
}


def test_changed_names_cover_functions_models_constants_and_environment():
    changed = vi.changed_names(PREVIOUS, CURRENT)
    assert changed["names"] == {
        "Gone": "removed model",
        "ProjectValidationResult": "changed model",
        "REGISTRY_CREDENTIAL": "added environment variable",
        "REGISTRY_PROJECTS_PATH": "removed constant",
        "REGISTRY_TOKEN": "removed environment variable",
        "RuntimeSettings": "changed model",
        "TIMEOUT": "changed constant",
        "_registry_url": "changed signature",
        "get": "changed signature",
        "list_active_projects": "removed function",
    }
    # dropped and retyped fields; an added field changes the model, not a field anyone reads
    assert changed["fields"] == {"ProjectValidationResult": ["project_id", "status"]}


def _factory(tmp_path: Path) -> tuple[Path, Path]:
    root = tmp_path / "factory"
    project = root / "projects" / "demo"
    _write(project / "specs/base/global_spec.json", json.dumps(PREVIOUS))
    _write(project / "specs/base/behavior_fixtures.json", '{"stub": "list_active_projects"}')
    _write(root / "verification/configs/demo.yaml", "commands:\n  - verification/demo_check.py\n")
    _write(root / "verification/demo_check.py",
           'import importlib\nimportlib.import_module("demo_cases")\nresult.status == "active"\n')
    _write(root / "verification/demo_cases.py",
           "def case(models):\n    r = models.ProjectValidationResult(project_id=1, exists=True)\n"
           "    return r.project_id\nlist_active_projectsX = 1\n")
    _write(root / "verification/other_check.py", "list_active_projects()\n")
    return root, project


def test_the_files_the_verify_config_reaches_and_what_each_names(tmp_path):
    root, project = _factory(tmp_path)
    report = vi.impact(root, "demo", project, PREVIOUS, CURRENT)
    assert report["status"] == "checked" and report["scanned"] == 3
    by_path = {item["path"]: item["names"] for item in report["files"]}
    # "status" in demo_check is not ProjectValidationResult.status: the file never names the model
    assert "verification/demo_check.py" not in by_path
    # other_check.py is not reached by the config; a longer identifier does not name the function
    assert "verification/other_check.py" not in by_path
    assert by_path["verification/demo_cases.py"] == ["ProjectValidationResult", "ProjectValidationResult.project_id"]
    lines = vi.summary_lines(report)
    assert lines[0].startswith("verification impact: 2 of 3")


def test_without_a_verify_config_only_the_fixtures_are_read_and_it_says_so(tmp_path):
    root, project = _factory(tmp_path)
    (root / "verification/configs/demo.yaml").unlink()
    report = vi.impact(root, "demo", project, PREVIOUS, CURRENT)
    assert [item["path"] for item in report["files"]] == ["projects/demo/specs/base/behavior_fixtures.json"]
    assert report["note"] == "no verify config verification/configs/demo.yaml"


def test_a_first_export_has_nothing_to_compare(tmp_path):
    root, project = _factory(tmp_path)
    report = vi.impact(root, "demo", project, {}, CURRENT)
    assert report["status"] == "not_applicable" and vi.summary_lines(report) == []


def test_no_change_reports_no_files(tmp_path):
    root, project = _factory(tmp_path)
    report = vi.impact(root, "demo", project, PREVIOUS, PREVIOUS)
    assert report["files"] == [] and report["changed"]["names"] == {}
    assert vi.summary_lines(report) == ["verification impact: none of 3 verification files names a changed name"]
