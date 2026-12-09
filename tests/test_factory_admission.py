from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from factory_admission_workbench import check
from questions_workbench import documents as question_documents
from factory_admission_workbench.service import (
    _assembly_check,
    _factory_standard_version_check,
    _review_check,
    _runtime_carrier_check,
    _runtime_persistence_check,
    _target_identity_check,
)


ROOT = Path(__file__).resolve().parents[1]
STANDARD = (ROOT / "skills/spec-authoring/SPEC_STANDARD.md").read_text(encoding="utf-8")
STANDARD_INDEX = (ROOT / "skills/spec-authoring/SPEC_STANDARD_INDEX.md").read_text(encoding="utf-8")
CLEAN_GIT = {
    "commit": "a" * 40,
    "branch": "agent/test",
    "remote": "https://example.test/spec-workbench.git",
    "dirty": False,
}


def test_assembly_check_uses_selected_factory_root(tmp_path: Path, monkeypatch) -> None:
    case = tmp_path / "case"
    case.mkdir()
    factory = tmp_path / "selected-factory"
    captured: dict[str, Path] = {}

    def fake_verify(project: Path, *, factory_root: Path | None = None) -> dict:
        captured["project"] = project
        captured["factory_root"] = factory_root
        return {"ready": True, "summary": {"checks": 13, "ready_checks": 13, "errors": 0, "warnings": 0}}

    monkeypatch.setattr("factory_admission_workbench.service.verify_assembly", fake_verify)

    result = _assembly_check(case, factory)

    assert result.status == "PASS"
    assert captured == {"project": case, "factory_root": factory}


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_json(path: Path, payload: object) -> None:
    _write(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _factory(
    tmp_path: Path, *, valid: bool = True, inspector_valid: bool = True, warnings: int = 0
) -> Path:
    root = tmp_path / "code_factory"
    _write(root / "SPEC_STANDARD.md", STANDARD)
    _write(root / "SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    _write(root / "tools/bootstrap_project.py", "# test fixture\n")
    _write_json(root / "project_index/structure.json", {})
    status = ("WARNINGS_ONLY" if warnings else "PASS") if valid else "FINDINGS_PRESENT"
    errors = 0 if valid else 1
    returncode = (2 if warnings else 0) if valid else 1
    _write(
        root / "tools/validate_spec.py",
        f"""import argparse, hashlib, json
p = argparse.ArgumentParser()
p.add_argument('spec')
p.add_argument('--out', required=True)
p.add_argument('--quiet', action='store_true')
a = p.parse_args()
s = json.load(open(a.spec, encoding='utf-8'))
payload = json.dumps(s, sort_keys=True, ensure_ascii=False).encode()
report = {{
    'status': '{status}',
    'summary': {{'error': {errors}, 'warning': {warnings}}},
    'spec_sha': 'sha256:' + hashlib.sha256(payload).hexdigest(),
    'findings': [] if {str(valid)} else [{{'id': 'SV-TEST', 'severity': 'error'}}],
}}
open(a.out, 'w', encoding='utf-8').write(json.dumps(report))
raise SystemExit({returncode})
""",
    )
    inspector_status = "PASS" if inspector_valid else "FINDINGS_PRESENT"
    inspector_blocks = 0 if inspector_valid else 1
    inspector_returncode = 0 if inspector_valid else 1
    _write(
        root / "tools/run_spec_inspector_preflight.py",
        f"""import argparse, hashlib, json
p = argparse.ArgumentParser()
p.add_argument('--project', required=True)
p.add_argument('--spec', required=True)
p.add_argument('--out', required=True)
a = p.parse_args()
raw = open(a.spec, 'rb').read()
report = {{
    'status': '{inspector_status}',
    'summary': {{'BLOCK': {inspector_blocks}, 'WARN': 0, 'INFO': 0}},
    'spec_sha': 'sha256:' + hashlib.sha256(raw).hexdigest(),
    'findings': [] if {str(inspector_valid)} else [{{
        'id': 'SI-TEST',
        'severity': 'BLOCK',
        'type': 'module_type_surface_incomplete',
    }}],
    'exit_policy': {{'exit_code': {inspector_returncode}}},
}}
open(a.out, 'w', encoding='utf-8').write(json.dumps(report))
raise SystemExit({inspector_returncode})
""",
    )
    return root


def _run(
    tmp_path: Path,
    *,
    valid: bool = True,
    inspector_valid: bool = True,
    update_existing: bool = False,
    warnings: int = 0,
) -> dict:
    workbench = tmp_path / "spec-workbench"
    _write(workbench / "skills/spec-authoring/SPEC_STANDARD.md", STANDARD)
    _write(workbench / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    source = workbench / "accepted/global_spec.json"
    _write_json(source, {"standard_version": 2, "contracts": {}})
    factory = _factory(tmp_path, valid=valid, inspector_valid=inspector_valid, warnings=warnings)
    return check(
        workbench_root=workbench,
        source=source,
        project="demo",
        factory_root=factory,
        update_existing=update_existing,
        source_git=CLEAN_GIT,
    )


def test_explicit_spec_is_ready_when_factory_accepts_it(tmp_path: Path) -> None:
    report = _run(tmp_path)
    assert report["schema_version"] == "spec_workbench_factory_admission.v1"
    assert report["stage"] == "9"
    assert report["status"] == "READY_TO_EXPORT"
    assert report["ready"] is True
    assert report["author_guidance"] == []
    assert report["source"]["standard_version"] == 2
    assert report["admission_target"] == {
        "case": None,
        "case_path": None,
        "factory_project": "demo",
        "factory_project_path": str((tmp_path / "code_factory/projects/demo").resolve()),
    }
    assert report["summary"]["blocks"] == 0
    assert report["codec_coverage"]["status"] == "not_applicable"
    assert report["codec_coverage"]["complete"] is True
    language = next(item for item in report["checks"] if item["id"] == "FA009")
    assert language["status"] == "PASS"
    assert language["evidence"]["standard_version"] == 2
    external = next(item for item in report["checks"] if item["id"] == "FA011")
    assert external["status"] == "NOT_APPLICABLE"


def test_case_target_manifest_pins_factory_project(tmp_path: Path) -> None:
    case_root = tmp_path / "cabinet-backend"
    _write_json(
        case_root / "90_factory_target.json",
        {
            "schema_version": "spec_workbench_factory_target.v1",
            "case": "cabinet-backend",
            "factory_project": "cabinet_backend",
        },
    )

    result = _target_identity_check(case_root, "cabinet_backend")

    assert result.status == "PASS"
    assert result.evidence["declared_factory_project"] == "cabinet_backend"


def test_case_target_manifest_blocks_similar_wrong_project(tmp_path: Path) -> None:
    case_root = tmp_path / "cabinet-backend"
    _write_json(
        case_root / "90_factory_target.json",
        {
            "schema_version": "spec_workbench_factory_target.v1",
            "case": "cabinet-backend",
            "factory_project": "cabinet_backend",
        },
    )

    result = _target_identity_check(case_root, "Cabinet_web")

    assert result.status == "BLOCK"
    assert result.evidence["requested_factory_project"] == "Cabinet_web"
    assert result.evidence["declared_factory_project"] == "cabinet_backend"


def test_case_without_stage81_ledger_is_blocked(tmp_path: Path) -> None:
    result = _review_check(tmp_path / "case")

    assert result.status == "BLOCK"
    assert "implementation readiness is unproven" in result.summary


def test_master_persistence_without_backend_closure_is_blocked(tmp_path: Path) -> None:
    result = _runtime_persistence_check(
        {
            "persistence": {"InvoiceCardV1": {"class": "master"}},
            "rules": {},
        },
        tmp_path / "case",
    )

    assert result.status == "BLOCK"
    assert result.evidence == {
        "persistent_masters": ["InvoiceCardV1"],
        "missing": "rules.persistence_backend",
        "revision_entrypoint": "Stage 8.1 module review",
        "repair_policy": "return each open decision to its earliest owning design state",
    }


def test_master_persistence_with_backend_closure_passes(tmp_path: Path) -> None:
    case_root = tmp_path / "case"
    _write_json(case_root / "70_persistence_closure.json", {"status": "closed"})
    result = _runtime_persistence_check(
        {
            "persistence": {"InvoiceCardV1": {"class": "master"}},
            "rules": {
                "persistence_backend": {
                    "kind": "persistence_backend",
                    "schema_version": 2,
                    "tables": [{"table": "invoice_cards"}],
                    "repositories": [{"repository": "InvoiceRepository"}],
                }
            },
        },
        case_root,
    )

    assert result.status == "PASS"


def test_master_persistence_with_empty_backend_marker_is_blocked(tmp_path: Path) -> None:
    result = _runtime_persistence_check(
        {
            "persistence": {"InvoiceCardV1": {"class": "master"}},
            "rules": {
                "persistence_backend": {
                    "kind": "persistence_backend",
                    "schema_version": 3,
                    "tables": [],
                    "repositories": [],
                }
            },
        },
        tmp_path / "case",
    )

    assert result.status == "BLOCK"
    assert "no concrete table/repository lowering" in result.summary


def test_master_persistence_with_open_authoring_closure_is_blocked(tmp_path: Path) -> None:
    case_root = tmp_path / "case"
    _write_json(case_root / "70_persistence_closure.json", {"status": "open"})
    result = _runtime_persistence_check(
        {
            "persistence": {"CabinetEffect": {"class": "master"}},
            "rules": {
                "persistence_backend": {
                    "kind": "persistence_backend",
                    "schema_version": 3,
                    "tables": [{"table": "cabinet_effects"}],
                    "repositories": [{"repository": "PostgresCabinetUnitOfWork"}],
                }
            },
        },
        case_root,
    )

    assert result.status == "BLOCK"
    assert result.evidence["closure_status"] == "open"


def test_missing_standard_version_blocks_admission_before_handoff(tmp_path: Path) -> None:
    report = _run(tmp_path)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, {"contracts": {}})
    blocked = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=CLEAN_GIT,
    )
    language = next(item for item in blocked["checks"] if item["id"] == "FA009")
    assert blocked["ready"] is False
    assert language["status"] == "BLOCK"
    assert language["evidence"]["findings"][0]["code"] == "missing_standard_version"


def test_factory_validator_findings_block_admission(tmp_path: Path) -> None:
    report = _run(tmp_path, valid=False)
    validation = next(item for item in report["checks"] if item["id"] == "FA005")
    assert report["status"] == "BLOCKED"
    assert validation["status"] == "BLOCK"
    assert validation["evidence"]["findings"] == [
        {"id": "SV-TEST", "severity": "error"}
    ]
    guidance = " ".join(report["author_guidance"])
    assert "exact diagnostic" in guidance and "establish the defect's owner" in guidance
    assert "State 6" in guidance and "dict.items" in guidance


def test_factory_validator_warnings_do_not_block_admission(tmp_path: Path) -> None:
    # validate_spec: status WARNINGS_ONLY, exit 2, no error
    report = _run(tmp_path, warnings=1)
    validation = next(item for item in report["checks"] if item["id"] == "FA005")
    assert validation["status"] == "PASS"
    assert validation["evidence"]["status"] == "WARNINGS_ONLY"
    assert validation["evidence"]["returncode"] == 2


def test_factory_inspector_findings_block_admission(tmp_path: Path) -> None:
    report = _run(tmp_path, inspector_valid=False)
    inspector = next(item for item in report["checks"] if item["id"] == "FA015")
    assert report["status"] == "BLOCKED"
    assert inspector["status"] == "BLOCK"
    assert inspector["evidence"]["summary"]["BLOCK"] == 1
    assert inspector["evidence"]["findings"] == [
        {
            "id": "SI-TEST",
            "severity": "BLOCK",
            "type": "module_type_surface_incomplete",
        }
    ]


def _implementation_spec(*, concrete_methods: bool, obligations: bool = True) -> dict:
    contracts = {
        "WorkerPort.run": "(self, item: str) -> bool",
        "Service.__init__": "(self, worker: WorkerPort) -> None",
        "LocalWorker.__init__": "(self) -> None",
    }
    if concrete_methods:
        contracts["LocalWorker.run"] = "(self, item: str) -> bool"
    spec = {
        "standard_version": 2,
        "contracts": contracts,
        "models": {
            "role": "data",
            "schema_version": 1,
            "WorkerPort": {"kind": "interface"},
        },
        "module_functions": {"workers": ["WorkerPort", "Service", "LocalWorker"]},
    }
    if obligations:
        spec["implementation_obligations"] = {
            "WorkerPort": {
                "disposition": "local",
                "implementations": ["LocalWorker"],
            }
        }
    return spec


def test_missing_interface_implementation_disposition_blocks_admission(tmp_path: Path) -> None:
    report = _run(tmp_path)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, _implementation_spec(concrete_methods=True, obligations=False))
    blocked = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=CLEAN_GIT,
    )
    implementation = next(item for item in blocked["checks"] if item["id"] == "FA010")
    assert blocked["ready"] is False
    assert implementation["status"] == "BLOCK"
    assert implementation["evidence"]["findings"][0]["code"] == "missing_implementation_disposition"


