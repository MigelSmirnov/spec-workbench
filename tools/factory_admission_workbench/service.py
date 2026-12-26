from __future__ import annotations

import ast
import fence

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from assembly_workbench import verify as verify_assembly
from spec_projection_workbench import verify as verify_projection
from spec_projection_workbench.model import SpecProjectionError
from module_review_workbench import slice_sha256
from external_contract_workbench import coverage as external_contract_coverage
from notes_workbench.language import signature_parameters
from factory_slice_workbench import probe as probe_factory_slices
from questions_workbench import documents as question_documents
from questions_workbench import service as question_rounds
from interface_workbench import implementation_obligation_findings
from interface_workbench.service import _annotation_mentions
from spec_language_workbench import SpecLanguageError, verify_payload as verify_language_payload
import semantic_test_subject
from standard_backends import standard_backends

from factory_admission_workbench.model import (
    CHECK_BLOCK,
    CHECK_NOT_APPLICABLE,
    CHECK_PASS,
    CHECK_BLOCK,
    REPORT_SCHEMA,
    AdmissionCheck,
)


SEMANTIC_EXPORT_SCHEMA = "spec_workbench_semantic_test_export.v1"
SEMANTIC_EXPORT_MANIFEST = "71_semantic_test_export.json"
REVIEW_LEDGER = "81_module_review_status.json"
FACTORY_TARGET_SCHEMA = "spec_workbench_factory_target.v1"
FACTORY_TARGET_MANIFEST = "90_factory_target.json"


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _canonical_spec_sha(spec: object) -> str:
    payload = json.dumps(spec, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _git_value(root: Path, *args: str) -> str | None:
    result = subprocess.run(
        ["git", *args], cwd=root, text=True, capture_output=True, check=False
    )
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def git_metadata(root: Path) -> dict[str, Any]:
    dirty = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    return {
        "commit": _git_value(root, "rev-parse", "HEAD"),
        "branch": _git_value(root, "branch", "--show-current"),
        "remote": _git_value(root, "remote", "get-url", "origin"),
        "dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None,
    }


def _source_clean_check(metadata: dict[str, Any], allow_dirty_source: bool) -> AdmissionCheck:
    if metadata.get("dirty") is True:
        if allow_dirty_source:
            return AdmissionCheck(
                "FA001",
                CHECK_BLOCK,
                "Workbench checkout is dirty; the fence accepts no dirty source even when asked — commit the accepted source first.",
                metadata,
            )
        return AdmissionCheck(
            "FA001",
            CHECK_BLOCK,
            "Workbench checkout is dirty; commit the accepted source before handoff.",
            metadata,
        )
    if metadata.get("dirty") is None:
        return AdmissionCheck(
            "FA001",
            CHECK_BLOCK,
            "Workbench git cleanliness could not be determined.",
            metadata,
        )
    return AdmissionCheck(
        "FA001", CHECK_PASS, "Workbench source is committed and clean.", metadata
    )


def _target_identity_check(case_root: Path | None, project: str) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA014",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no case-to-Factory target declaration.",
            {"factory_project": project},
        )
    manifest_path = case_root / FACTORY_TARGET_MANIFEST
    if not manifest_path.is_file():
        return AdmissionCheck(
            "FA014",
            CHECK_BLOCK,
            "Case has no pinned Factory target; the CLI project name is not independently verified.",
            {
                "case": case_root.name,
                "factory_project": project,
                "missing": str(manifest_path),
            },
        )
    manifest = _load_json(manifest_path)
    expected_case = manifest.get("case") if isinstance(manifest, dict) else None
    expected_project = manifest.get("factory_project") if isinstance(manifest, dict) else None
    valid = (
        isinstance(manifest, dict)
        and manifest.get("schema_version") == FACTORY_TARGET_SCHEMA
        and expected_case == case_root.name
        and expected_project == project
    )
    return AdmissionCheck(
        "FA014",
        CHECK_PASS if valid else CHECK_BLOCK,
        "Workbench case is pinned to the requested Factory project."
        if valid
        else "Workbench case and requested Factory project do not match the pinned target.",
        {
            "path": str(manifest_path),
            "schema_version": manifest.get("schema_version") if isinstance(manifest, dict) else None,
            "expected_schema_version": FACTORY_TARGET_SCHEMA,
            "case": case_root.name,
            "declared_case": expected_case,
            "requested_factory_project": project,
            "declared_factory_project": expected_project,
        },
    )


def _review_check(case_root: Path | None) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA002",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no case-level Stage 8.1 ledger.",
            {},
        )
    ledger_path = case_root / REVIEW_LEDGER
    if not ledger_path.is_file():
        return AdmissionCheck(
            "FA002",
            CHECK_BLOCK,
            "Case has no Stage 8.1 module-review ledger; semantic implementation readiness is unproven.",
            {"path": str(ledger_path)},
        )
    ledger = _load_json(ledger_path)
    summary = ledger.get("summary", {})
    modules = ledger.get("modules", [])
    not_passed = sorted(
        item["module"] for item in modules
        if isinstance(item, dict) and item.get("review_status") != "PASS"
    )
    closed = (
        ledger.get("status") == "closed"
        and summary.get("reviewed") == summary.get("module_count")
        and summary.get("passed") == summary.get("module_count")
        and summary.get("ambiguities") == 0
        and summary.get("pending") == 0
        and summary.get("stale") == 0
        and not not_passed
    )
    if not_passed:
        return AdmissionCheck(
            "FA002",
            CHECK_BLOCK,
            f"{len(not_passed)} module review(s) are not PASS ({', '.join(not_passed[:6])}{'…' if len(not_passed) > 6 else ''}): "
            "a mechanism that may vary is undecided.",
            {"path": str(ledger_path), "not_passed": not_passed, "hint": fence.HINTS["review_not_passed"]},
        )
    changed: list[str] = []
    if closed:
        for item in modules:
            if slice_sha256(case_root, item["module"]) != item.get("slice_sha256"):
                changed.append(item["module"])
    if not closed or changed:
        return AdmissionCheck(
            "FA002",
            CHECK_BLOCK,
            "Stage 8.1 is not closed against the current assembled module slices.",
            {"path": str(ledger_path), "summary": summary, "changed_modules": changed},
        )
    return AdmissionCheck(
        "FA002",
        CHECK_PASS,
        "Stage 8.1 is closed and every recorded module slice hash is current.",
        {"path": str(ledger_path), "summary": summary},
    )


