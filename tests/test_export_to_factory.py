from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import export_to_factory


def test_project_paths_resolves_relative_structure_root_from_factory(tmp_path: Path) -> None:
    factory = tmp_path / "relocated-factory"
    structure = {
        "root": ".",
        "projects_dir": "projects",
        "dirs": {"working": "specs/working"},
        "files": {"global_spec": "specs/base/global_spec.json"},
    }

    paths = export_to_factory.project_paths(factory, structure, "demo")

    assert paths["root"] == factory / "projects/demo"
    assert paths["canonical"] == factory / "projects/demo/specs/base/global_spec.json"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_json(path: Path, data: object) -> None:
    _write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


# FA004 compares the standard's quick index too; every fixture carries the real one.
STANDARD_INDEX = (
    Path(export_to_factory.__file__).resolve().parents[1] / "skills/spec-authoring/SPEC_STANDARD_INDEX.md"
).read_text(encoding="utf-8")


def _fake_factory(tmp_path: Path, standard: str) -> Path:
    factory = tmp_path / "code_factory"
    _write(factory / "SPEC_STANDARD.md", standard)
    _write(factory / "SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    _write(factory / "spec_ops_apply.py", '''import hashlib, pathlib, shutil, json
def remove_module_artifacts(*, structure, project, operations, apply):
    root = pathlib.Path(structure['root']) / structure['projects_dir'] / project
    result = {'schema_version': 1, 'required': bool(operations), 'status': 'complete', 'modules': {}}
    for op in operations:
        assert op['op'] == 'remove_module'
        module = op['module']
        records = []
        for rel in [f"specs/draft/spec_{module}", f"specs/local_specs/{module}.json", f"build/{module}.py"]:
            path = root / rel
            existed = path.exists()
            files = sorted(path.rglob('*')) if path.is_dir() else [path]
            hashes = [{'path': str(p.relative_to(path)) if path.is_dir() else p.name,
                       'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'kind': 'file'}
                      for p in files if p.is_file()]
            if apply and existed:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
            records.append({'path': rel, 'existed_before': existed, 'removed': apply and existed,
                            'exists_after': path.exists(), 'file_hashes_before': hashes})
        status = 'incomplete' if any(r['exists_after'] for r in records) else 'complete'
        result['modules'][module] = {'status': status, 'artifact_paths': records}
        if status == 'incomplete': result['status'] = status
    return result
''')
    _write_json(
        factory / "project_index/structure.json",
        {
            "root": str(factory),
            "projects_dir": "projects",
            "dirs": {
                "base": "specs/base",
                "normalized": "specs/normalized",
                "working": "specs/working",
                "local_specs": "specs/local_specs",
                "draft": "specs/draft",
                "build": "build",
            },
            "files": {"global_spec": "specs/base/global_spec.json"},
        },
    )
    _write(
        factory / "tools/validate_spec.py",
        """import argparse, hashlib, json
p = argparse.ArgumentParser()
p.add_argument('spec')
p.add_argument('--out', required=True)
p.add_argument('--quiet', action='store_true')
a = p.parse_args()
s = json.load(open(a.spec, encoding='utf-8'))
payload = json.dumps(s, sort_keys=True, ensure_ascii=False).encode()
r = {'status': 'PASS', 'summary': {'error': 0}, 'spec_sha': 'sha256:' + hashlib.sha256(payload).hexdigest()}
open(a.out, 'w', encoding='utf-8').write(json.dumps(r))
""",
    )
    _write(
        factory / "tools/run_spec_inspector_preflight.py",
        """import argparse, hashlib, json
p = argparse.ArgumentParser()
p.add_argument('--project', required=True)
p.add_argument('--spec', required=True)
p.add_argument('--out', required=True)
a = p.parse_args()
raw = open(a.spec, 'rb').read()
r = {
    'status': 'PASS',
    'summary': {'BLOCK': 0, 'WARN': 0, 'INFO': 0},
    'spec_sha': 'sha256:' + hashlib.sha256(raw).hexdigest(),
    'findings': [],
    'exit_policy': {'exit_code': 0},
}
open(a.out, 'w', encoding='utf-8').write(json.dumps(r))
""",
    )
    _write(
        factory / "tools/bootstrap_project.py",
        """import argparse, json, pathlib, shutil
p = argparse.ArgumentParser()
p.add_argument('--project', required=True)
p.add_argument('--spec', required=True)
p.add_argument('--allow-existing', action='store_true')
p.add_argument('--force-spec', action='store_true')
a = p.parse_args()
root = pathlib.Path.cwd()
s = json.load(open(root / 'project_index/structure.json', encoding='utf-8'))
project = root / s['projects_dir'] / a.project
for rel in s['dirs'].values():
    (project / rel).mkdir(parents=True, exist_ok=True)
shutil.copyfile(a.spec, project / s['files']['global_spec'])
""",
    )
    _write(
        factory / "tools/normalize_spec.py",
        """import json, sys
spec = json.load(open(sys.argv[1], encoding='utf-8'))
spec['modules'] = {name: {} for name in spec.get('module_functions', {})}
open(sys.argv[2], 'w', encoding='utf-8').write(json.dumps(spec))
""",
    )
    _write(
        factory / "tools/build_local_spec.py",
        """import json, pathlib, sys
module, _spec, _call_graph, out_dir = sys.argv[1:5]
local_spec = {'standard_version': 2, 'module_name': module, 'imports': {'internal': {}}}
(pathlib.Path(out_dir) / f'{module}.json').write_text(json.dumps(local_spec), encoding='utf-8')
""",
    )
    _write(
        factory / "tools/project_spec_delta.py",
        """import argparse, json
p = argparse.ArgumentParser()
p.add_argument('--project', required=True)
p.add_argument('--old-spec', required=True)
p.add_argument('--new-spec', required=True)
a = p.parse_args()
old, new = json.load(open(a.old_spec)), json.load(open(a.new_spec))
modules = sorted(m for m in set(old.get('module_functions', {})) | set(new.get('module_functions', {})) if old.get('module_functions', {}).get(m) != new.get('module_functions', {}).get(m))
model_symbols = sorted(name for name in set(old.get('models', {})) | set(new.get('models', {})) if old.get('models', {}).get(name) != new.get('models', {}).get(name))
if model_symbols and 'models' not in modules: modules.append('models')
print(json.dumps({'status': 'pass', 'changed_modules': sorted(modules), 'changed_functions': [], 'changed_notes': [], 'changed_contracts': [], 'changed_addresses': ['models.' + name for name in model_symbols], 'changed_symbols_by_module': {'models': model_symbols} if model_symbols else {}, 'unresolved_addresses': [], 'removed_modules': []}))
""",
    )
    return factory


def test_change_scope_uses_factory_delta_and_keeps_model_symbols_narrow(tmp_path: Path) -> None:
    factory = _fake_factory(tmp_path, "standard")
    old_path = factory / "projects/demo/specs/base/global_spec.json"
    new_path = tmp_path / "new.json"
    old = {
        "module_functions": {"models": ["Invoice"], "billing": ["total"]},
        "models": {"Invoice": {"identity": "entity"}},
    }
    new = {
        "module_functions": {"models": ["Invoice", "RuntimeSettings"], "billing": ["total"]},
        "models": {
            "Invoice": {"identity": "entity"},
            "RuntimeSettings": {"identity": "value"},
        },
    }
    _write_json(old_path, old)
    _write_json(new_path, new)

    scope = export_to_factory.project_change_scope(
        delta_tool=factory / "tools/project_spec_delta.py",
        project="demo",
        previous=old_path,
        source=new_path,
    )

    assert scope["changed_modules"] == ["models"]
    assert scope["changed_addresses"] == ["models.RuntimeSettings"]
    assert scope["changed_symbols_by_module"] == {"models": ["RuntimeSettings"]}
    assert scope["projection"] == "factory_spec_delta"


def test_carry_unions_pending_manifest_scope(tmp_path: Path) -> None:
    working = tmp_path / "working"
    working.mkdir()
    _write_json(working / "spec_editor_manifest.json", {
        "accepted": True,
        "status": "pass",
        "outputs": {"base_spec_sha256_after": "a" * 64},
        "change_summary": {
            "changed_modules": ["principal_lifecycle"],
            "changed_addresses": ["models.PrincipalKind"],
            "changed_symbols_by_module": {"models": ["PrincipalKind"]},
            "retired_unconsumed_addresses": ["rules.legacy.version"],
        },
    })
    scope = {
        "changed_modules": ["invoice_validation"],
        "changed_addresses": ["rules.data_provider_backend"],
        "changed_symbols_by_module": {"models": ["EffectStatus"]},
    }

    carried = export_to_factory.carry_pending_scope(scope, working, "a" * 64)
    assert carried["changed_modules"] == ["invoice_validation", "principal_lifecycle"]
    assert carried["changed_symbols_by_module"]["models"] == ["EffectStatus", "PrincipalKind"]
    assert carried["retired_unconsumed_addresses"] == ["rules.legacy.version"]

    # a passing route for the previous spec ends the carry
    _write_json(working / "route_b_run_manifest.json", {
        "status": "pass", "accepted_spec_sha256": "a" * 64,
    })
    uncarried = export_to_factory.carry_pending_scope(scope, working, "a" * 64)
    assert uncarried["changed_modules"] == ["invoice_validation"]

    # a broken lineage never carries
    assert export_to_factory.carry_pending_scope(scope, working, "b" * 64)[
        "changed_modules"
    ] == ["invoice_validation"]


def test_lineage_manifest_carries_address_classification(tmp_path: Path) -> None:
    base_spec_path = tmp_path / "global_spec.json"
    _write_json(base_spec_path, {"standard_version": 2})

    manifest = export_to_factory.stage9_lineage_manifest(
        project="demo",
        source_sha="s" * 64,
        source_commit="c" * 40,
        standard_version=2,
        codec_coverage={},
        started_at="2026-08-31T00:00:00Z",
        base_spec_path=base_spec_path,
        base_spec_sha_before="b" * 64,
        base_spec_sha_after="a" * 64,
        admission_path=tmp_path / "admission.json",
        validation_path=tmp_path / "validation.json",
        handoff_path=tmp_path / "handoff.json",
        change_scope={
            "changed_modules": ["provider"],
            "changed_addresses": ["rules.legacy_catalogue.version"],
            "unresolved_addresses": [],
            "retired_unconsumed_addresses": ["rules.legacy_catalogue.version"],
            "projection": "factory_spec_delta",
        },
    )

    summary = manifest["change_summary"]
    assert summary["unresolved_addresses"] == []
    assert summary["retired_unconsumed_addresses"] == ["rules.legacy_catalogue.version"]


def _clean_git_metadata(root: Path) -> dict[str, object]:
    return {
        "commit": "a" * 40,
        "branch": "agent/test",
        "remote": "https://example.test/repo.git",
        "dirty": False,
    }


def test_export_creates_canonical_spec_and_bound_handoff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_workbench_root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (real_workbench_root / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
    workbench_root = tmp_path / "spec-workbench"
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD.md", standard)
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    factory = _fake_factory(tmp_path, standard)
    source = workbench_root / "examples/demo/global_spec.json"
    spec = {
        "standard_version": 2,
        "contracts": {"main": "() -> None"},
        "module_functions": {"app": ["main"]},
        "imports": {"stdlib": [], "third_party": [], "internal": {}},
        "module_order": ["app"],
    }
    _write_json(source, spec)
    monkeypatch.setattr(export_to_factory, "__file__", str(workbench_root / "tools/export_to_factory.py"))
    monkeypatch.setattr(export_to_factory, "git_metadata", _clean_git_metadata)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_to_factory.py",
            "--spec",
            str(source),
            "--project",
            "demo",
            "--factory-root",
            str(factory),
        ],
    )

    assert export_to_factory.main() == 0
    canonical = factory / "projects/demo/specs/base/global_spec.json"
    manifest_path = factory / "projects/demo/specs/working/spec_workbench_handoff.json"
    admission_path = factory / "projects/demo/specs/working/spec_workbench_factory_admission.json"
    lineage_path = factory / "projects/demo/specs/working/spec_editor_manifest.json"
    assert json.loads(canonical.read_text(encoding="utf-8")) == spec
    admission = json.loads(admission_path.read_text(encoding="utf-8"))
    codec_coverage = admission["codec_coverage"]
    assert codec_coverage["status"] == "not_applicable"
    assert codec_coverage["complete"] is True
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == "spec_workbench_handoff.v1"
    assert manifest["source"]["spec_sha256"] == export_to_factory.sha256_file(canonical)
    assert manifest["source"]["standard_version"] == 2
    assert manifest["factory"]["standard_version"] == 2
    assert manifest["factory"]["validation_status"] == "PASS"
    assert manifest["codec_coverage"] == codec_coverage
    lineage = json.loads(lineage_path.read_text(encoding="utf-8"))
    assert lineage["accepted"] is True
    assert lineage["status"] == "pass"
    assert lineage["verdict"] == "PASS"
    assert lineage["producer"]["route"] == "spec_workbench_stage9"
    assert lineage["inputs"]["standard_version"] == 2
    assert lineage["inputs"]["codec_coverage"] == codec_coverage
    assert lineage["change_summary"]["changed_modules"] == ["global"]
    assert lineage["outputs"]["base_spec_sha256_after"] == export_to_factory.sha256_file(canonical)
    # The acceptance travels with the spec: tracked copies, free of this
    # machine's checkout roots, beside the canonical spec.
    accepted = factory / "projects/demo/specs/accepted"
    assert sorted(path.name for path in accepted.iterdir()) == sorted([
        "spec_editor_manifest.json",
        "spec_workbench_handoff.json",
        "spec_workbench_validation.json",
        "spec_workbench_factory_admission.json",
    ])
    for path in accepted.iterdir():
        text = path.read_text(encoding="utf-8")
        assert str(factory.resolve()) not in text and str(workbench_root.resolve()) not in text, path.name
    tracked = json.loads((accepted / "spec_editor_manifest.json").read_text(encoding="utf-8"))
    assert tracked["accepted"] is True and tracked["verdict"] == "PASS"
    assert tracked["outputs"]["base_spec_sha256_after"] == export_to_factory.sha256_file(canonical)
    assert tracked["inputs"]["base_spec_path"] == "projects/demo/specs/base/global_spec.json"


def test_export_blocks_when_authored_notes_are_missing_from_canonical_spec(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_workbench_root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (real_workbench_root / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
    workbench_root = tmp_path / "spec-workbench"
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD.md", standard)
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    factory = _fake_factory(tmp_path, standard)
    case_root = workbench_root / "examples/cabinet-web-backend"
    source = case_root / "global_spec.json"
    _write(case_root / "80_notes.md", "find_invoice_duplicates: [BEHAVIOR] MUST apply = rules.invoice_duplicate_matching.\n")
    _write_json(
        source,
        {
            "standard_version": 2,
            "contracts": {"find_invoice_duplicates": "() -> None"},
            "module_functions": {"invoice_workspace": ["find_invoice_duplicates"]},
            "notes": ["find_invoice_duplicates: [BEHAVIOR] MUST compare legacy signals."],
        },
    )
    monkeypatch.setattr(export_to_factory, "__file__", str(workbench_root / "tools/export_to_factory.py"))
    monkeypatch.setattr(
        export_to_factory.notes_propagation,
        "propagate",
        lambda *args, **kwargs: {
            "ready": False,
            "findings": [{"severity": "block", "message": "canonical note is missing"}],
        },
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_to_factory.py",
            "--case",
            "cabinet-web-backend",
            "--project",
            "demo",
            "--factory-root",
            str(factory),
        ],
    )

    with pytest.raises(SystemExit, match="note propagation blocked export"):
        export_to_factory.main()


def test_export_blocks_standard_drift_before_project_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_workbench_root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (real_workbench_root / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
    workbench_root = tmp_path / "spec-workbench"
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD.md", standard)
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    factory = _fake_factory(tmp_path, "# incompatible standard\n")
    source = workbench_root / "examples/demo/global_spec.json"
    _write_json(source, {"standard_version": 2})
    monkeypatch.setattr(export_to_factory, "__file__", str(workbench_root / "tools/export_to_factory.py"))
    monkeypatch.setattr(export_to_factory, "git_metadata", _clean_git_metadata)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_to_factory.py",
            "--spec",
            str(source),
            "--project",
            "demo",
            "--factory-root",
            str(factory),
        ],
    )

    with pytest.raises(SystemExit, match="SPEC_STANDARD mismatch"):
        export_to_factory.main()
    assert not (factory / "projects/demo").exists()


def test_export_blocks_note_drift_before_factory_admission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_workbench_root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (real_workbench_root / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
    workbench_root = tmp_path / "spec-workbench"
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD.md", standard)
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    factory = _fake_factory(tmp_path, standard)
    case_root = workbench_root / "examples/cabinet-web-backend"
    source = case_root / "global_spec.json"
    _write(case_root / "80_notes.md", "find_invoice_duplicates: [BEHAVIOR] MUST apply = rules.invoice_duplicate_matching.\n")
    _write_json(source, {"standard_version": 2, "notes": ["find_invoice_duplicates: [BEHAVIOR] legacy"]})
    monkeypatch.setattr(export_to_factory, "__file__", str(workbench_root / "tools/export_to_factory.py"))
    monkeypatch.setattr(
        export_to_factory.notes_propagation,
        "propagate",
        lambda *args, **kwargs: {
            "ready": False,
            "findings": [{"severity": "block", "message": "canonical note is missing"}],
        },
    )
    monkeypatch.setattr(sys, "argv", [
        "export_to_factory.py", "--case", "cabinet-web-backend", "--project", "demo",
        "--factory-root", str(factory),
    ])

    with pytest.raises(SystemExit, match="note propagation blocked export"):
        export_to_factory.main()


def test_an_uncarried_project_owes_its_whole_surface(tmp_path: Path) -> None:
    factory = tmp_path / "code_factory"
    working = factory / "projects/demo/specs/working"
    working.mkdir(parents=True)
    scope = {"changed_modules": ["functions"], "projection": "factory_spec_delta"}
    assert not export_to_factory.project_ever_carried(factory, "demo", working)
    owed = export_to_factory.owe_global_until_carried(scope, False)
    assert owed["changed_modules"] == ["global"] and owed["projection"] == "uncarried_project_global"

    # a verification run whose OTK audit is ok counts as carried
    audit = factory / "verification_runs/demo/20261010_000000/artifacts/control_audit.json"
    _write_json(audit, {"audit_status": "blocked"})
    assert not export_to_factory.project_ever_carried(factory, "demo", working)
    _write_json(audit, {"audit_status": "ok"})
    assert export_to_factory.project_ever_carried(factory, "demo", working)
    assert export_to_factory.owe_global_until_carried(scope, True) == scope

    # so does a passing Route B run manifest
    audit.unlink()
    _write_json(working / "route_b_run_manifest.json", {"status": "pass"})
    assert export_to_factory.project_ever_carried(factory, "demo", working)


def test_export_blocks_index_drift_before_project_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_workbench_root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (real_workbench_root / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
    workbench_root = tmp_path / "spec-workbench"
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD.md", standard)
    _write(workbench_root / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX + "\n- drifted\n")
    factory = _fake_factory(tmp_path, standard)
    source = workbench_root / "examples/demo/global_spec.json"
    _write_json(source, {"standard_version": 2})
    monkeypatch.setattr(export_to_factory, "__file__", str(workbench_root / "tools/export_to_factory.py"))
    monkeypatch.setattr(export_to_factory, "git_metadata", _clean_git_metadata)
    monkeypatch.setattr(sys, "argv", ["export_to_factory.py", "--spec", str(source), "--project", "demo",
                                      "--factory-root", str(factory)])
    # FA004 already blocks this in admission; drop it to reach the export's own check
    admission = export_to_factory.check_factory_admission

    def without_fa004(**kwargs):
        report = admission(**kwargs)
        report["checks"] = [item for item in report["checks"] if item["id"] != "FA004"]
        report["ready"] = all(item["status"] != "BLOCK" for item in report["checks"])
        return report

    monkeypatch.setattr(export_to_factory, "check_factory_admission", without_fa004)

    with pytest.raises(SystemExit, match=r"^SPEC_STANDARD_INDEX mismatch: update or pin"):
        export_to_factory.main()
    assert not (factory / "projects/demo").exists()


def _replacement(tmp_path, monkeypatch):
    root = Path(export_to_factory.__file__).resolve().parents[1]
    standard = (root / 'skills/spec-authoring/SPEC_STANDARD.md').read_text()
    workbench = tmp_path / 'spec-workbench'
    _write(workbench / 'skills/spec-authoring/SPEC_STANDARD.md', standard)
    _write(workbench / 'skills/spec-authoring/SPEC_STANDARD_INDEX.md', STANDARD_INDEX)
    factory = _fake_factory(tmp_path, standard)
    source = workbench / 'accepted/global_spec.json'
    spec = {'standard_version': 2, 'contracts': {'main': '() -> None'},
            'module_functions': {'app': ['main']},
            'imports': {'stdlib': [], 'third_party': [], 'internal': {}}, 'module_order': ['app']}
    _write_json(source, spec)
    project = factory / 'projects/demo'
    _write_json(project / 'specs/base/global_spec.json', {
        **spec, 'module_functions': {'app': ['main'], 'retired': ['old']},
    })
    for rel in ['specs/draft/spec_retired/draft.py', 'specs/local_specs/retired.json', 'build/retired.py',
                'build/app.py', 'application/retired.py']:
        _write(project / rel, 'original artifact')
    monkeypatch.setattr(export_to_factory, '__file__', str(workbench / 'tools/export_to_factory.py'))
    monkeypatch.setattr(export_to_factory, 'git_metadata', _clean_git_metadata)
    monkeypatch.setattr(sys, 'argv', ['export_to_factory.py', '--spec', str(source), '--project', 'demo',
                                    '--factory-root', str(factory), '--update-existing'])
    return factory, project, source


def test_export_derives_removals_and_records_factory_cleanup(tmp_path, monkeypatch):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    # Fixture's delta projector deliberately returns removed_modules=[] (G02).
    assert export_to_factory.main() == 0
    lineage = json.loads((project / 'specs/working/spec_editor_manifest.json').read_text())
    summary = lineage['change_summary']
    assert summary['removed_modules'] == ['retired']
    cleanup = summary['artifact_cleanup']
    assert cleanup['required'] is True and cleanup['status'] == 'complete'
    records = cleanup['modules']['retired']['artifact_paths']
    assert len(records) == 3 and all(r['removed'] and not r['exists_after'] for r in records)
    assert all(r['file_hashes_before'][0]['sha256'] for r in records)
    assert not (project / 'build/retired.py').exists()
    assert (project / 'build/app.py').read_text() == 'original artifact'
    assert (project / 'application/retired.py').read_text() == 'original artifact'
    tracked = json.loads((project / 'specs/accepted/spec_editor_manifest.json').read_text())
    assert tracked['change_summary'] == summary
    # A second export carries the removal debt but does not require existing files.
    assert export_to_factory.main() == 0
    second = json.loads((project / 'specs/working/spec_editor_manifest.json').read_text())
    assert second['change_summary']['removed_modules'] == ['retired']
    assert second['change_summary']['artifact_cleanup']['status'] == 'complete'


def test_export_check_only_previews_cleanup_without_mutation(tmp_path, monkeypatch, capsys):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    before = {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()}
    monkeypatch.setattr(sys, 'argv', [*sys.argv, '--check'])
    assert export_to_factory.main() == 0
    report = json.loads(capsys.readouterr().out)
    scope = report['projected_change_scope']
    assert scope['removed_modules'] == ['retired']
    assert scope['artifact_cleanup']['status'] == 'incomplete'
    assert {p.relative_to(project): p.read_bytes() for p in project.rglob('*') if p.is_file()} == before


def test_export_does_not_cleanup_a_reintroduced_module(tmp_path, monkeypatch):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    spec = json.loads(source.read_text())
    _write_json(project / 'specs/base/global_spec.json', spec)
    _write_json(project / 'specs/working/spec_editor_manifest.json', {
        'accepted': True, 'status': 'pass',
        'outputs': {'base_spec_sha256_after': export_to_factory.sha256_file(project / 'specs/base/global_spec.json')},
        'change_summary': {'removed_modules': ['app'], 'changed_modules': ['app']},
    })
    assert export_to_factory.main() == 0
    summary = json.loads((project / 'specs/working/spec_editor_manifest.json').read_text())['change_summary']
    assert summary['removed_modules'] == []
    assert summary['artifact_cleanup']['status'] == 'not_applicable'
    assert (project / 'build/app.py').is_file()


@pytest.mark.parametrize('helper', [None, 'invalid', 'incomplete'])
def test_export_refuses_missing_invalid_or_incomplete_cleanup(tmp_path, monkeypatch, helper):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    path = factory / 'spec_ops_apply.py'
    if helper is None:
        path.unlink()
    elif helper == 'invalid':
        path.write_text('def remove_module_artifacts(**kwargs): return []')
    else:
        path.write_text(path.read_text().replace('if apply and existed:', 'if False and existed:'))
    with pytest.raises(SystemExit, match='cleanup'):
        export_to_factory.main()
    assert not (project / 'specs/accepted/spec_editor_manifest.json').exists()
    assert not (project / 'specs/working/spec_editor_manifest.json').exists()


def test_lineage_refuses_a_removal_without_cleanup_evidence(tmp_path):
    base = tmp_path / 'global_spec.json'
    _write_json(base, {'standard_version': 2})
    with pytest.raises(SystemExit, match='artifact cleanup'):
        export_to_factory.stage9_lineage_manifest(
            project='demo', source_sha='s' * 64, source_commit=None, standard_version=2,
            codec_coverage={}, started_at='now', base_spec_path=base,
            base_spec_sha_before='b' * 64, base_spec_sha_after='a' * 64,
            admission_path=tmp_path / 'admission.json', validation_path=tmp_path / 'validation.json',
            handoff_path=tmp_path / 'handoff.json', change_scope={'removed_modules': ['retired']},
        )


def test_export_check_lists_verification_files_naming_what_it_changes(tmp_path, monkeypatch, capsys):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    previous = json.loads((project / 'specs/base/global_spec.json').read_text())
    previous['contracts']['old'] = '() -> None'
    _write_json(project / 'specs/base/global_spec.json', previous)
    _write(factory / 'verification/configs/demo.yaml', 'commands:\n  - verification/demo_check.py\n')
    _write(factory / 'verification/demo_check.py', 'import demo_support\n')
    _write(factory / 'verification/demo_support.py', 'from app import old\nold()\n')
    _write(factory / 'verification/unrelated_check.py', 'old = 1\n')
    monkeypatch.setattr(sys, 'argv', [*sys.argv, '--check'])
    assert export_to_factory.main() == 0
    captured = capsys.readouterr()
    impact = json.loads(captured.out)['verification_impact']
    assert impact['changed']['names'] == {'old': 'removed function'}
    # the config's check and the support module it imports; a file the config never reaches is not read
    assert impact['files'] == [{'path': 'verification/demo_support.py', 'names': ['old']}]
    assert 'verification/demo_support.py: old' in captured.err


def _git(root: Path, *args: str) -> str:
    return subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


def _factory_under_git(tmp_path: Path, factory: Path) -> None:
    """The fake factory as a clone of an origin, with a dirty main working tree.

    Its structure root is ".", as in the real Factory: a worktree is another root."""
    structure_path = factory / 'project_index/structure.json'
    _write_json(structure_path, {**json.loads(structure_path.read_text()), 'root': '.'})
    origin = tmp_path / 'origin.git'
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(origin)], check=True)
    for args in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@example.invalid'],
                 ['config', 'user.name', 't'], ['add', '-A'], ['commit', '-q', '-m', 'factory'],
                 ['remote', 'add', 'origin', str(origin)], ['push', '-q', 'origin', 'main']):
        _git(factory, *args)
    _write(factory / 'leftover_of_a_failed_deploy.py', 'dirty')


def test_fresh_worktree_check_leaves_nothing_behind(tmp_path, monkeypatch, capsys):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    _factory_under_git(tmp_path, factory)
    monkeypatch.setattr(sys, 'argv', [*sys.argv, '--check', '--fresh-worktree'])
    assert export_to_factory.main() == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)['ready'] is True
    assert 'removed the fresh Factory worktree' in captured.err
    assert not (tmp_path / 'code_factory_worktrees').exists()
    assert _git(factory, 'branch', '--list', 'agent/demo-export-*') == ''


def test_fresh_worktree_export_lands_in_the_worktree_not_the_dirty_checkout(tmp_path, monkeypatch, capsys):
    factory, project, source = _replacement(tmp_path, monkeypatch)
    _factory_under_git(tmp_path, factory)
    before = (project / 'specs/base/global_spec.json').read_bytes()
    monkeypatch.setattr(sys, 'argv', [*sys.argv, '--fresh-worktree'])
    assert export_to_factory.main() == 0
    out = capsys.readouterr().out
    trees = list((tmp_path / 'code_factory_worktrees').iterdir())
    assert len(trees) == 1 and trees[0].name.startswith('demo-export-')
    exported = trees[0] / 'projects/demo'
    assert json.loads((exported / 'specs/base/global_spec.json').read_text()) == json.loads(source.read_text())
    assert (exported / 'specs/accepted/spec_workbench_handoff.json').is_file()
    assert (project / 'specs/base/global_spec.json').read_bytes() == before   # the main checkout is untouched
    assert f'git -C {trees[0]} push -u origin agent/demo-export-' in out