def test_malformed_interface_cells_block_admission(tmp_path: Path) -> None:
    report = _run(tmp_path)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, {"standard_version": 2, "contracts": []})
    blocked = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=CLEAN_GIT,
    )
    implementation = next(item for item in blocked["checks"] if item["id"] == "FA010")
    assert implementation["status"] == "BLOCK"
    assert implementation["evidence"]["findings"] == [
        {"code": "malformed_contracts_or_models"}
    ]


def test_local_implementation_without_port_methods_blocks_admission(tmp_path: Path) -> None:
    report = _run(tmp_path)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, _implementation_spec(concrete_methods=False))
    blocked = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=CLEAN_GIT,
    )
    implementation = next(item for item in blocked["checks"] if item["id"] == "FA010")
    assert implementation["status"] == "BLOCK"
    assert implementation["evidence"]["findings"] == [{
        "code": "missing_concrete_method_contract",
        "interface": "WorkerPort",
        "concrete": "LocalWorker",
        "method": "run",
        "expected_contract": "(self, item: str) -> bool",
    }]


def test_complete_local_implementation_obligation_passes_admission(tmp_path: Path) -> None:
    report = _run(tmp_path)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, _implementation_spec(concrete_methods=True))
    admitted = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=CLEAN_GIT,
    )
    implementation = next(item for item in admitted["checks"] if item["id"] == "FA010")
    assert implementation["status"] == "PASS"
    assert implementation["evidence"]["findings"] == []