def _runtime_persistence_check(source_spec: object, case_root: Path | None) -> AdmissionCheck:
    """Require a closed persistence backend when the spec declares master state.

    ``persistence.<Model>.class = master`` is structured evidence that the
    application owns durable state.  Treating the backend as optional in that
    situation leaves repository, unit-of-work, atomicity, and restart behavior
    for the generator to invent.  Stage 9 must stop before that can happen.

    Explicit ``--spec`` admission remains outside the case authoring sequence;
    it has no Stage 8.1/runtime-closure evidence to validate here.
    """
    if case_root is None:
        return AdmissionCheck(
            "FA013",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no case-level runtime-closure evidence.",
            {},
        )
    spec = source_spec if isinstance(source_spec, dict) else {}
    persistence = spec.get("persistence")
    persistent_masters = sorted(
        name
        for name, declaration in (persistence.items() if isinstance(persistence, dict) else [])
        if isinstance(name, str)
        and isinstance(declaration, dict)
        and declaration.get("class") == "master"
    )
    if not persistent_masters:
        return AdmissionCheck(
            "FA013",
            CHECK_NOT_APPLICABLE,
            "Case declares no master persistence requiring a backend closure.",
            {"persistent_masters": []},
        )
    rules = spec.get("rules")
    backend = rules.get("persistence_backend") if isinstance(rules, dict) else None
    if not isinstance(backend, dict):
        return AdmissionCheck(
            "FA013",
            CHECK_BLOCK,
            "Master persistence is declared without rules.persistence_backend; runtime implementation decisions remain open.",
            {
                "persistent_masters": persistent_masters,
                "missing": "rules.persistence_backend",
                "revision_entrypoint": "Stage 8.1 module review",
                "repair_policy": "return each open decision to its earliest owning design state",
            },
        )
    tables = backend.get("tables")
    repositories = backend.get("repositories")
    if not isinstance(tables, list) or not tables or not isinstance(repositories, list) or not repositories:
        return AdmissionCheck(
            "FA013",
            CHECK_BLOCK,
            "Master persistence has a backend marker but no concrete table/repository lowering.",
            {
                "persistent_masters": persistent_masters,
                "tables": len(tables) if isinstance(tables, list) else None,
                "repositories": len(repositories) if isinstance(repositories, list) else None,
                "revision_entrypoint": "Stage 8.1 module review",
                "repair_policy": "complete persistence projection and repository ownership before generation",
            },
        )
    closure_path = case_root / "70_persistence_closure.json"
    if not closure_path.is_file():
        return AdmissionCheck(
            "FA013",
            CHECK_BLOCK,
            "Structured persistence backend has no post-contract authoring closure.",
            {
                "persistent_masters": persistent_masters,
                "missing": str(closure_path),
                "revision_entrypoint": "Stage 8.1 module review",
            },
        )
    closure = _load_json(closure_path)
    if closure.get("status") != "closed":
        return AdmissionCheck(
            "FA013",
            CHECK_BLOCK,
            "Persistence backend authoring remains open and is not eligible for Factory generation.",
            {
                "persistent_masters": persistent_masters,
                "path": str(closure_path),
                "closure_status": closure.get("status"),
                "tables": len(tables),
                "repositories": len(repositories),
                "revision_entrypoint": "Stage 8.1 module review",
            },
        )
    return AdmissionCheck(
        "FA013",
        CHECK_PASS,
        "Master persistence has a closed structured persistence-backend authoring handoff.",
        {
            "persistent_masters": persistent_masters,
            "backend_kind": backend.get("kind"),
            "backend_schema_version": backend.get("schema_version"),
            "tables": len(tables),
            "repositories": len(repositories),
        },
    )


def _unit_of_work_repositories(rules: object) -> set[str]:
    """Repositories the declared unit of work constructs: its accessors and bootstrap writes.

    The emitted transaction builds every accessor repository over its own
    connection and hands it out through the accessor; the bootstrap store
    builds every repository it writes through. Only the repository names are
    read here; the closed form is judged by the Factory generator (FA005).
    """
    backend = rules.get("sqlite_unit_of_work_backend") if isinstance(rules, dict) else None
    if not isinstance(backend, dict) or backend.get("kind") != "sqlite_unit_of_work_backend":
        return set()
    rows = list(backend.get("accessors") or []) if isinstance(backend.get("accessors"), list) else []
    bootstrap = backend.get("bootstrap_store")
    if isinstance(bootstrap, dict) and isinstance(bootstrap.get("writes"), list):
        rows += bootstrap["writes"]
    return {
        row["repository"]
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("repository"), str)
    }


def _runtime_carrier_check(source_spec: object) -> AdmissionCheck:
    """Refuse a runtime mechanism that no contract can carry.

    Every other port check reacts to an interface the author chose to write, so
    a case with no interface at all makes each of them stand aside.  This check
    has no such condition.  It judges two shapes that hide a host mechanism
    behind nothing:

    - a model whose every field is typed ``object`` and that crosses a function
      signature: the generator receives a value with no operations and invents
      them (module-level dicts, method names probed in turn);
    - a repository class lowered from ``rules.persistence_backend`` that no
      interface names as its local implementation, no other contract mentions
      and no ``rules.sqlite_unit_of_work_backend`` accessor or bootstrap write
      constructs (SPEC_STANDARD §6.12): the emitted storage exists and nothing
      can reach it.
    """
    spec = source_spec if isinstance(source_spec, dict) else {}
    contracts = spec.get("contracts", {})
    models = spec.get("models", {})
    if not isinstance(contracts, dict) or not isinstance(models, dict):
        return AdmissionCheck(
            "FA017",
            CHECK_BLOCK,
            "Runtime carriers cannot be checked on malformed contracts/models.",
            {},
        )
    signatures = {
        owner: signature
        for owner, signature in contracts.items()
        if isinstance(owner, str) and isinstance(signature, str)
    }
    findings: list[dict[str, Any]] = []

    opaque = sorted(
        name
        for name, declaration in models.items()
        if isinstance(name, str)
        and isinstance(declaration, dict)
        and isinstance(declaration.get("fields"), dict)
        and declaration["fields"]
        and all(field_type == "object" for field_type in declaration["fields"].values())
    )
    for name in opaque:
        used_by = sorted(
            owner for owner, signature in signatures.items() if _annotation_mentions(signature, name)
        )
        if used_by:
            findings.append({
                "code": "opaque_runtime_carrier",
                "model": name,
                "used_by": used_by,
                "hint": fence.HINTS["opaque_runtime_carrier"],
            })

    rules = spec.get("rules")
    backend = rules.get("persistence_backend") if isinstance(rules, dict) else None
    repositories = sorted(
        item["repository"]
        for item in (backend.get("repositories") if isinstance(backend, dict) else None) or []
        if isinstance(item, dict) and isinstance(item.get("repository"), str)
    )
    obligations = spec.get("implementation_obligations")
    local_implementations = {
        implementation
        for disposition in (obligations.values() if isinstance(obligations, dict) else [])
        if isinstance(disposition, dict) and disposition.get("disposition") == "local"
        for implementation in disposition.get("implementations") or []
        if isinstance(implementation, str)
    }
    unit_of_work = _unit_of_work_repositories(rules)
    for repository in repositories:
        if repository in local_implementations or repository in unit_of_work:
            continue
        mentioned_by = sorted(
            owner
            for owner, signature in signatures.items()
            if owner.split(".", 1)[0] != repository and _annotation_mentions(signature, repository)
        )
        if not mentioned_by:
            findings.append({
                "code": "unreachable_repository",
                "repository": repository,
                "hint": fence.HINTS["unreachable_repository"],
            })

    evidence = {
        "models_examined": len(models),
        "opaque_models": opaque,
        "repositories_examined": repositories,
        "local_implementations": sorted(local_implementations),
        "unit_of_work_repositories": sorted(unit_of_work),
    }
    if findings:
        return AdmissionCheck(
            "FA017",
            CHECK_BLOCK,
            f"{len(findings)} runtime mechanism(s) have no contract that carries them; the generator would invent them.",
            {**evidence, "findings": findings},
        )
    return AdmissionCheck(
        "FA017",
        CHECK_PASS,
        "No opaque carrier crosses a signature and every lowered repository is reachable.",
        evidence,
    )


