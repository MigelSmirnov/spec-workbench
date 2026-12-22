from __future__ import annotations

from pathlib import Path

from module_review_workbench import build_slice, list_modules, review
from module_review_workbench.model import ModuleReviewError

ROOT = Path(__file__).resolve().parents[1]
CABINET = ROOT / "examples" / "cabinet-backend"

def test_lists_final_assembled_modules() -> None:
    report = list_modules(CABINET)
    assert report["schema_version"] == "spec_workbench_module_review_modules.v1"
    assert report["modules"] == [
        "models", "credential_security", "access_control_persistence", "access_control",
        "durable_archive_persistence", "source_byte_store", "durable_archive",
        "registry_context_persistence",
        "registry_context",
        "holded_transport", "holded_gateway_persistence", "holded_gateway", "synchronization_persistence",
        "synchronization", "catalogue_publication_persistence", "catalogue_publication", "plan_actual_persistence", "plan_actual",
        "holded_publication_persistence", "holded_publication",
        "api_irregular", "api", "bootstrap",
    ]

def test_durable_archive_slice_connects_business_and_lowered_spec() -> None:
    packet = build_slice(CABINET, "durable_archive")
    assert packet["schema_version"] == "spec_workbench_module_review_slice.v1"
    assert packet["accepted_evidence"]["decisions"]
    assert packet["accepted_evidence"]["flows"]
    assert packet["accepted_evidence"]["public_operations"]
    assert "accept_transfer_manifest" in packet["lowered_specification"]["contracts"]
    assert "InvoiceTransferManifest" in packet["lowered_specification"]["models"]
    assert set(packet["lowered_specification"]["persistence"]) == {
        "StoredInvoiceCard", "StoredInvoiceCardRevision", "InvoiceCardValidationRecord",
        "DuplicateCandidateReview", "SourceBinary", "SourceBinaryReplica",
        "InvoiceTransferManifest", "InvoiceImport", "ImportQuarantine",
        "InvoiceTransferReceipt", "IncompleteSourceAcceptance", "SourceLossDecision",
        "ArchiveBytePublication",
    }
    assert packet["generation_constraints"]["note_count"] >= 10

def test_review_uses_all_assembled_notes() -> None:
    report = review(CABINET, "durable_archive")
    assert report["schema_version"] == "spec_workbench_module_review.v1"
    assert report["summary"]["contracts"] >= 7
    assert report["summary"]["assembled_notes"] > 0
    assert report["summary"]["blocks"] == 0
    assert report["semantic_review_required"] is True

def test_transport_module_without_state3_owner_still_slices() -> None:
    packet = build_slice(CABINET, "api")
    assert packet["accepted_evidence"]["responsibility"] is None
    assert packet["lowered_specification"]["routes"]

def test_router_non_emitted_resolver_is_owned_by_irregular_companion() -> None:
    api = build_slice(CABINET, "api")["lowered_specification"]
    irregular = build_slice(CABINET, "api_irregular")["lowered_specification"]
    assert "resolve_local_principal" not in api["contracts"]
    assert "resolve_local_principal" in irregular["contracts"]
    assert api["dependencies"]["api_irregular"] == [
        "attach_local_source_handler", "resolve_local_principal",
    ]

def test_dependency_contracts_and_concrete_adapters_expand_import_context() -> None:
    packet = build_slice(CABINET, "holded_publication")
    lowered = packet["lowered_specification"]
    assert {
        "create_holded_purchase", "get_archived_invoice", "lookup_holded_purchase",
        "HoldedGatewayService.__init__",
        "HoldedGatewayService.create_holded_purchase",
        "HoldedGatewayService.lookup_holded_purchase",
    } <= set(lowered["dependency_contracts"])
    assert {
        "HoldedPublicationAttempt", "HoldedPurchaseAttemptPayload",
        "HoldedPurchaseLookupEvidence", "StoredInvoiceCardRevision",
        "HoldedPublicationRepository",
    } <= set(lowered["models"])
    assert lowered["dependencies"]["models"] == [
        "HoldedPublication", "AuthorizationDecision",
        "HoldedPublicationAttempt", "HoldedPurchaseAttemptPayload",
        "HoldedPurchaseLookupEvidence", "StoredInvoiceCardRevision",
        "HoldedPublicationRepository", "InvoiceCardV1", "InvoiceCardLine",
        "InvoiceCardParty", "InvoiceCardObjectBlock", "InvoiceCardTotals",
        "HoldedLookupOutcome", "SourceStatus", "HoldedAttemptOutcome", "HoldedPublicationStatus",
        "AuthorizationReasonCode", "InvoiceCardStatus", "SourceCompleteness", "HoldedPublicationOutcomeCode",
    ]