def test_existing_different_target_requires_explicit_update(tmp_path: Path) -> None:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    _write_json(
        factory / "projects/demo/specs/base/global_spec.json",
        {"standard_version": 2, "contracts": {"old": "() -> None"}},
    )
    workbench = tmp_path / "spec-workbench"
    blocked = check(
        workbench_root=workbench,
        source=workbench / "accepted/global_spec.json",
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    target = next(item for item in blocked["checks"] if item["id"] == "FA007")
    assert target["status"] == "BLOCK"
    assert target["evidence"]["action"] == "blocked_update"

    admitted = check(
        workbench_root=workbench,
        source=workbench / "accepted/global_spec.json",
        project="demo",
        factory_root=factory,
        update_existing=True,
        source_git=CLEAN_GIT,
    )
    assert admitted["ready"] is True
    target = next(item for item in admitted["checks"] if item["id"] == "FA007")
    assert target["evidence"]["action"] == "update"
    assert target["evidence"]["source_standard_version"] == 2
    assert target["evidence"]["canonical_standard_version"] == 2


def test_formatting_only_target_difference_requires_lineage_acceptance(tmp_path: Path) -> None:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    canonical = factory / "projects/demo/specs/base/global_spec.json"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text(
        json.dumps(json.loads(source.read_text(encoding="utf-8")), separators=(",", ":")),
        encoding="utf-8",
    )
    admitted = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    target = next(item for item in admitted["checks"] if item["id"] == "FA007")
    assert admitted["ready"] is True
    assert target["evidence"]["action"] == "accept_lineage"
    assert target["evidence"]["source_sha256"] != target["evidence"]["canonical_sha256"]
    assert target["evidence"]["source_spec_sha"] == target["evidence"]["canonical_spec_sha"]
    assert target["evidence"]["source_standard_version"] == 2


def test_old_lineage_without_standard_version_is_not_fresh(tmp_path: Path) -> None:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    canonical = factory / "projects/demo/specs/base/global_spec.json"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    lineage_path = factory / "projects/demo/specs/working/spec_editor_manifest.json"
    _write_json(lineage_path, {
        "accepted": True,
        "status": "pass",
        "verdict": "PASS",
        "inputs": {},
        "outputs": {"base_spec_sha256_after": hashlib.sha256(canonical.read_bytes()).hexdigest()},
        "change_summary": {"changed_modules": ["global"]},
    })
    admitted = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    target = next(item for item in admitted["checks"] if item["id"] == "FA007")
    assert target["evidence"]["action"] == "accept_lineage"
    assert target["evidence"]["lineage_fresh"] is False
    assert target["evidence"]["lineage_standard_version"] is None


def test_old_lineage_without_codec_snapshot_is_not_fresh(tmp_path: Path) -> None:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    canonical = factory / "projects/demo/specs/base/global_spec.json"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    lineage_path = factory / "projects/demo/specs/working/spec_editor_manifest.json"
    _write_json(lineage_path, {
        "accepted": True,
        "status": "pass",
        "verdict": "PASS",
        "inputs": {"standard_version": 2},
        "outputs": {"base_spec_sha256_after": hashlib.sha256(canonical.read_bytes()).hexdigest()},
        "change_summary": {"changed_modules": ["global"]},
    })
    admitted = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    target = next(item for item in admitted["checks"] if item["id"] == "FA007")
    assert target["evidence"]["action"] == "accept_lineage"
    assert target["evidence"]["lineage_fresh"] is False
    assert target["evidence"]["source_codec_coverage"] == admitted["codec_coverage"]
    assert target["evidence"]["lineage_codec_coverage"] is None


def test_dirty_source_is_blocked_even_when_explicitly_allowed(tmp_path: Path) -> None:
    report = _run(tmp_path)
    workbench = tmp_path / "spec-workbench"
    dirty = {**CLEAN_GIT, "dirty": True}
    blocked = check(
        workbench_root=workbench,
        source=workbench / "accepted/global_spec.json",
        project="demo",
        factory_root=Path(report["factory_root"]),
        source_git=dirty,
    )
    assert blocked["ready"] is False

    allowed = check(
        workbench_root=workbench,
        source=workbench / "accepted/global_spec.json",
        project="demo",
        factory_root=Path(report["factory_root"]),
        allow_dirty_source=True,
        source_git=dirty,
    )
    # the fence: a dirty source is never admitted, even when asked
    source_check = next(item for item in allowed["checks"] if item["id"] == "FA001")
    assert allowed["ready"] is False
    assert source_check["status"] == "BLOCK"


def test_projection_drift_check_not_applicable_without_case() -> None:
    from factory_admission_workbench.service import _projection_drift_check

    result = _projection_drift_check(None)
    assert result.check_id == "FA016"
    assert result.status == "NOT_APPLICABLE"


def test_projection_drift_blocks_when_out_of_sync(monkeypatch, tmp_path: Path) -> None:
    from factory_admission_workbench import service

    monkeypatch.setattr(
        service,
        "verify_projection",
        lambda project: {
            "ready": True,
            "in_sync": False,
            "summary": {"changes": 1, "blocks": 0},
        },
    )
    result = service._projection_drift_check(tmp_path)
    assert result.check_id == "FA016"
    assert result.status == "BLOCK"
    assert "drifts" in result.summary


def test_projection_drift_blocks_when_sources_not_ready(monkeypatch, tmp_path: Path) -> None:
    from factory_admission_workbench import service

    monkeypatch.setattr(
        service,
        "verify_projection",
        lambda project: {
            "ready": False,
            "in_sync": False,
            "summary": {"changes": 0, "blocks": 2},
        },
    )
    result = service._projection_drift_check(tmp_path)
    assert result.check_id == "FA016"
    assert result.status == "BLOCK"
    assert "not ready" in result.summary


def test_projection_drift_blocks_on_unbuildable_projection(monkeypatch, tmp_path: Path) -> None:
    from factory_admission_workbench import service
    from spec_projection_workbench.model import SpecProjectionError

    def raise_error(project):
        raise SpecProjectionError("missing authoring handoff")

    monkeypatch.setattr(service, "verify_projection", raise_error)
    result = service._projection_drift_check(tmp_path)
    assert result.check_id == "FA016"
    assert result.status == "BLOCK"
    assert "cannot be built" in result.summary


def test_projection_drift_passes_when_in_sync(monkeypatch, tmp_path: Path) -> None:
    from factory_admission_workbench import service

    monkeypatch.setattr(
        service,
        "verify_projection",
        lambda project: {
            "ready": True,
            "in_sync": True,
            "summary": {"changes": 0, "blocks": 0},
        },
    )
    result = service._projection_drift_check(tmp_path)
    assert result.check_id == "FA016"
    assert result.status == "PASS"


def _carrier_spec(*, obligations: dict | None = None, extra_contracts: dict | None = None) -> dict:
    return {
        "models": {
            "Slot": {"identity": "entity", "fields": {"slot_id": "str"}},
            "UnitOfWorkHandle": {"identity": "value", "fields": {"payload": "object"}},
        },
        "contracts": {
            "begin_unit_of_work": "(purpose: str) -> UnitOfWorkHandle",
            "SqliteStoreRepository.__init__": "(self, connection: object) -> None",
            "SqliteStoreRepository.load_slot": "(self, slot_id: str) -> Slot | None",
            **(extra_contracts or {}),
        },
        "rules": {
            "persistence_backend": {
                "repositories": [{"repository": "SqliteStoreRepository"}],
            }
        },
        "implementation_obligations": obligations or {},
    }


def test_opaque_carrier_in_a_signature_blocks_admission_without_any_interface() -> None:
    result = _runtime_carrier_check(_carrier_spec())

    assert result.check_id == "FA017"
    assert result.status == "BLOCK"
    findings = {(item["code"], item.get("model") or item.get("repository")) for item in result.evidence["findings"]}
    assert findings == {
        ("opaque_runtime_carrier", "UnitOfWorkHandle"),
        ("unreachable_repository", "SqliteStoreRepository"),
    }
    carrier = next(item for item in result.evidence["findings"] if item["code"] == "opaque_runtime_carrier")
    assert carrier["used_by"] == ["begin_unit_of_work"]


def test_opaque_model_that_crosses_no_signature_is_not_a_finding() -> None:
    spec = _carrier_spec(
        obligations={"StoreUnitOfWork": {"disposition": "local", "implementations": ["SqliteStoreRepository"]}}
    )
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> StoreUnitOfWork"

    result = _runtime_carrier_check(spec)

    assert result.status == "PASS"
    assert result.evidence["opaque_models"] == ["UnitOfWorkHandle"]
    assert result.evidence["repositories_examined"] == ["SqliteStoreRepository"]


def test_repository_named_by_another_contract_is_reachable() -> None:
    spec = _carrier_spec(extra_contracts={"open_store": "(repository: SqliteStoreRepository) -> None"})
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> None"

    assert _runtime_carrier_check(spec).status == "PASS"


def test_repository_mentioned_only_by_its_own_methods_is_unreachable() -> None:
    spec = _carrier_spec(extra_contracts={"SqliteStoreRepository.clone": "(self) -> SqliteStoreRepository"})
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> None"

    result = _runtime_carrier_check(spec)

    assert result.status == "BLOCK"
    assert [item["code"] for item in result.evidence["findings"]] == ["unreachable_repository"]


def test_external_obligation_does_not_make_a_lowered_repository_reachable() -> None:
    spec = _carrier_spec(
        obligations={"StoreUnitOfWork": {"disposition": "external", "implementations": ["SqliteStoreRepository"]}}
    )
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> None"

    assert _runtime_carrier_check(spec).status == "BLOCK"


@pytest.mark.parametrize("where", ["accessor", "bootstrap_write"])
def test_repository_constructed_by_the_unit_of_work_is_reachable(where: str) -> None:
    spec = _carrier_spec()
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> None"
    backend = {"kind": "sqlite_unit_of_work_backend", "accessors": []}
    row = {"repository": "SqliteStoreRepository"}
    if where == "accessor":
        backend["accessors"].append({"accessor": "store", **row})
    else:
        backend["bootstrap_store"] = {"writes": [{"parameter": "slot", "method": "insert_slot", **row}]}
    spec["rules"]["sqlite_unit_of_work_backend"] = backend

    result = _runtime_carrier_check(spec)

    assert result.status == "PASS"
    assert result.evidence["unit_of_work_repositories"] == ["SqliteStoreRepository"]


def test_unit_of_work_of_another_kind_does_not_make_a_repository_reachable() -> None:
    spec = _carrier_spec()
    spec["contracts"]["begin_unit_of_work"] = "(purpose: str) -> None"
    spec["rules"]["sqlite_unit_of_work_backend"] = {
        "kind": "persistence_backend",
        "accessors": [{"accessor": "store", "repository": "SqliteStoreRepository"}],
    }

    assert _runtime_carrier_check(spec).status == "BLOCK"


def test_runtime_carrier_check_blocks_malformed_spec() -> None:
    assert _runtime_carrier_check({"contracts": [], "models": {}}).status == "BLOCK"


# ── FA020: the target Factory supports the source standard_version (Q9-a) ──

FACTORY_SPEC_VERSION_A = '''"""The one source of the specification standard versions this Factory accepts."""

from __future__ import annotations

SUPPORTED_STANDARD_VERSIONS = frozenset({2, 3})
ORDERED_ENUM_MIN_VERSION = 3
NOTE_ADDRESSES_CLOSED_MIN_VERSION = 3
'''


def _admit(tmp_path: Path, standard_version, *, spec_version: str | None) -> dict:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    if spec_version is not None:
        _write(factory / "tools/spec_version.py", spec_version)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, {"standard_version": standard_version, "contracts": {}})
    return check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )


def _fa(report: dict, check_id: str) -> dict:
    return next(item for item in report["checks"] if item["id"] == check_id)


def test_v2_source_needs_no_factory_version_declaration(tmp_path: Path) -> None:
    report = _admit(tmp_path, 2, spec_version=None)

    assert _fa(report, "FA020")["status"] == "NOT_APPLICABLE"
    assert report["ready"] is True


def test_v3_source_passes_when_the_factory_declares_v3(tmp_path: Path) -> None:
    report = _admit(tmp_path, 3, spec_version=FACTORY_SPEC_VERSION_A)

    fa020 = _fa(report, "FA020")
    assert _fa(report, "FA009")["status"] == "PASS"
    assert fa020["status"] == "PASS"
    assert fa020["evidence"]["factory_supported_standard_versions"] == [2, 3]
    assert report["ready"] is True


def test_v3_source_to_a_factory_before_step_a_is_blocked(tmp_path: Path) -> None:
    # Plan §5.7: v3 specification, Workbench after step B, Factory before step A.
    report = _admit(tmp_path, 3, spec_version=None)

    fa020 = _fa(report, "FA020")
    assert _fa(report, "FA009")["status"] == "PASS"
    assert fa020["status"] == "BLOCK"
    assert "tools/spec_version.py" in fa020["summary"]
    assert report["ready"] is False