def _assembly_check(case_root: Path | None, factory_root: Path) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA003",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no Workbench assembly project.",
            {},
        )
    report = verify_assembly(case_root, factory_root=factory_root)
    return AdmissionCheck(
        "FA003",
        CHECK_PASS if report["ready"] else CHECK_BLOCK,
        "Workbench assembly is ready." if report["ready"] else "Workbench assembly is blocked.",
        report["summary"],
    )


def _external_contract_check(case_root: Path | None) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA011",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no Workbench external-contract evidence.",
            {},
        )
    report = external_contract_coverage(case_root)
    if report["status"] == "not_applicable":
        return AdmissionCheck(
            "FA011",
            CHECK_NOT_APPLICABLE,
            "Case declares no verified external-contract evidence.",
            {"manifest": report["manifest"], "summary": report["summary"]},
        )
    ready = bool(report["summary"]["handoff_ready"])
    evidence = {
        "manifest": report["manifest"],
        "manifest_sha256": report["manifest_sha256"],
        "summary": report["summary"],
        "contracts": [
            {
                "id": record["id"],
                "status": record["status"],
                "verified_by": record["verified_by"],
                "verified_at": record["verified_at"],
                "artifact": record["evidence"]["artifact"],
                "artifact_sha256": record["evidence"]["sha256"],
                "run_id": record["evidence"]["run_id"],
            }
            for record in report["contracts"]
        ],
        "findings": report["findings"],
    }
    return AdmissionCheck(
        "FA011",
        CHECK_PASS if ready else CHECK_BLOCK,
        "External-contract evidence is closed and content-addressed."
        if ready else "External-contract evidence is invalid or stale.",
        evidence,
    )


def _closure_gaps_check(case_root: Path | None) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA012",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no Workbench case for closure-gap fuses.",
            {},
        )
    from design_closure_gaps import run as closure_gaps_run

    report = closure_gaps_run(case_root)
    waivers_path = case_root / "closure_gap_waivers.json"
    waivers: list[dict[str, Any]] = []
    if waivers_path.is_file():
        loaded = _load_json(waivers_path)
        if isinstance(loaded, dict):
            waivers = [w for w in loaded.get("waivers", []) if isinstance(w, dict)]

    # the fence: a waiver is a decision nobody made; nothing is waived
    open_findings = fence.enforce(list(report["findings"]))
    waived_count = 0
    if waivers:
        return AdmissionCheck(
            "FA012",
            CHECK_BLOCK,
            f"{len(waivers)} closure-gap waiver(s) are present and none is accepted: "
            "record each decision in State 2 and carry it in a contract, then delete closure_gap_waivers.json.",
            {"waivers_file": str(waivers_path), "waivers": waivers, "open_findings": open_findings,
             "hint": fence.HINTS["waiver_not_accepted"]},
        )
    evidence = {
        "summary": report["summary"],
        "open_findings": open_findings,
        "waived": waived_count,
        "waivers_file": str(waivers_path) if waivers else None,
    }
    if open_findings:
        return AdmissionCheck(
            "FA012",
            CHECK_BLOCK,
            f"Closure-gap fuses report {len(open_findings)} unwaived finding(s): "
            "the specification reads, returns, or closes in prose what nothing produces.",
            evidence,
        )
    return AdmissionCheck(
        "FA012",
        CHECK_PASS,
        "Closure-gap fuses are clean" + (f" ({waived_count} waived with reasons)." if waived_count else "."),
        evidence,
    )


def _projection_drift_check(case_root: Path | None) -> AdmissionCheck:
    """Require global_spec.json to equal its deterministic projection.

    The stage handoffs are the authoring source of truth and
    ``design_spec_projection --apply`` is the only sanctioned writer of
    ``global_spec.json``.  A hand edit that drifts from the projection ships a
    value no gate ever compared: the notes gate resolves address existence,
    the Stage 6 lint pairs placements with values, but nothing else proves the
    exported literal equals the authored one.
    """
    if case_root is None:
        return AdmissionCheck(
            "FA016",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no Workbench projection sources.",
            {},
        )
    try:
        report = verify_projection(case_root)
    except SpecProjectionError as error:
        return AdmissionCheck(
            "FA016",
            CHECK_BLOCK,
            f"Spec projection cannot be built: {error}",
            {"error": str(error)},
        )
    summary = report.get("summary") if isinstance(report, dict) else None
    summary = summary if isinstance(summary, dict) else {}
    in_sync = report.get("in_sync") is True if isinstance(report, dict) else False
    ready = report.get("ready") is True if isinstance(report, dict) else False
    if not ready:
        return AdmissionCheck(
            "FA016",
            CHECK_BLOCK,
            "Spec projection sources are not ready; close the authoring handoffs first.",
            {"summary": summary},
        )
    if not in_sync:
        return AdmissionCheck(
            "FA016",
            CHECK_BLOCK,
            (
                "global_spec.json drifts from its deterministic projection; "
                "author the stage files and run design_spec_projection --apply "
                "instead of editing global_spec.json by hand."
            ),
            {"summary": summary},
        )
    return AdmissionCheck(
        "FA016",
        CHECK_PASS,
        "global_spec.json equals its deterministic projection.",
        {"summary": summary},
    )


def _behavior_checks_check(case_root: Path | None) -> AdmissionCheck:
    """FA024: every function the Factory can call is decided (design_behavior_checks.py).

    The Factory's properties and determinism gate is required and blocking and
    checks only what the specification decides. Registry passed every other
    check and reached OTK with that gate checking nothing (OTK 20261128_223258,
    CONTROL_CAUTION). Recomputed here as the imports closure is (FA022), so an
    edit after the phase closed cannot pass admission.
    """
    if case_root is None:
        return AdmissionCheck("FA024", CHECK_NOT_APPLICABLE,
                              "Explicit --spec admission has no Workbench behaviour checks closure.", {})
    import design_behavior_checks

    report = design_behavior_checks.coverage(case_root)
    summary = report["summary"]
    if not summary.get("handoff_ready"):
        codes: dict[str, int] = {}
        for item in report["findings"]:
            codes[item["code"]] = codes.get(item["code"], 0) + 1
        return AdmissionCheck(
            "FA024", CHECK_BLOCK,
            "The behaviour checks closure is not closed: the Factory's required properties and determinism "
            f"gate would not check what the specification leaves undecided "
            f"({', '.join(f'{code} {count}' for code, count in sorted(codes.items()))}).",
            {"summary": summary, "codes": codes},
        )
    return AdmissionCheck(
        "FA024", CHECK_PASS,
        f"Every function the Factory can call is decided ({summary.get('candidates', 0)} candidates; "
        f"{summary.get('deterministic', 0)} deterministic, {summary.get('properties', 0)} with properties).",
        {"summary": summary},
    )