def test_models_slice_includes_owned_declarations_and_state1_evidence() -> None:
    packet = build_slice(CABINET, "models")
    lowered_models = set(packet["lowered_specification"]["models"])
    state1_models = {
        model["name"] for model in packet["accepted_evidence"]["state1_models"]
    }
    interface_declarations = {
        "AccessControlBackend", "AccessControlRepository", "ArchiveUnitOfWork", "HoldedAttemptRepository",
        "HoldedHttpClient", "HoldedPublicationRepository",
        "PlanActualRepository", "RegistryContextRepository",
        "SourceByteStore",
        "CataloguePublicationRepository", "SynchronizationRepository", "VpsSynchronizationTransport",
    }
    assert state1_models <= lowered_models
    assert lowered_models == state1_models | interface_declarations
    assert {
        "HoldedPublication", "ArchiveBytePublication",
        "HoldedRemotePurchaseDocument", "VpsInvoiceTransferPackage",
        "VpsConnectionObservation",
    } <= lowered_models

def test_unknown_assembled_module_fails_closed() -> None:
    try:
        build_slice(CABINET, "invented")
    except ModuleReviewError as error:
        assert str(error) == "Unknown assembled module: invented"
    else:
        raise AssertionError("Unknown module must fail closed.")


# Stage 8.1 ledger refresh (`design_module_review.py refresh <case> [--check]`).

import json
import shutil

import pytest

import design_module_review
from module_review_workbench import ledger as review_ledger
from module_review_workbench import slice_sha256


def _stub_case(tmp_path, monkeypatch, *, blocks=None, modules=("alpha", "beta")):
    """A case whose packets are ``{"module": m, "v": version[m]}`` and whose ledger is current."""
    version = {name: 1 for name in modules}
    blocks = blocks if blocks is not None else {}
    monkeypatch.setattr(review_ledger, "build_slice",
                        lambda project, module: {"module": module, "v": version[module]})
    monkeypatch.setattr(review_ledger, "list_modules",
                        lambda project: {"modules": list(modules)})
    reviewed: list[str] = []

    def fake_review(project, module):
        reviewed.append(module)
        count = blocks.get(module, 0)
        return {"summary": {"contracts": 3, "assembled_notes": 2 + version[module], "blocks": count},
                "findings": [{"severity": "block", "code": "callable_without_assembled_note",
                              "scope": f"{module}_fn"}] * count}

    monkeypatch.setattr(review_ledger, "review", fake_review)
    ledger = {
        "schema_version": "spec_workbench_stage_8_1_review_status.v1",
        "status": "closed",
        "semantic_evidence": "Ünïcode kept as written.",
        "modules": [
            {"module": name, "generation_mode": "model_generated", "review_status": "PASS",
             "slice_sha256": slice_sha256(tmp_path, name),
             "structural_review": {"contracts": 3, "notes": 3, "blocks": 0, "kept": True}}
            for name in modules
        ],
    }
    path = tmp_path / review_ledger.REVIEW_LEDGER
    path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path, version, reviewed