def test_v3_source_to_a_factory_declaring_only_v2_is_blocked(tmp_path: Path) -> None:
    report = _admit(tmp_path, 3, spec_version="SUPPORTED_STANDARD_VERSIONS = frozenset({2})\n")

    fa020 = _fa(report, "FA020")
    assert fa020["status"] == "BLOCK"
    assert fa020["evidence"]["factory_supported_standard_versions"] == [2]


@pytest.mark.parametrize("spec_version", [
    "ORDERED_ENUM_MIN_VERSION = 3\n",
    "SUPPORTED_STANDARD_VERSIONS = compute()\n",
    "SUPPORTED_STANDARD_VERSIONS = frozenset({'2', '3'})\n",
    "SUPPORTED_STANDARD_VERSIONS = frozenset({2, 3}\n",
    # literal_eval raises TypeError for an unhashable member
    "SUPPORTED_STANDARD_VERSIONS = {2, (3, [1])}\n",
    "SUPPORTED_STANDARD_VERSIONS = {2, 3, {}}\n",
    "SUPPORTED_STANDARD_VERSIONS = frozenset({2, 3})\nNOTE_ADDRESSES_CLOSED_MIN_VERSION = ORDERED_ENUM_MIN_VERSION\n",
])
def test_v3_source_with_an_unreadable_factory_declaration_is_blocked(
    tmp_path: Path, spec_version: str
) -> None:
    report = _admit(tmp_path, 3, spec_version=spec_version)

    assert _fa(report, "FA020")["status"] == "BLOCK"