def _notes_data_lint_check(case_root: Path | None) -> AdmissionCheck:
    """FA025: no note of the case carries data the lint blocks (notes_authoring.lint).

    Owner's decision 2026-12-08. The lint was a report and the case's rounds
    wrote 80_notes.md around it: cabinet-kernel was exported with 209
    blocking findings, a member-by-member table of an enumeration in the prose
    of schema_within_subset among them (SPEC_STANDARD §15.2). Recomputed here,
    strictly: sources that do not project, or a lint that cannot run, block.
    """
    if case_root is None:
        return AdmissionCheck("FA025", CHECK_NOT_APPLICABLE,
                              "Explicit --spec admission has no Workbench notes to lint.", {})
    from notes_authoring.lint import lint_project

    try:
        report = lint_project(case_root)
    except Exception as exc:
        return AdmissionCheck("FA025", CHECK_BLOCK,
                              f"The notes data lint could not run: {type(exc).__name__}: {exc}.", {})
    summary = report["summary"]
    if summary["blocks"]:
        first = [
            f"{item.get('path')}:{item.get('line')} {item.get('scope')} {item['rule']} {item.get('signal') or item['code']}"
            for item in report["findings"] if item["severity"] == "block"
        ][:10]
        return AdmissionCheck(
            "FA025", CHECK_BLOCK,
            f"{summary['blocks']} notes carry data the lint blocks "
            f"({', '.join(f'{rule} {count}' for rule, count in summary['by_rule'].items())}); "
            "python tools/design_notes_lint.py <case> lists them with their edits.",
            {"summary": summary, "first": first},
        )
    return AdmissionCheck("FA025", CHECK_PASS,
                          f"No note carries data the lint blocks ({summary['notes']} notes).",
                          {"summary": summary})


def _imports_closure_check(case_root: Path | None, factory_root: Path) -> AdmissionCheck:
    """FA022: every internal import of the exported specification is an author's decision.

    imports.module_internal is projected from 65_imports.json (FA016 catches a
    hand edit). This check recomputes the closure at admission: every candidate
    decided, no scope stale against the contracts and notes being exported, and
    the accepted code agreeing with the decisions. Recomputing is stronger than
    a hash recorded when the phase closed: an edit after closing reopens the
    scope it touched (basis_sha256), and there is no recorded value to forge.
    """
    if case_root is None:
        return AdmissionCheck("FA022", CHECK_NOT_APPLICABLE,
                              "Explicit --spec admission has no Workbench imports closure.", {})
    from imports_workbench import service as imports_closure
    from imports_workbench.model import ImportsError

    try:
        report = imports_closure.assembly_report(case_root, factory_root)
    except ImportsError as error:
        return AdmissionCheck("FA022", CHECK_BLOCK, f"The imports closure cannot read the case: {error}",
                              {"error": str(error)})
    summary = report["summary"]
    if not summary.get("handoff_ready"):
        codes: dict[str, int] = {}
        for item in report["findings"]:
            codes[item["code"]] = codes.get(item["code"], 0) + 1
        return AdmissionCheck(
            "FA022", CHECK_BLOCK,
            "The imports closure is not closed: imports.module_internal is not the author's decision "
            f"({', '.join(f'{code} {count}' for code, count in sorted(codes.items()))}).",
            {"summary": summary, "codes": codes, "code_evidence": report.get("code_evidence")},
        )
    return AdmissionCheck(
        "FA022", CHECK_PASS,
        "Every internal import is decided and imports.module_internal is its projection"
        + ("; the accepted code agrees (strict imports may be enabled)." if summary.get("strict_ready") else "."),
        {"summary": summary},
    )


# The standard and its quick index are one document in two repositories;
# each must be byte-identical, or the two sources of truth drift unseen.
STANDARD_FILES = (
    ("skills/spec-authoring/SPEC_STANDARD.md", "SPEC_STANDARD.md"),
    ("skills/spec-authoring/SPEC_STANDARD_INDEX.md", "SPEC_STANDARD_INDEX.md"),
)


def _standard_check(workbench_root: Path, factory_root: Path) -> AdmissionCheck:
    pairs = [(workbench_root / w, factory_root / f) for w, f in STANDARD_FILES]
    missing = [str(path) for pair in pairs for path in pair if not path.is_file()]
    if missing:
        return AdmissionCheck(
            "FA004",
            CHECK_BLOCK,
            "SPEC_STANDARD.md or SPEC_STANDARD_INDEX.md is missing from Workbench or Factory.",
            {"missing": missing},
        )
    shas = {f.name: (_sha256_file(w), _sha256_file(f)) for w, f in pairs}
    differ = [name for name, (w, f) in shas.items() if w != f]
    status = CHECK_PASS if not differ else CHECK_BLOCK
    summary = (
        "Workbench and Factory SPEC_STANDARD.md and SPEC_STANDARD_INDEX.md are byte-identical."
        if status == CHECK_PASS
        # "SPEC_STANDARD mismatch" is the summary consumers match; the index follows its form
        else "; ".join(f"{name.removesuffix('.md')} mismatch: workbench={shas[name][0]}, factory={shas[name][1]}"
                       for name in differ)
    )
    standard, index = shas["SPEC_STANDARD.md"], shas["SPEC_STANDARD_INDEX.md"]
    return AdmissionCheck(
        "FA004",
        status,
        summary,
        {"workbench_sha256": standard[0], "factory_sha256": standard[1],
         "workbench_index_sha256": index[0], "factory_index_sha256": index[1]},
    )


def _language_check(source: Path) -> AdmissionCheck:
    try:
        report = verify_language_payload(_load_json(source), project_root=source.stem)
    except (OSError, json.JSONDecodeError, SpecLanguageError) as exc:
        return AdmissionCheck(
            "FA009",
            CHECK_BLOCK,
            "Source specification language revision cannot be verified.",
            {"path": str(source), "error": str(exc)},
        )
    return AdmissionCheck(
        "FA009",
        CHECK_PASS if report["ready"] else CHECK_BLOCK,
        "Source specification declares the supported SPEC_STANDARD revision."
        if report["ready"]
        else "Source specification does not declare the supported SPEC_STANDARD revision.",
        {
            "path": str(source),
            "standard_version": report["standard_version"],
            "supported_standard_versions": report["supported_standard_versions"],
            "findings": report["findings"],
        },
    )


def _implementation_obligations_check(source: Path) -> AdmissionCheck:
    """Require an explicit disposition for every interface used as a dependency.

    A local implementation is accepted only when its concrete class contracts
    cover the complete interface method surface.  This deliberately uses only
    structured spec cells; class names and prose notes are not evidence.
    """
    spec = _load_json(source)
    if not isinstance(spec, dict):
        return AdmissionCheck(
            "FA010",
            CHECK_BLOCK,
            "Implementation obligations cannot be checked on malformed contracts/models.",
            {"path": str(source)},
        )

    report = implementation_obligation_findings(spec)
    dependency_uses = report["dependency_uses"]
    findings = report["findings"]
    if any(item.get("code") == "malformed_contracts_or_models" for item in findings):
        return AdmissionCheck(
            "FA010",
            CHECK_BLOCK,
            "Implementation obligations cannot be checked on malformed contracts/models.",
            {"path": str(source), "findings": findings},
        )
    if not dependency_uses:
        return AdmissionCheck(
            "FA010",
            CHECK_NOT_APPLICABLE,
            "No interface-typed dependency parameters require an implementation disposition.",
            {"interfaces": report["interfaces"]},
        )
    return AdmissionCheck(
        "FA010",
        CHECK_BLOCK if findings else CHECK_PASS,
        "Concrete implementation obligations cover every interface-typed dependency."
        if not findings
        else "Interface-typed dependencies have incomplete concrete implementation obligations.",
        {
            "path": str(source),
            "dependency_uses": dependency_uses,
            "findings": findings,
        },
    )