def test_refresh_restamps_only_changed_modules(tmp_path, monkeypatch) -> None:
    path, version, reviewed = _stub_case(tmp_path, monkeypatch)
    before = path.read_text(encoding="utf-8")
    assert review_ledger.refresh(tmp_path)["changed"] == []
    assert path.read_text(encoding="utf-8") == before
    version["beta"] = 2
    report = review_ledger.refresh(tmp_path)
    assert [item["module"] for item in report["changed"]] == ["beta"]
    assert reviewed == ["beta"]
    assert report["written"] is True
    written = json.loads(path.read_text(encoding="utf-8"))
    alpha, beta = written["modules"]
    assert alpha["slice_sha256"] == json.loads(before)["modules"][0]["slice_sha256"]
    assert beta["slice_sha256"] == slice_sha256(tmp_path, "beta")
    assert beta["structural_review"] == {"contracts": 3, "notes": 4, "blocks": 0, "kept": True}
    assert beta["review_status"] == "PASS"
    assert "Ünïcode" in path.read_text(encoding="utf-8")


def test_refresh_check_reports_without_writing_or_reviewing(tmp_path, monkeypatch) -> None:
    path, version, reviewed = _stub_case(tmp_path, monkeypatch)
    before = path.read_text(encoding="utf-8")
    version["alpha"] = 5
    report = review_ledger.refresh(tmp_path, check=True)
    assert [item["module"] for item in report["changed"]] == ["alpha"]
    assert report["written"] is False and reviewed == []
    assert path.read_text(encoding="utf-8") == before
    assert design_module_review.main(["refresh", str(tmp_path), "--check"]) == 1
    assert design_module_review.main(["refresh", str(tmp_path)]) == 0
    assert design_module_review.main(["refresh", str(tmp_path), "--check"]) == 0


def test_refresh_refuses_when_a_changed_module_has_blocks(tmp_path, monkeypatch, capsys) -> None:
    path, version, _ = _stub_case(tmp_path, monkeypatch, blocks={"beta": 1})
    before = path.read_text(encoding="utf-8")
    version["alpha"] = 2
    version["beta"] = 2
    assert design_module_review.main(["refresh", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert "block beta: callable_without_assembled_note beta_fn" in out
    assert "refused" in out
    # Not even the clean module is re-stamped: the ledger moves as one.
    assert path.read_text(encoding="utf-8") == before


def test_refresh_refuses_when_module_sets_differ(tmp_path, monkeypatch) -> None:
    path, _, _ = _stub_case(tmp_path, monkeypatch)
    before = path.read_text(encoding="utf-8")
    monkeypatch.setattr(review_ledger, "list_modules",
                        lambda project: {"modules": ["alpha", "beta", "gamma"]})
    report = review_ledger.refresh(tmp_path)
    assert report["unrecorded_modules"] == ["gamma"] and report["written"] is False
    assert design_module_review.main(["refresh", str(tmp_path)]) == 2
    assert path.read_text(encoding="utf-8") == before


def test_refresh_on_a_real_case_copy_satisfies_admission(tmp_path) -> None:
    from factory_admission_workbench.service import _review_check

    case = tmp_path / "cabinet-backend"
    shutil.copytree(CABINET, case)
    ledger = json.loads((case / review_ledger.REVIEW_LEDGER).read_text(encoding="utf-8"))
    ledger["modules"] = [item for item in ledger["modules"] if item["module"] in {"durable_archive", "api"}]
    ledger["modules"][0]["slice_sha256"] = "0" * 64
    ledger["modules"][1]["slice_sha256"] = slice_sha256(case, ledger["modules"][1]["module"])
    for item in ledger["modules"]:
        item["review_status"] = "PASS"
    ledger["status"] = "closed"
    ledger["summary"] = {"module_count": 2, "reviewed": 2, "passed": 2,
                         "ambiguities": 0, "pending": 0, "stale": 0}
    (case / review_ledger.REVIEW_LEDGER).write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n")
    spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
    spec["module_order"] = [item["module"] for item in ledger["modules"]]
    (case / "global_spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    stale = _review_check(case)
    assert stale.status == "BLOCK" and stale.evidence["changed_modules"] == ["durable_archive"]
    assert design_module_review.main(["refresh", str(case), "--check"]) == 1
    assert design_module_review.main(["refresh", str(case)]) == 0
    assert _review_check(case).status == "PASS"