@pytest.mark.parametrize("closed", [None, "4", "'3'"])
def test_v3_source_to_a_factory_whose_v3_keeps_v2_note_addresses_is_blocked(
    tmp_path: Path, closed: str | None
) -> None:
    # A Factory between code-factory #86 and #87: v3 supported, note addresses
    # still read by the v2 rule (SPEC_STANDARD §15.3.1).
    spec_version = "SUPPORTED_STANDARD_VERSIONS = frozenset({2, 3})\n"
    if closed is not None:
        spec_version += f"NOTE_ADDRESSES_CLOSED_MIN_VERSION = {closed}\n"
    report = _admit(tmp_path, 3, spec_version=spec_version)

    fa020 = _fa(report, "FA020")
    assert fa020["status"] == "BLOCK"
    assert report["ready"] is False


def test_factory_declaration_is_read_without_running_it(tmp_path: Path) -> None:
    marker = tmp_path / "ran"
    spec_version = (
        f"open({str(marker)!r}, 'w').write('x')\n"
        "SUPPORTED_STANDARD_VERSIONS = frozenset({2, 3})\n"
        "NOTE_ADDRESSES_CLOSED_MIN_VERSION = 3\n"
    )
    report = _admit(tmp_path, 3, spec_version=spec_version)

    assert _fa(report, "FA020")["status"] == "PASS"
    assert not marker.exists()


def test_fa020_reads_the_real_factory_declaration() -> None:
    factory = question_documents.factory_root()
    if factory is None or not (factory / "tools/spec_version.py").is_file():
        pytest.skip("no Factory checkout (SPEC_WORKBENCH_FACTORY_ROOT or sibling code_factory) "
                    "with tools/spec_version.py")

    result = _factory_standard_version_check(factory, 3)

    assert result.status == "PASS"
    assert 3 in result.evidence["factory_supported_standard_versions"]