def _factory_validation_check(factory_root: Path, source: Path) -> tuple[AdmissionCheck, dict[str, Any] | None]:
    validator = factory_root / "tools/validate_spec.py"
    if not validator.is_file():
        return AdmissionCheck(
            "FA005",
            CHECK_BLOCK,
            "Factory canonical validator is missing.",
            {"path": str(validator)},
        ), None
    with tempfile.TemporaryDirectory(prefix="spec-workbench-admission-") as temp_dir:
        report_path = Path(temp_dir) / "validation.json"
        result = subprocess.run(
            [sys.executable, str(validator), str(source), "--out", str(report_path), "--quiet"],
            text=True,
            capture_output=True,
            check=False,
        )
        if not report_path.is_file():
            return AdmissionCheck(
                "FA005",
                CHECK_BLOCK,
                "Factory validator did not produce a bound report.",
                {"returncode": result.returncode, "stderr": result.stderr.strip()},
            ), None
        report = _load_json(report_path)
    source_spec = _load_json(source)
    expected_sha = _canonical_spec_sha(source_spec)
    # validate_spec exits 2 with status WARNINGS_ONLY when it finds warnings and
    # no error; a warning does not refuse the specification.
    ready = (
        (report.get("status"), result.returncode) in {("PASS", 0), ("WARNINGS_ONLY", 2)}
        and report.get("summary", {}).get("error") == 0
        and report.get("spec_sha") == expected_sha
    )
    return AdmissionCheck(
        "FA005",
        CHECK_PASS if ready else CHECK_BLOCK,
        "Factory canonical validator accepts the source specification."
        if ready
        else "Factory canonical validator rejects the source specification.",
        {
            "returncode": result.returncode,
            "status": report.get("status"),
            "summary": report.get("summary"),
            "spec_sha": report.get("spec_sha"),
            "expected_spec_sha": expected_sha,
            "findings": report.get("findings", []),
        },
    ), report


def _factory_inspector_check(
    factory_root: Path, project: str, source: Path
) -> tuple[AdmissionCheck, dict[str, Any] | None]:
    runner = factory_root / "tools/run_spec_inspector_preflight.py"
    if not runner.is_file():
        return AdmissionCheck(
            "FA015",
            CHECK_BLOCK,
            "Factory Spec Inspector preflight is missing.",
            {"path": str(runner)},
        ), None
    with tempfile.TemporaryDirectory(prefix="spec-workbench-inspector-") as temp_dir:
        report_path = Path(temp_dir) / "spec_inspector_report.json"
        result = subprocess.run(
            [
                sys.executable,
                str(runner),
                "--project",
                project,
                "--spec",
                str(source),
                "--out",
                str(report_path),
            ],
            cwd=factory_root,
            text=True,
            capture_output=True,
            check=False,
        )
        if not report_path.is_file():
            return AdmissionCheck(
                "FA015",
                CHECK_BLOCK,
                "Factory Spec Inspector did not produce a bound report.",
                {
                    "returncode": result.returncode,
                    "stdout": result.stdout.strip(),
                    "stderr": result.stderr.strip(),
                },
            ), None
        report = _load_json(report_path)
    source_sha = "sha256:" + _sha256_file(source)
    summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
    ready = (
        report.get("status") == "PASS"
        and summary.get("BLOCK") == 0
        and report.get("spec_sha") == source_sha
        and result.returncode == 0
    )
    return AdmissionCheck(
        "FA015",
        CHECK_PASS if ready else CHECK_BLOCK,
        "Factory Spec Inspector accepts the source specification."
        if ready
        else "Factory Spec Inspector rejects the source specification.",
        {
            "returncode": result.returncode,
            "status": report.get("status"),
            "summary": summary,
            "spec_sha": report.get("spec_sha"),
            "expected_spec_sha": source_sha,
            "findings": report.get("findings", []),
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip(),
        },
    ), report


def _factory_slices_check(
    factory_root: Path, source: Path, case_root: Path | None, project: str | None = None
) -> AdmissionCheck:
    """FA018: what the Factory cuts for each module, before it is asked to generate.

    The validator and the inspector read the whole specification. Generation
    reads one local specification per module, and that cut is where an induced
    import or a dereferenced value first exists. A stop found there costs a
    started Route B run; the Factory's own slicer and seam name it here.
    """
    report = probe_factory_slices(source, factory_root, case_root, project)
    if not report["applicable"] and not report["findings"]:
        return AdmissionCheck(
            "FA018",
            CHECK_NOT_APPLICABLE,
            "The source specification declares no modules to cut.",
            {"summary": report["summary"]},
        )
    ready = bool(report["ready"])
    return AdmissionCheck(
        "FA018",
        CHECK_PASS if ready else CHECK_BLOCK,
        "The Factory cuts every module; no induced import collides with a name, no slice carries a value, "
        "every changed data address reaches a module, and every rules namespace has a reader."
        if ready
        else "The Factory's own local specifications would stop generation.",
        {"summary": report["summary"], "findings": report["findings"]},
    )


def _question_rounds_check(case_root: Path | None, factory_root: Path) -> AdmissionCheck:
    """FA019: every state with a question round is closed on its current texts.

    Cabinet Kernel decision 25 wrote a note that contradicted the IMPORTS of
    the module it was cut into, and decision 26 rewrote States 3–5; no round
    was asked about either, the assembly and every other check passed, and
    Route B stopped twice. A state is closed only unit by unit on the texts
    it has now (skills/spec-authoring/QUESTIONS.md): by one round per change
    with no open contradiction and the author's disposition of every other
    judged topic; State 7 on the prompts this Factory builds. A state with a
    document and no round blocks too.
    """
    if case_root is None:
        return AdmissionCheck(
            "FA019",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no design texts to have asked about.",
            {},
        )
    states: dict[str, Any] = {}
    for state in question_documents.question_states():
        unnamed = question_documents.unnamed_state_document(case_root, state)
        if unnamed is not None:
            states[f"state{state}"] = {
                "closed": False,
                "reason": question_documents.unnamed_state_reason(unnamed, state),
                "unnamed_document": unnamed.name,
            }
            continue
        if not any(found == state for found, _ in question_documents.design_documents(case_root, state)):
            continue
        status = question_rounds.status(case_root, state, factory_root)
        states[f"state{state}"] = {
            "closed": status["closed"],
            "round": status.get("round"),
            "reason": status["reason"],
            "units": status.get("units"),
            "open_units": status.get("open_units", []),
            # one round per change (owner decision 2026-11-08): what keeps each open unit open
            "needs_round": status.get("needs_round", []),
            "contradictions": status.get("contradictions", {}),
            "awaiting_disposition": status.get("awaiting_disposition", {}),
            "closed_at": status.get("closed_at"),
        }
    still_open = {name: row for name, row in states.items() if not row["closed"]}
    return AdmissionCheck(
        "FA019",
        CHECK_PASS if not still_open else CHECK_BLOCK,
        "Every state with a question round is closed, unit by unit, on its current texts."
        if not still_open
        else "Question rounds are not closed on the current texts of "
        + ", ".join(f"{name.replace('state', 'State ')} ({row['reason']})" for name, row in still_open.items())
        + ".",
        {"states": states, "open": sorted(still_open)},
    )


def semantic_check(case_root: Path | None) -> AdmissionCheck:
    if case_root is None:
        return AdmissionCheck(
            "FA006",
            CHECK_NOT_APPLICABLE,
            "Explicit --spec admission has no semantic handoff manifest.",
            {},
        )
    manifest_path = case_root / SEMANTIC_EXPORT_MANIFEST
    if not manifest_path.is_file():
        return AdmissionCheck(
            "FA006",
            CHECK_NOT_APPLICABLE,
            "Case declares no semantic runtime-test handoff.",
            {"path": str(manifest_path)},
        )
    manifest = _load_json(manifest_path)
    errors: list[str] = []
    files: list[dict[str, str]] = []
    if manifest.get("schema_version") != SEMANTIC_EXPORT_SCHEMA:
        errors.append("unsupported schema_version")
    if manifest.get("status") != "semantic_closed":
        errors.append("status is not semantic_closed")
    flows = manifest.get("flows")
    if not isinstance(flows, list) or not flows:
        errors.append("flows is empty")
    else:
        for item in flows:
            relative = item.get("path") if isinstance(item, dict) else None
            if not isinstance(relative, str):
                errors.append("flow path is missing")
                continue
            path = (case_root / relative).resolve()
            if not path.is_relative_to(case_root.resolve()) or not path.is_file():
                errors.append(f"missing or escaping semantic test: {relative}")
                continue
            errors.extend(semantic_test_subject.subject_errors(item, case_root))
            files.append({"path": relative, "sha256": _sha256_file(path)})
    return AdmissionCheck(
        "FA006",
        CHECK_BLOCK if errors else CHECK_PASS,
        "Semantic runtime-test handoff is closed and byte-addressable."
        if not errors
        else "Semantic runtime-test handoff is invalid.",
        {"path": str(manifest_path), "errors": errors, "files": files},
    )


def _target_check(factory_root: Path, project: str, source: Path, update_existing: bool) -> AdmissionCheck:
    canonical = factory_root / "projects" / project / "specs/base/global_spec.json"
    lineage_path = factory_root / "projects" / project / "specs/working/spec_editor_manifest.json"
    source_sha = _sha256_file(source)
    source_spec = _load_json(source)
    source_spec_sha = _canonical_spec_sha(source_spec)
    source_standard_version = source_spec.get("standard_version") if isinstance(source_spec, dict) else None
    if not canonical.is_file():
        return AdmissionCheck(
            "FA007",
            CHECK_PASS,
            "Factory target is new and may be created.",
            {
                "action": "create",
                "canonical_path": str(canonical),
                "source_sha256": source_sha,
                "source_spec_sha": source_spec_sha,
                "standard_version": source_standard_version,
            },
        )
    canonical_sha = _sha256_file(canonical)
    canonical_spec = _load_json(canonical)
    canonical_spec_sha = _canonical_spec_sha(canonical_spec)
    canonical_standard_version = canonical_spec.get("standard_version") if isinstance(canonical_spec, dict) else None
    if canonical_spec_sha == source_spec_sha:
        lineage = _load_json(lineage_path) if lineage_path.is_file() else {}
        lineage_inputs = lineage.get("inputs") or {}
        lineage_fresh = (
            lineage.get("accepted") is True
            and lineage.get("status") == "pass"
            and lineage.get("verdict") == "PASS"
            and (lineage.get("outputs") or {}).get("base_spec_sha256_after") == canonical_sha
            and lineage_inputs.get("standard_version") == source_standard_version
            and canonical_standard_version == source_standard_version
            and bool((lineage.get("change_summary") or {}).get("changed_modules"))
        )
        return AdmissionCheck(
            "FA007",
            CHECK_PASS,
            "Factory already contains the exact source specification and accepted version-bound lineage."
            if lineage_fresh
            else "Factory contains the exact source specification; export will adopt it into version-bound accepted lineage.",
            {
                "action": "noop" if lineage_fresh else "accept_lineage",
                "canonical_path": str(canonical),
                "lineage_path": str(lineage_path),
                "lineage_fresh": lineage_fresh,
                "source_sha256": source_sha,
                "canonical_sha256": canonical_sha,
                "source_spec_sha": source_spec_sha,
                "canonical_spec_sha": canonical_spec_sha,
                "source_standard_version": source_standard_version,
                "canonical_standard_version": canonical_standard_version,
                "lineage_standard_version": lineage_inputs.get("standard_version"),
            },
        )
    if not update_existing:
        return AdmissionCheck(
            "FA007",
            CHECK_BLOCK,
            "Factory target has a different canonical spec; explicit --update-existing is required.",
            {
                "action": "blocked_update",
                "canonical_path": str(canonical),
                "source_sha256": source_sha,
                "canonical_sha256": canonical_sha,
                "source_spec_sha": source_spec_sha,
                "canonical_spec_sha": canonical_spec_sha,
                "source_standard_version": source_standard_version,
                "canonical_standard_version": canonical_standard_version,
            },
        )
    return AdmissionCheck(
        "FA007",
        CHECK_PASS,
        "Explicit replacement of the existing Factory canonical spec is authorized.",
        {
            "action": "update",
            "canonical_path": str(canonical),
            "source_sha256": source_sha,
            "canonical_sha256": canonical_sha,
            "source_spec_sha": source_spec_sha,
            "canonical_spec_sha": canonical_spec_sha,
            "source_standard_version": source_standard_version,
            "canonical_standard_version": canonical_standard_version,
        },
    )


FACTORY_SPEC_VERSION_MODULE = "tools/spec_version.py"
FACTORY_SPEC_VERSION_CONSTANT = "SUPPORTED_STANDARD_VERSIONS"
# From this version a note addresses no `rules` / `config` node (SPEC_STANDARD
# §15.3.1). A Factory that supports v3 but does not name it reads v3 notes
# by the v2 rule.
FACTORY_NOTE_ADDRESS_CONSTANT = "NOTE_ADDRESSES_CLOSED_MIN_VERSION"


class _NotAssigned(ValueError):
    """The constant is not assigned at module level."""


def _factory_literal(tree: ast.Module, name: str) -> Any:
    for node in tree.body:
        targets = (
            node.targets if isinstance(node, ast.Assign)
            else [node.target] if isinstance(node, ast.AnnAssign) and node.value is not None
            else []
        )
        if not any(isinstance(t, ast.Name) and t.id == name for t in targets):
            continue
        value = node.value
        if (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Name)
            and value.func.id in {"frozenset", "set", "tuple"}
            and len(value.args) == 1
            and not value.keywords
        ):
            value = value.args[0]
        try:
            return ast.literal_eval(value)
        except (TypeError, ValueError, MemoryError, RecursionError) as exc:
            # literal_eval raises TypeError for an unhashable set member
            raise ValueError(f"{name} is not a readable literal: {exc!r}") from None
    raise _NotAssigned(f"{name} is not assigned at module level")