def _admit_with_lineage(tmp_path: Path, lineage_version: int) -> dict:
    report = _run(tmp_path)
    factory = Path(report["factory_root"])
    _write(factory / "tools/spec_version.py", FACTORY_SPEC_VERSION_A)
    source = tmp_path / "spec-workbench/accepted/global_spec.json"
    _write_json(source, {"standard_version": 3, "contracts": {}})
    canonical = factory / "projects/demo/specs/base/global_spec.json"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    first = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    _write_json(factory / "projects/demo/specs/working/spec_editor_manifest.json", {
        "accepted": True,
        "status": "pass",
        "verdict": "PASS",
        "inputs": {"standard_version": lineage_version, "codec_coverage": first["codec_coverage"]},
        "outputs": {"base_spec_sha256_after": hashlib.sha256(canonical.read_bytes()).hexdigest()},
        "change_summary": {"changed_modules": ["global"]},
    })
    admitted = check(
        workbench_root=tmp_path / "spec-workbench",
        source=source,
        project="demo",
        factory_root=factory,
        source_git=CLEAN_GIT,
    )
    return _fa(admitted, "FA007")["evidence"]


def test_v3_lineage_of_a_v3_specification_is_fresh(tmp_path: Path) -> None:
    evidence = _admit_with_lineage(tmp_path, 3)

    assert evidence["lineage_standard_version"] == 3
    assert evidence["lineage_fresh"] is True
    assert evidence["action"] == "noop"


def test_v2_lineage_of_a_v3_specification_is_not_fresh(tmp_path: Path) -> None:
    # One version on every transition of a lineage: v2 → v3 is a new accepted spec.
    evidence = _admit_with_lineage(tmp_path, 2)

    assert evidence["lineage_standard_version"] == 2
    assert evidence["lineage_fresh"] is False
    assert evidence["action"] == "accept_lineage"


def _standard_pair(tmp_path: Path, *, factory_index: str | None = STANDARD_INDEX) -> tuple[Path, Path]:
    workbench, factory = tmp_path / "wb", tmp_path / "cf"
    _write(workbench / "skills/spec-authoring/SPEC_STANDARD.md", STANDARD)
    _write(workbench / "skills/spec-authoring/SPEC_STANDARD_INDEX.md", STANDARD_INDEX)
    _write(factory / "SPEC_STANDARD.md", STANDARD)
    if factory_index is not None:
        _write(factory / "SPEC_STANDARD_INDEX.md", factory_index)
    return workbench, factory


def test_fa004_passes_when_the_standard_and_its_index_are_byte_identical(tmp_path: Path) -> None:
    from factory_admission_workbench.service import _standard_check

    result = _standard_check(*_standard_pair(tmp_path))
    assert result.status == "PASS"
    assert result.evidence["workbench_index_sha256"] == result.evidence["factory_index_sha256"]


def test_fa004_blocks_when_only_the_index_drifted(tmp_path: Path) -> None:
    from factory_admission_workbench.service import _standard_check

    result = _standard_check(*_standard_pair(tmp_path, factory_index=STANDARD_INDEX + "\n- one more line\n"))
    assert result.status == "BLOCK"
    assert result.summary.startswith("SPEC_STANDARD_INDEX mismatch") and "SPEC_STANDARD mismatch" not in result.summary


def test_fa004_blocks_when_the_index_is_missing_on_one_side(tmp_path: Path) -> None:
    from factory_admission_workbench.service import _standard_check

    result = _standard_check(*_standard_pair(tmp_path, factory_index=None))
    assert result.status == "BLOCK" and result.evidence["missing"][0].endswith("SPEC_STANDARD_INDEX.md")


# ── FA021: declared standard-backend module functions match the Factory emitter ──

SPOOL_EMITTER = '''
REQUIRED_CONTRACTS = {
    "spool_entry_name": "(key: <K>) -> str",
    "spool_attempt_prefix": "(attempt: <A>) -> str",
    "publish_spool_entry": "(base_directory: str, key: <K>, content: bytes) -> str",
    "read_spool_entry": "(base_directory: str, key: <K>, expected_digest: str, expected_size: int) -> bytes",
    "discard_spool_attempt": "(base_directory: str, attempt: <A>) -> int",
    "remove_spool_group": "(base_directory: str, group: str) -> None",
    "remove_spool_temporaries": "(base_directory: str) -> int",
}
OPTIONAL_CONTRACTS = {
    "spool_group_bytes": "(base_directory: str, group: str) -> int",
    "list_spool_groups": "(base_directory: str) -> tuple[str, ...]",
}
'''


def _fa021(tmp_path: Path, rules: dict, emitter: str | None) -> dict:
    from factory_admission_workbench.service import _standard_backend_contracts_check

    factory = tmp_path / "cf"
    if emitter is not None:
        _write(factory / "tools/generate_keyed_file_spool_draft.py", emitter)
    return _standard_backend_contracts_check(factory, {"rules": rules}).to_dict()


def test_fa021_is_not_applicable_without_a_declared_spool(tmp_path: Path) -> None:
    result = _fa021(tmp_path, {"system_clock_backend": {}}, None)
    assert result["id"] == "FA021" and result["status"] == "NOT_APPLICABLE"


def test_fa021_passes_when_the_factory_emitter_owns_the_mirrored_functions(tmp_path: Path) -> None:
    result = _fa021(tmp_path, {"keyed_file_spool_backend": {}}, SPOOL_EMITTER)
    assert result["status"] == "PASS"
    assert result["evidence"]["keyed_file_spool_backend"]["factory_optional"] == [
        "list_spool_groups", "spool_group_bytes",
    ]