def _factory_standard_versions(path: Path) -> tuple[frozenset[int], int | None]:
    """The literals ``SUPPORTED_STANDARD_VERSIONS`` and
    ``NOTE_ADDRESSES_CLOSED_MIN_VERSION`` (None when absent) of the Factory's
    ``tools/spec_version.py``, read without running Factory code.

    The Factory documents the names, the place and the literal form of the
    constants as part of this contract. Anything else is a ValueError that
    names the constant; an absent note constant alone is None.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (MemoryError, RecursionError) as exc:
        raise ValueError(f"{path.name} does not parse: {exc!r}") from None
    literal = _factory_literal(tree, FACTORY_SPEC_VERSION_CONSTANT)
    if not isinstance(literal, (set, frozenset, tuple, list)) or not all(
        type(item) is int for item in literal
    ):
        raise ValueError(f"{FACTORY_SPEC_VERSION_CONSTANT} is not a literal collection of integers")
    try:
        closed = _factory_literal(tree, FACTORY_NOTE_ADDRESS_CONSTANT)
    except _NotAssigned:
        closed = None
    if closed is not None and type(closed) is not int:
        raise ValueError(f"{FACTORY_NOTE_ADDRESS_CONSTANT} is not a literal integer")
    return frozenset(literal), closed


def _factory_standard_version_check(factory_root: Path, standard_version: Any) -> AdmissionCheck:
    """FA020: the target Factory declares the standard version of the source.

    Every Factory accepts version 2, including those that predate
    ``tools/spec_version.py``. A later version (3: version 2 plus
    ``ordered: true`` on enums and notes that address only ``= models.X``)
    goes only to a Factory that names it; an older Factory would refuse it at
    validation, and a Factory that ignored it would silently drop the order
    (Q9-a, K6). From version 3 the Factory must also name the version that
    closes note addresses, at or below the source's: a Factory that supports
    v3 without it would accept the `= rules.*` / `= config.*` notes the
    standard's v3 refuses.
    """
    path = factory_root / FACTORY_SPEC_VERSION_MODULE
    evidence: dict[str, Any] = {
        "standard_version": standard_version,
        "factory_module": str(path),
    }
    if type(standard_version) is not int:
        return AdmissionCheck(
            "FA020",
            CHECK_NOT_APPLICABLE,
            "Source declares no integer standard_version; FA009 reports it.",
            evidence,
        )
    if standard_version == 2:
        return AdmissionCheck(
            "FA020",
            CHECK_NOT_APPLICABLE,
            "Every Factory accepts standard_version 2.",
            evidence,
        )
    try:
        supported, closed = _factory_standard_versions(path)
    except FileNotFoundError:
        return AdmissionCheck(
            "FA020",
            CHECK_BLOCK,
            f"Target Factory has no {FACTORY_SPEC_VERSION_MODULE}; it cannot accept "
            f"standard_version {standard_version}.",
            evidence,
        )
    except (OSError, SyntaxError, ValueError) as exc:
        return AdmissionCheck(
            "FA020",
            CHECK_BLOCK,
            f"Target Factory {FACTORY_SPEC_VERSION_MODULE} declares its standard versions in a form "
            f"admission cannot read ({FACTORY_SPEC_VERSION_CONSTANT}, {FACTORY_NOTE_ADDRESS_CONSTANT}).",
            {**evidence, "error": str(exc)},
        )
    evidence["factory_supported_standard_versions"] = sorted(supported)
    evidence["factory_note_addresses_closed_min_version"] = closed
    if standard_version not in supported:
        return AdmissionCheck(
            "FA020",
            CHECK_BLOCK,
            f"Target Factory does not support standard_version {standard_version}.",
            evidence,
        )
    if standard_version >= 3 and (closed is None or closed > standard_version):
        return AdmissionCheck(
            "FA020",
            CHECK_BLOCK,
            f"Target Factory supports standard_version {standard_version} but does not close note "
            f"addresses in it ({FACTORY_NOTE_ADDRESS_CONSTANT}); it would read the notes by the v2 rule.",
            evidence,
        )
    return AdmissionCheck(
        "FA020",
        CHECK_PASS,
        f"Target Factory declares support for standard_version {standard_version}.",
        evidence,
    )


def _factory_contract_names(path: Path, constant: str) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    literal = _factory_literal(tree, constant)
    if not isinstance(literal, dict) or not all(isinstance(key, str) for key in literal):
        raise ValueError(f"{constant} is not a literal mapping keyed by function name")
    return set(literal)


def _standard_backend_contracts_check(factory_root: Path, source_spec: object) -> AdmissionCheck:
    """FA021: the module functions a declared standard backend owns are the
    ones the target Factory's emitter writes.

    The notes gate exempts those functions from State 7 notes by the
    Workbench's mirror of the emitter's contract tables; a Factory whose
    emitter names other functions would leave a function with neither a note
    nor an emitter. The tables are read as literals, without running Factory
    code.
    """
    rules = source_spec.get("rules") if isinstance(source_spec, dict) else None
    rules = rules if isinstance(rules, dict) else {}
    declared = [
        backend for backend in standard_backends()
        if backend.module_contracts is not None
        and backend.module_contracts.factory_tool is not None
        and backend.rule_key in rules
    ]
    if not declared:
        return AdmissionCheck(
            "FA021",
            CHECK_NOT_APPLICABLE,
            "Source declares no standard backend that owns a fixed set of module functions.",
            {},
        )
    evidence: dict[str, Any] = {}
    problems: list[str] = []
    for backend in declared:
        contracts = backend.module_contracts
        path = factory_root / contracts.factory_tool
        row: dict[str, Any] = {
            "factory_tool": str(path),
            "required": sorted(contracts.required),
            "optional": sorted(contracts.optional),
        }
        evidence[backend.rule_key] = row
        try:
            required = _factory_contract_names(path, contracts.factory_required_constant)
            optional = _factory_contract_names(path, contracts.factory_optional_constant)
        except FileNotFoundError:
            problems.append(f"target Factory has no {contracts.factory_tool} for rules.{backend.rule_key}")
            continue
        except (OSError, SyntaxError, ValueError, MemoryError, RecursionError) as exc:
            row["error"] = str(exc)
            problems.append(
                f"{contracts.factory_tool} declares its contract tables in a form admission cannot read"
            )
            continue
        row["factory_required"] = sorted(required)
        row["factory_optional"] = sorted(optional)
        if required != set(contracts.required) or optional != set(contracts.optional):
            problems.append(
                f"rules.{backend.rule_key}: the target Factory emitter owns other module functions "
                "than the Workbench exempts from notes"
            )
    if problems:
        return AdmissionCheck("FA021", CHECK_BLOCK, "; ".join(problems) + ".", evidence)
    return AdmissionCheck(
        "FA021",
        CHECK_PASS,
        "Every declared standard backend owns the module functions the target Factory emits.",
        evidence,
    )


RECORD_CONSTRUCTION_RULE = "record_construction_backend"
RECORD_CONSTRUCTION_TOOL = "tools/generate_record_construction_draft.py"


def _record_builders_check(factory_root: Path, source_spec: object) -> AdmissionCheck:
    """FA023: the record builders module owns exactly the declared constructions,
    and the target Factory emits them (SPEC_STANDARD §6.13).

    The notes gate exempts every ``constructions`` key from State 7 notes as an
    emitted scope; a builders module owning one function more would leave it
    with neither a note nor an emitter, one fewer would leave a builder
    nobody emits. The Factory side is read as literals (``RULE_KEY``,
    ``EMITTER``) of its emitter tool, without running Factory code; the closed
    form itself is judged by the Factory validator at FA005.
    """
    rules = source_spec.get("rules") if isinstance(source_spec, dict) else None
    backend = rules.get(RECORD_CONSTRUCTION_RULE) if isinstance(rules, dict) else None
    if backend is None:
        return AdmissionCheck(
            "FA023", CHECK_NOT_APPLICABLE, "Source declares no rules.record_construction_backend.", {},
        )
    problems: list[str] = []
    wiring = backend.get("wiring") if isinstance(backend, dict) else None
    module = wiring.get("module") if isinstance(wiring, dict) else None
    constructions = backend.get("constructions") if isinstance(backend, dict) else None
    emitter = (backend.get("backend") or {}).get("emitter") if isinstance(backend, dict) else None
    functions = source_spec.get("module_functions") if isinstance(source_spec, dict) else None
    functions = functions if isinstance(functions, dict) else {}
    owned = functions.get(module) if isinstance(module, str) else None
    builders = sorted(constructions) if isinstance(constructions, dict) else []
    evidence: dict[str, Any] = {
        "module": module,
        "constructions": builders,
        "module_functions": sorted(owned) if isinstance(owned, list) else owned,
        "factory_tool": str(factory_root / RECORD_CONSTRUCTION_TOOL),
    }
    if not isinstance(module, str) or not builders:
        problems.append("rules.record_construction_backend names no builders module or no constructions")
    elif not isinstance(owned, list) or sorted(owned) != builders:
        problems.append(f"module_functions.{module} is not exactly the constructions keys")
    else:
        elsewhere = sorted(
            name for other, names in functions.items() if other != module and isinstance(names, list)
            for name in names if name in builders
        )
        if elsewhere:
            problems.append(f"builders also owned by another module: {', '.join(elsewhere)}")
    try:
        tree = ast.parse((factory_root / RECORD_CONSTRUCTION_TOOL).read_text(encoding="utf-8"))
        factory_rule = _factory_literal(tree, "RULE_KEY")
        factory_emitter = _factory_literal(tree, "EMITTER")
    except FileNotFoundError:
        problems.append(f"target Factory has no {RECORD_CONSTRUCTION_TOOL}")
    except (OSError, SyntaxError, ValueError, MemoryError, RecursionError) as exc:
        evidence["error"] = str(exc)
        problems.append(f"{RECORD_CONSTRUCTION_TOOL} declares RULE_KEY/EMITTER in a form admission cannot read")
    else:
        evidence["factory_emitter"] = factory_emitter
        if factory_rule != RECORD_CONSTRUCTION_RULE or factory_emitter != emitter:
            problems.append(f"the target Factory emitter does not emit {emitter!r} for rules.{RECORD_CONSTRUCTION_RULE}")
    if problems:
        return AdmissionCheck("FA023", CHECK_BLOCK, "; ".join(problems) + ".", evidence)
    return AdmissionCheck(
        "FA023", CHECK_PASS,
        "The record builders module owns exactly the declared constructions, and the target Factory emits them.",
        evidence,
    )


def _factory_toolchain_check(factory_root: Path) -> AdmissionCheck:
    metadata = git_metadata(factory_root)
    required = [
        factory_root / "SPEC_STANDARD.md",
        factory_root / "tools/validate_spec.py",
        factory_root / "tools/run_spec_inspector_preflight.py",
        factory_root / "tools/normalize_spec.py",
        factory_root / "tools/build_local_spec.py",
        factory_root / "tools/data_code_seam.py",
        factory_root / "tools/bootstrap_project.py",
        factory_root / "project_index/structure.json",
    ]
    fingerprints = {
        str(path.relative_to(factory_root)): _sha256_file(path)
        for path in required
        if path.is_file()
    }
    status = CHECK_BLOCK if metadata.get("dirty") else CHECK_PASS
    summary = (
        "Factory checkout is dirty; commit or clean the admission toolchain before handoff."
        if status == CHECK_BLOCK
        else "Factory admission toolchain is clean and fingerprinted."
    )
    return AdmissionCheck(
        "FA008", status, summary, {"git": metadata, "fingerprints": fingerprints}
    )


def check(
    *,
    workbench_root: Path,
    source: Path,
    project: str,
    factory_root: Path,
    case_root: Path | None = None,
    update_existing: bool = False,
    allow_dirty_source: bool = False,
    source_git: dict[str, Any] | None = None,
) -> dict[str, Any]:
    workbench_root = workbench_root.resolve()
    source = source.resolve()
    factory_root = factory_root.resolve()
    case_root = case_root.resolve() if case_root is not None else None
    metadata = source_git if source_git is not None else git_metadata(workbench_root)
    source_spec = _load_json(source)
    source_standard_version = source_spec.get("standard_version") if isinstance(source_spec, dict) else None
    checks: list[AdmissionCheck] = [
        _source_clean_check(metadata, allow_dirty_source),
        _target_identity_check(case_root, project),
        _review_check(case_root),
        _assembly_check(case_root, factory_root),
        _standard_check(workbench_root, factory_root),
        _language_check(source),
        _factory_standard_version_check(factory_root, source_standard_version),
        _standard_backend_contracts_check(factory_root, source_spec),
        _record_builders_check(factory_root, source_spec),
        _implementation_obligations_check(source),
        _runtime_persistence_check(source_spec, case_root),
        _runtime_carrier_check(source_spec),
        _external_contract_check(case_root),
        _closure_gaps_check(case_root),
        _projection_drift_check(case_root),
        _imports_closure_check(case_root, factory_root),
        _behavior_checks_check(case_root),
        _notes_data_lint_check(case_root),
    ]
    import design_model_cards as cards
    model_case = case_root or source.parent
    if cards.required(model_case):
        try:
            cards.verify(model_case)
        except (OSError, ValueError) as exc:
            checks.append(AdmissionCheck("FA026", CHECK_BLOCK, f"State 1 cards: {exc}", {}))
        else:
            checks.append(AdmissionCheck("FA026", CHECK_PASS, "State 1 matches the model cards.", {}))
    validation_check, validation_report = _factory_validation_check(factory_root, source)
    inspector_check, inspector_report = _factory_inspector_check(
        factory_root, project, source
    )
    checks.extend([
        validation_check,
        inspector_check,
        _factory_slices_check(factory_root, source, case_root, project),
        _question_rounds_check(case_root, factory_root),
        semantic_check(case_root),
        _target_check(factory_root, project, source, update_existing),
        _factory_toolchain_check(factory_root),
    ])
    blocks = sum(item.status == CHECK_BLOCK for item in checks)
    warnings = sum(item.status == CHECK_BLOCK for item in checks)
    passes = sum(item.status == CHECK_PASS for item in checks)
    return {
        "schema_version": REPORT_SCHEMA,
        "stage": "9",
        "status": "READY_TO_EXPORT" if blocks == 0 else "BLOCKED",
        "ready": blocks == 0,
        "project": project,
        "admission_target": {
            "case": case_root.name if case_root is not None else None,
            "case_path": str(case_root) if case_root is not None else None,
            "factory_project": project,
            "factory_project_path": str(factory_root / "projects" / project),
        },
        "source": {
            "path": str(source),
            "sha256": _sha256_file(source),
            "standard_version": source_standard_version,
            "git": metadata,
        },
        "factory_root": str(factory_root),
        "summary": {
            "checks": len(checks),
            "passes": passes,
            "blocks": blocks,
            "warnings": warnings,
        },
        "checks": [item.to_dict() for item in checks],
        "factory_validation": validation_report,
        "factory_inspector": inspector_report,
        "author_guidance": question_rounds.author_guidance(factory_return=True) if blocks else [],
    }