@pytest.mark.parametrize("emitter", [
    None,
    SPOOL_EMITTER.replace('"list_spool_groups"', '"list_spool_runs"'),
    SPOOL_EMITTER.replace("REQUIRED_CONTRACTS = {", "REQUIRED_CONTRACTS = dict(_TABLE) or {"),
])
def test_fa021_blocks_a_factory_without_the_same_emitter_tables(tmp_path: Path, emitter) -> None:
    result = _fa021(tmp_path, {"keyed_file_spool_backend": {}}, emitter)
    assert result["status"] == "BLOCK"
    assert "keyed_file_spool" in result["summary"]


def test_fa021_runs_in_every_admission_report(tmp_path: Path) -> None:
    assert _fa(_run(tmp_path), "FA021")["status"] == "NOT_APPLICABLE"


# -- FA022: the imports closure (IMPORTS_WORKBENCH.md §9.4) ----------------------

def _imports_report(ready: bool, codes=(), strict=False):
    return {"summary": {"handoff_ready": ready, "strict_ready": strict},
            "findings": [{"code": code} for code in codes], "code_evidence": {"status": "available"}}


def test_imports_closure_check_not_applicable_without_case(tmp_path) -> None:
    from factory_admission_workbench.service import _imports_closure_check

    result = _imports_closure_check(None, tmp_path)
    assert (result.check_id, result.status) == ("FA022", "NOT_APPLICABLE")


def test_imports_closure_check_blocks_an_open_closure_and_names_its_findings(tmp_path, monkeypatch) -> None:
    from factory_admission_workbench import service
    from imports_workbench import service as imports_closure

    monkeypatch.setattr(imports_closure, "assembly_report", lambda case, root: _imports_report(
        False, ["imports_candidate_undecided", "imports_candidate_undecided", "imports_projection_drift"]))
    result = service._imports_closure_check(tmp_path, tmp_path)

    assert (result.check_id, result.status) == ("FA022", "BLOCK")
    assert result.evidence["codes"] == {"imports_candidate_undecided": 2, "imports_projection_drift": 1}

    monkeypatch.setattr(imports_closure, "assembly_report", lambda case, root: _imports_report(True, strict=True))
    passed = service._imports_closure_check(tmp_path, tmp_path)
    assert passed.status == "PASS" and "strict imports" in passed.summary


def test_imports_closure_check_blocks_an_unreadable_case(tmp_path, monkeypatch) -> None:
    from factory_admission_workbench import service
    from imports_workbench import service as imports_closure
    from imports_workbench.model import ImportsError

    def refuse(case, root):
        raise ImportsError("the projector cannot build the specification")

    monkeypatch.setattr(imports_closure, "assembly_report", refuse)
    assert service._imports_closure_check(tmp_path, tmp_path).status == "BLOCK"


# ── FA023: the record builders module owns exactly the constructions (§6.13) ──

RECORD_EMITTER = '''
RULE_KEY = "record_construction_backend"
EMITTER = "python_record_builders_v1"
'''


def _rc_spec(owned: list[str], extra: dict | None = None) -> dict:
    return {
        "module_functions": {"record_builders": owned, **(extra or {})},
        "rules": {"record_construction_backend": {
            "kind": "record_construction_backend",
            "schema_version": 1,
            "backend": {"emitter": "python_record_builders_v1"},
            "wiring": {"module": "record_builders", "models_module": "core.models"},
            "constructions": {"build_a": {}, "build_b": {}},
        }},
    }


def _fa023(tmp_path: Path, spec: dict, emitter: str | None) -> dict:
    from factory_admission_workbench.service import _record_builders_check

    factory = tmp_path / "cf"
    if emitter is not None:
        _write(factory / "tools/generate_record_construction_draft.py", emitter)
    return _record_builders_check(factory, spec).to_dict()


def test_fa023_is_not_applicable_without_record_construction(tmp_path: Path) -> None:
    result = _fa023(tmp_path, {"rules": {}}, None)
    assert (result["id"], result["status"]) == ("FA023", "NOT_APPLICABLE")


def test_fa023_passes_when_the_builders_module_owns_exactly_the_constructions(tmp_path: Path) -> None:
    result = _fa023(tmp_path, _rc_spec(["build_b", "build_a"]), RECORD_EMITTER)
    assert result["status"] == "PASS"
    assert result["evidence"]["constructions"] == ["build_a", "build_b"]


@pytest.mark.parametrize("spec, emitter", [
    (_rc_spec(["build_a"]), RECORD_EMITTER),
    (_rc_spec(["build_a", "build_b", "helper"]), RECORD_EMITTER),
    (_rc_spec(["build_a", "build_b"], {"other": ["build_a"]}), RECORD_EMITTER),
    (_rc_spec(["build_a", "build_b"]), None),
    (_rc_spec(["build_a", "build_b"]), RECORD_EMITTER.replace("python_record_builders_v1", "python_record_builders_v2")),
])
def test_fa023_blocks_other_ownership_or_a_factory_without_the_emitter(tmp_path: Path, spec, emitter) -> None:
    assert _fa023(tmp_path, spec, emitter)["status"] == "BLOCK"


def test_fa023_runs_in_every_admission_report(tmp_path: Path) -> None:
    assert _fa(_run(tmp_path), "FA023")["status"] == "NOT_APPLICABLE"
