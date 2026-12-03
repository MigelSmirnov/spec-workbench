#!/usr/bin/env python3
"""Export an accepted Workbench specification into a sibling Code Factory.

The export is intentionally blocked unless the Workbench and Factory copies of
SPEC_STANDARD.md are byte-identical and the Factory's canonical validator
accepts the source specification. Provenance is written beside generated working
artifacts, never into global_spec.json. A case may additionally declare
semantic-closed runtime acceptance tests for byte-exact handoff to the Factory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from factory_admission_workbench import check as check_factory_admission
from notes_workbench import propagation as notes_propagation
import semantic_test_subject
import factory_binding
import verification_impact
import factory_worktree

HANDOFF_SCHEMA = "spec_workbench_handoff.v1"
SEMANTIC_EXPORT_SCHEMA = "spec_workbench_semantic_test_export.v1"
SEMANTIC_EXPORT_MANIFEST = "71_semantic_test_export.json"
PROJECT_RE = re.compile(r"^[A-Za-z0-9_-]+$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def canonical_spec_sha(spec: object) -> str:
    payload = json.dumps(spec, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def git_value(root: Path, *args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=False)
    value = result.stdout.strip()
    return value if result.returncode == 0 and value else None


def git_metadata(root: Path) -> dict[str, Any]:
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=root, text=True, capture_output=True, check=False)
    return {
        "commit": git_value(root, "rev-parse", "HEAD"),
        "branch": git_value(root, "branch", "--show-current"),
        "remote": git_value(root, "remote", "get-url", "origin"),
        "dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None,
    }


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"required file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid JSON: {path}: {exc}") from exc


ACCEPTED_DIR = "specs/accepted"


def path_free(value: Any, roots: list[Path]) -> Any:
    """The value with every string path under one of `roots` made relative to it."""
    if isinstance(value, dict):
        return {key: path_free(item, roots) for key, item in value.items()}
    if isinstance(value, list):
        return [path_free(item, roots) for item in value]
    if isinstance(value, str):
        for root in roots:
            text = str(root.resolve())
            if value == text:
                return "."
            if value.startswith(text + "/"):
                return value[len(text) + 1:]
    return value


def write_json_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def require_factory(factory_root: Path) -> dict[str, Path]:
    required = {
        "standard": factory_root / "SPEC_STANDARD.md",
        "validator": factory_root / "tools" / "validate_spec.py",
        "bootstrap": factory_root / "tools" / "bootstrap_project.py",
        "delta": factory_root / "tools" / "project_spec_delta.py",
        "structure": factory_root / "project_index" / "structure.json",
    }
    missing = [str(path) for path in required.values() if not path.is_file()]
    if missing:
        raise SystemExit("factory checkout is incomplete; missing: " + ", ".join(missing))
    return required


def resolve_spec(workbench_root: Path, case: str | None, spec: Path | None) -> Path:
    if case:
        if not PROJECT_RE.fullmatch(case):
            raise SystemExit("case must contain only letters, numbers, underscores, or hyphens")
        source = workbench_root / "examples" / case / "global_spec.json"
    elif spec:
        source = spec if spec.is_absolute() else workbench_root / spec
    else:
        raise SystemExit("one of --case or --spec is required")
    source = source.resolve()
    if not source.is_file():
        raise SystemExit(f"source specification not found: {source}")
    if not source.is_relative_to(workbench_root.resolve()):
        raise SystemExit("source specification must be inside the Workbench checkout")
    return source


def run_factory_validator(validator: Path, source: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="spec-workbench-") as temp_dir:
        report_path = Path(temp_dir) / "validation.json"
        result = subprocess.run([sys.executable, str(validator), str(source), "--out", str(report_path), "--quiet"], text=True, capture_output=True, check=False)
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        report = load_json(report_path)
    if result.returncode not in (0, 2):
        errors = report.get("summary", {}).get("error", "unknown")
        raise SystemExit(f"factory validator rejected the source specification ({errors} errors)")
    return report


def project_paths(factory_root: Path, structure: dict[str, Any], project: str) -> dict[str, Path]:
    configured_root = Path(structure.get("root", factory_root))
    if not configured_root.is_absolute():
        configured_root = factory_root / configured_root
    if configured_root.resolve() != factory_root.resolve():
        raise SystemExit(f"factory structure root points elsewhere: {configured_root} != {factory_root}")
    project_root = factory_root / structure["projects_dir"] / project
    return {
        "root": project_root,
        "canonical": project_root / structure["files"]["global_spec"],
        "working": project_root / structure["dirs"]["working"],
    }


def project_change_scope(
    *, delta_tool: Path, project: str, previous: Path | None, source: Path
) -> dict[str, Any]:
    """Ask the Factory's canonical diff projector for an addressable Route B scope."""
    if previous is None or not previous.is_file():
        return {
            "changed_modules": ["global"],
            "changed_functions": [],
            "changed_notes": [],
            "changed_contracts": [],
            "changed_addresses": [],
            "changed_symbols_by_module": {},
            "unresolved_addresses": [],
            "removed_modules": [],
            "projection": "new_project_global",
        }
    result = subprocess.run(
        [
            sys.executable,
            str(delta_tool),
            "--project",
            project,
            "--old-spec",
            str(previous),
            "--new-spec",
            str(source),
        ],
        cwd=delta_tool.parents[1],
        text=True,
        capture_output=True,
        check=False,
    )
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit("Factory change-scope projector returned invalid JSON") from exc
    if result.returncode != 0 or report.get("status") != "pass":
        raise SystemExit(
            "Factory change-scope projection failed: "
            + str(report.get("error") or result.stderr.strip() or f"exit {result.returncode}")
        )
    unresolved = report.get("unresolved_addresses") or []
    if unresolved:
        raise SystemExit(
            "Factory change-scope projection is ambiguous; refusing narrow handoff: "
            + json.dumps(unresolved, ensure_ascii=False, sort_keys=True)
        )
    changed_modules = report.get("changed_modules") or []
    if load_json(previous) != load_json(source) and not changed_modules:
        raise SystemExit("Factory change-scope projection found a non-empty diff without an owner")
    report["projection"] = "factory_spec_delta"
    return report


def project_ever_carried(factory_root: Path, project: str, working_dir: Path) -> bool:
    """Whether any specification of the project has ridden a passing route.

    The Factory's own evidence: a passing Route B run manifest, or a
    verification run whose OTK audit is ok (``factory_state`` reads the same
    ``control_audit.json``). Both live in the checkout, untracked.
    """
    route_path = working_dir / "route_b_run_manifest.json"
    if route_path.is_file():
        try:
            if json.loads(route_path.read_text(encoding="utf-8")).get("status") == "pass":
                return True
        except (OSError, ValueError):
            pass
    for audit in sorted((factory_root / "verification_runs" / project).glob("*/artifacts/control_audit.json")):
        try:
            if json.loads(audit.read_text(encoding="utf-8")).get("audit_status") == "ok":
                return True
        except (OSError, ValueError):
            continue
    return False


def validate_artifact_cleanup(cleanup: Any, modules: list[str], *, apply: bool) -> None:
    if not isinstance(cleanup, dict) or not isinstance(cleanup.get("modules"), dict):
        raise SystemExit("Factory module artifact cleanup returned an invalid report")
    if (cleanup.get("schema_version") != 1 or cleanup.get("required") is not bool(modules)
            or set(cleanup["modules"]) != set(modules)):
        raise SystemExit("Factory module artifact cleanup does not cover the removed modules")
    if not modules:
        if cleanup.get("status") != "not_applicable":
            raise SystemExit("Factory module artifact cleanup has an invalid empty status")
        return
    statuses = []
    for module in modules:
        evidence = cleanup["modules"][module]
        paths = evidence.get("artifact_paths") if isinstance(evidence, dict) else None
        if (not isinstance(paths, list) or not paths
                or any(not isinstance(item, dict) or type(item.get("exists_after")) is not bool for item in paths)):
            raise SystemExit("Factory module artifact cleanup lacks artifact evidence for " + module)
        status = "incomplete" if any(item["exists_after"] for item in paths) else "complete"
        if evidence.get("status") != status:
            raise SystemExit("Factory module artifact cleanup has inconsistent module status")
        statuses.append(status)
    expected = "incomplete" if "incomplete" in statuses else "complete"
    if cleanup.get("status") != expected:
        raise SystemExit("Factory module artifact cleanup has inconsistent overall status")
    if apply and expected != "complete":
        raise SystemExit("Factory module artifact cleanup is incomplete; refusing accepted lineage")


def remove_module_artifacts(
    factory_root: Path, structure: dict[str, Any], project: str,
    modules: list[str], *, apply: bool,
) -> dict[str, Any]:
    """Use the target Factory's cleanup owner, in its own import environment."""
    if not modules:
        return {"schema_version": 1, "required": False,
                "status": "not_applicable", "modules": {}}
    request = {
        "structure": {**structure, "root": str(factory_root)}, "project": project,
        "operations": [{"op": "remove_module", "module": name} for name in modules],
        "apply": apply,
    }
    result = subprocess.run(
        [sys.executable, "-c",
         "import json, sys; from spec_ops_apply import remove_module_artifacts; "
         "print(json.dumps(remove_module_artifacts(**json.load(sys.stdin))))"],
        cwd=factory_root, input=json.dumps(request), text=True, capture_output=True, check=False,
    )
    try:
        cleanup = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit("Factory module artifact cleanup returned no valid report: " + result.stderr.strip()) from exc
    if result.returncode != 0:
        raise SystemExit("Factory module artifact cleanup failed: " + result.stderr.strip())
    validate_artifact_cleanup(cleanup, modules, apply=apply)
    return cleanup


def owe_global_until_carried(change_scope: dict[str, Any], carried: bool) -> dict[str, Any]:
    """A project no passing route has ever carried owes its whole surface.

    One export records the delta from the previous accepted specification,
    and carry_pending_scope unions one pending manifest; neither recovers a
    scope lost earlier in the chain. Cabinet Kernel (2026-10-10): six exports,
    the first `global`, none carried by a passing Route B; from the second on
    each recorded only its own delta, Route B regenerated and deployed eight of
    fifteen modules, and every witness failed on the modules never deployed.
    Until some specification of the project has passed, the scope is global.
    """
    if carried or change_scope.get("changed_modules") == ["global"]:
        return change_scope
    owed = dict(change_scope)
    owed["changed_modules"] = ["global"]
    owed["projection"] = "uncarried_project_global"
    return owed


def carry_pending_scope(
    change_scope: dict[str, Any], working_dir: Path, previous_canonical_sha: str | None
) -> dict[str, Any]:
    """Union the scope of an accepted manifest no passing route has carried.

    One handoff records one delta. When the previous accepted specification
    never rode a passing Route B, its regeneration scope is still owed, and a
    narrow new manifest would silently drop it; the union holds until a
    passing route has carried the previous spec (the same rule the factory's
    own spec-ops manifests follow).
    """
    manifest_path = working_dir / "spec_editor_manifest.json"
    if not manifest_path.is_file() or not previous_canonical_sha:
        return change_scope
    try:
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return change_scope
    if not previous.get("accepted") or previous.get("status") != "pass":
        return change_scope
    previous_after = (previous.get("outputs") or {}).get("base_spec_sha256_after")
    if previous_after != previous_canonical_sha:
        return change_scope
    route_path = working_dir / "route_b_run_manifest.json"
    if route_path.is_file():
        try:
            route = json.loads(route_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            route = {}
        if route.get("status") == "pass" and route.get("accepted_spec_sha256") == previous_after:
            return change_scope
    summary = previous.get("change_summary") or {}
    carried = dict(change_scope)
    for key in (
        "changed_modules", "changed_addresses", "changed_functions",
        "changed_notes", "changed_contracts", "retired_unconsumed_addresses",
        "removed_modules",
    ):
        mine = [str(item) for item in (change_scope.get(key) or [])]
        theirs = [str(item) for item in (summary.get(key) or [])]
        united = sorted(set(mine) | set(theirs))
        if key == "changed_modules" and "global" in united:
            united = ["global"]
        carried[key] = united
    symbols = {
        str(module): sorted({str(sym) for sym in syms})
        for module, syms in (change_scope.get("changed_symbols_by_module") or {}).items()
        if isinstance(syms, list)
    }
    for module, syms in (summary.get("changed_symbols_by_module") or {}).items():
        if not isinstance(syms, list):
            continue
        merged = set(symbols.get(str(module), [])) | {str(sym) for sym in syms}
        symbols[str(module)] = sorted(merged)
    carried["changed_symbols_by_module"] = symbols
    return carried


def semantic_export_plan(source: Path, case: str | None) -> tuple[Path, dict[str, Any]] | None:
    if not case:
        return None
    case_root = source.parent
    manifest_path = case_root / SEMANTIC_EXPORT_MANIFEST
    if not manifest_path.is_file():
        return None
    manifest = load_json(manifest_path)
    if manifest.get("schema_version") != SEMANTIC_EXPORT_SCHEMA:
        raise SystemExit(f"unsupported semantic export manifest schema: {manifest_path}")
    if manifest.get("status") != "semantic_closed":
        raise SystemExit("semantic test export manifest exists but is not semantic_closed")
    flows = manifest.get("flows")
    if not isinstance(flows, list) or not flows:
        raise SystemExit("semantic test export manifest must declare at least one flow")
    seen: set[str] = set()
    for item in flows:
        relative = item.get("path") if isinstance(item, dict) else None
        if not isinstance(relative, str) or not relative:
            raise SystemExit("semantic test export flow has no path")
        source_test = (case_root / relative).resolve()
        if not source_test.is_relative_to(case_root.resolve()) or not source_test.is_file():
            raise SystemExit(f"semantic test source is missing or escapes case root: {relative}")
        if relative in seen:
            raise SystemExit(f"duplicate semantic test path in export manifest: {relative}")
        seen.add(relative)
        subject_errors = semantic_test_subject.subject_errors(item, case_root)
        if subject_errors:
            raise SystemExit(subject_errors[0])
    return manifest_path, manifest


def export_semantic_tests(plan: tuple[Path, dict[str, Any]] | None, project_root: Path, update_existing: bool) -> dict[str, Any] | None:
    if plan is None:
        return None
    manifest_path, manifest = plan
    case_root = manifest_path.parent
    target_root = project_root / manifest.get("target_dir", "tests/semantic")
    copied: list[dict[str, str]] = []
    for item in manifest["flows"]:
        relative = item["path"]
        source_test = (case_root / relative).resolve()
        source_dir = manifest.get("source_dir", "tests/semantic").rstrip("/") + "/"
        if not relative.startswith(source_dir):
            raise SystemExit(f"semantic test path is outside declared source_dir: {relative}")
        target_relative = relative[len(source_dir):]
        target_test = (target_root / target_relative).resolve()
        if not target_test.is_relative_to(project_root.resolve()):
            raise SystemExit(f"semantic test target escapes Factory project: {target_test}")
        source_sha = sha256_file(source_test)
        if target_test.exists():
            target_sha = sha256_file(target_test)
            if target_sha != source_sha and not update_existing:
                raise SystemExit(f"semantic test differs in Factory; pass --update-existing to replace: {target_test}")
        target_test.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_test, target_test)
        target_sha = sha256_file(target_test)
        if target_sha != source_sha:
            raise SystemExit(f"semantic test copy verification failed: {target_test}")
        copied.append({
            **semantic_test_subject.subject(item),
            "source_path": str(source_test.relative_to(case_root)),
            "target_path": str(target_test.relative_to(project_root)),
            "sha256": source_sha,
        })
    return {
        "schema_version": manifest["schema_version"],
        "status": manifest["status"],
        "source_manifest_path": str(manifest_path.relative_to(case_root)),
        "runtime_binding": manifest.get("runtime_binding"),
        "factory_execution_verified": False,
        "files": copied,
    }


def stage9_lineage_manifest(
    *,
    project: str,
    source_sha: str,
    source_commit: str | None,
    standard_version: int,
    codec_coverage: dict[str, Any],
    started_at: str,
    base_spec_path: Path,
    base_spec_sha_before: str | None,
    base_spec_sha_after: str,
    admission_path: Path,
    validation_path: Path,
    handoff_path: Path,
    change_scope: dict[str, Any],
) -> dict[str, Any]:
    identity = source_commit[:16] if source_commit else source_sha[:16]
    # the Factory's OTK lineage gate requires every accepted-lineage artifact
    # (base, normalized, editor manifest, deploy, handoff) to record the
    # SPEC_STANDARD revision of the accepted base spec
    standard_version = json.loads(base_spec_path.read_text(encoding="utf-8")).get("standard_version")
    removed_modules = change_scope.get("removed_modules", [])
    cleanup = change_scope.get("artifact_cleanup")
    if cleanup is None and not removed_modules:
        cleanup = {"schema_version": 1, "required": False, "status": "not_applicable", "modules": {}}
    validate_artifact_cleanup(cleanup, removed_modules, apply=True)
    return {
        "schema_version": 1,
        "standard_version": standard_version,
        "project": project,
        "spec_editor_run_id": f"{project}-spec-workbench-{identity}",
        "spec_patch_id": f"{project}-spec-workbench-handoff-{source_sha[:16]}",
        "started_at": started_at,
        "finished_at": utc_now(),
        "status": "pass",
        "verdict": "PASS",
        "accepted": True,
        "producer": {
            "entrypoint": "tools/export_to_factory.py",
            "route": "spec_workbench_stage9",
            "mode": "external_canonical_handoff",
            "source": "spec_workbench",
            "argv": sys.argv,
        },
        "scope": {
            "module": "global" if change_scope.get("changed_modules") == ["global"] else "projected",
            "allow_functions": [],
            "allow_notes": [],
            "forbid_contract_edits": False,
            "allowed_ops": ["accept_external_canonical_spec"],
        },
        "inputs": {
            "base_spec_path": str(base_spec_path),
            "base_spec_sha256_before": base_spec_sha_before,
            "source_spec_sha256": source_sha,
            "source_commit": source_commit,
            "standard_version": standard_version,
            "codec_coverage": codec_coverage,
            "change_scope_projection": change_scope.get("projection"),
        },
        "outputs": {
            "base_spec_sha256_after": base_spec_sha_after,
            "factory_admission_path": str(admission_path),
            "factory_validation_path": str(validation_path),
            "spec_workbench_handoff_path": str(handoff_path),
        },
        "change_summary": {
            "diff_non_empty": bool(change_scope.get("changed_modules") or change_scope.get("changed_addresses")),
            "lineage_adoption": True,
            "changed_modules": change_scope.get("changed_modules", []),
            "changed_functions": change_scope.get("changed_functions", []),
            "changed_notes": change_scope.get("changed_notes", []),
            "changed_contracts": change_scope.get("changed_contracts", []),
            "changed_addresses": change_scope.get("changed_addresses", []),
            "changed_symbols_by_module": change_scope.get("changed_symbols_by_module", {}),
            "unresolved_addresses": change_scope.get("unresolved_addresses", []),
            "retired_unconsumed_addresses": change_scope.get("retired_unconsumed_addresses", []),
            "applied_count": 1,
            "no_op_count": 0,
            "errors_count": 0,
            "removed_modules": removed_modules,
            "artifact_cleanup": cleanup,
        },
        "findings": [],
    }


def main() -> int:
    export_started_at = utc_now()
    workbench_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--case", help="Case name under examples/")
    source_group.add_argument("--spec", type=Path, help="Explicit global_spec.json path")
    parser.add_argument("--workbench-root", type=Path, help="Actual Workbench checkout containing the source case")
    parser.add_argument("--project", required=True, help="Target project under Factory projects/")
    parser.add_argument("--factory-root", type=Path, help="Explicit Code Factory checkout (or SPEC_WORKBENCH_FACTORY_ROOT)")
    parser.add_argument("--update-existing", action="store_true", help="Explicitly replace an existing project's canonical specification and differing semantic tests")
    parser.add_argument("--allow-dirty-source", action="store_true", help="Allow a non-reproducible export from a dirty Workbench checkout")
    parser.add_argument("--check", action="store_true", help="Run the Stage 9 admission gate without modifying Factory")
    parser.add_argument("--fresh-worktree", action="store_true",
                        help="Export into a new worktree of --factory-base beside the Factory checkout "
                             "(kept for commit and pull request; removed after --check or a failure)")
    parser.add_argument("--factory-base", default="origin/main",
                        help="Base of --fresh-worktree, <remote>/<branch> (default origin/main)")
    args = parser.parse_args()
    if args.workbench_root is not None:
        workbench_root = args.workbench_root.resolve()
        if not (workbench_root / "PROJECT_INDEX.json").is_file():
            raise SystemExit("--workbench-root must be a Workbench checkout")

    if not PROJECT_RE.fullmatch(args.project):
        raise SystemExit("project must contain only letters, numbers, underscores, or hyphens")

    try:
        factory_root = factory_binding.require(args.factory_root)
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    if not args.fresh_worktree:
        return _export(args, workbench_root, factory_root, export_started_at)
    try:
        worktree = factory_worktree.create(factory_root, args.project,
                                           git_metadata(workbench_root).get("commit"), args.factory_base)
    except factory_worktree.WorktreeError as exc:
        raise SystemExit(str(exc)) from exc
    print(f"fresh Factory worktree: {worktree.path} ({worktree.base} {worktree.head[:8]})", file=sys.stderr)
    keep = False
    try:
        status = _export(args, workbench_root, worktree.path, export_started_at)
        keep = status == 0 and not args.check
    finally:
        if keep:
            for line in factory_worktree.next_steps(worktree, args.project):
                print(line)
        else:
            factory_worktree.remove(worktree)
            print(f"removed the fresh Factory worktree {worktree.path} and branch {worktree.branch}",
                  file=sys.stderr)
    return status


def _export(args: argparse.Namespace, workbench_root: Path, factory_root: Path, export_started_at: str) -> int:
    required = require_factory(factory_root)
    source = resolve_spec(workbench_root, args.case, args.spec)
    semantic_plan = semantic_export_plan(source, args.case)
    source_spec = load_json(source)
    if not isinstance(source_spec, dict):
        raise SystemExit("source specification must contain a JSON object")
    standard_version = source_spec.get("standard_version")
    if not isinstance(standard_version, int) or isinstance(standard_version, bool):
        raise SystemExit("source specification has no valid standard_version")

    # 80_notes.md is authored separately from global_spec.json.  Refuse export
    # when the canonical note surface is stale; otherwise Factory can receive
    # an older behavior contract even though the Notes Workbench is green.
    notes_path = source.parent / "80_notes.md"
    if notes_path.is_file():
        # Use the current authored text as the comparison base so export also
        # works for a freshly created/uncommitted Workbench case.
        propagation = notes_propagation.propagate(
            source.parent,
            base_text=notes_path.read_text(encoding="utf-8"),
            write=False,
        )
        if not propagation.get("ready", False):
            blockers = [
                item.get("message", item.get("code", "unknown note propagation blocker"))
                for item in propagation.get("findings", [])
                if item.get("severity") == "block"
            ]
            detail = "; ".join(blockers) if blockers else "canonical notes are not synchronized"
            raise SystemExit("Workbench note propagation blocked export: " + detail)

    workbench_git = git_metadata(workbench_root)
    admission = check_factory_admission(
        workbench_root=workbench_root,
        source=source,
        project=args.project,
        factory_root=factory_root,
        case_root=source.parent if args.case else None,
        update_existing=args.update_existing,
        allow_dirty_source=args.allow_dirty_source,
        source_git=workbench_git,
    )
    codec_coverage = admission.get("codec_coverage")
    if not isinstance(codec_coverage, dict):
        raise SystemExit("Factory admission did not return codec coverage evidence")
    structure = load_json(required["structure"])
    paths = project_paths(factory_root, structure, args.project)
    change_scope = project_change_scope(
        delta_tool=required["delta"],
        project=args.project,
        previous=paths["canonical"] if paths["canonical"].is_file() else None,
        source=source,
    )
    previous_spec = load_json(paths["canonical"]) if paths["canonical"].is_file() else {}
    # Delta projection describes affected scope; removals are an exact comparison
    # of accepted module ownership, even when the projector omits them.
    change_scope["removed_modules"] = sorted(
        set(previous_spec.get("module_functions", {})) - set(source_spec.get("module_functions", {}))
    )
    change_scope = carry_pending_scope(
        change_scope,
        paths["working"],
        sha256_file(paths["canonical"]) if paths["canonical"].is_file() else None,
    )
    # A module reintroduced since an uncarried export must never be cleaned.
    change_scope["removed_modules"] = sorted(
        set(change_scope.get("removed_modules", [])) - set(source_spec.get("module_functions", {}))
    )
    change_scope = owe_global_until_carried(
        change_scope, project_ever_carried(factory_root, args.project, paths["working"])
    )
    admission["projected_change_scope"] = change_scope
    # advice, never a gate: the Factory's verification files that name what this export changes
    impact = verification_impact.impact(factory_root, args.project, paths["root"],
                                        previous_spec if isinstance(previous_spec, dict) else {}, source_spec)
    if args.check:
        change_scope["artifact_cleanup"] = remove_module_artifacts(
            factory_root, structure, args.project, change_scope["removed_modules"], apply=False,
        )
        print(json.dumps({**admission, "verification_impact": impact}, ensure_ascii=False, indent=2,
                         sort_keys=True))
        for line in verification_impact.summary_lines(impact):
            print(line, file=sys.stderr)
        return 0 if admission["ready"] else 1
    if not admission["ready"]:
        blockers = [
            item["summary"] for item in admission["checks"] if item["status"] == "BLOCK"
        ]
        raise SystemExit("Factory admission blocked: " + "; ".join(blockers)
                         + "".join("\nauthor: " + line for line in admission.get("author_guidance") or []))

    # the standard and its quick index, as FA004 compares them
    for name in ("SPEC_STANDARD.md", "SPEC_STANDARD_INDEX.md"):
        workbench_sha = sha256_file(workbench_root / "skills" / "spec-authoring" / name)
        factory_sha = sha256_file(required["standard"].with_name(name))
        if workbench_sha != factory_sha:
            raise SystemExit(f"{name.removesuffix('.md')} mismatch: update or pin both repositories before exporting "
                             f"(workbench={workbench_sha}, factory={factory_sha})")
    workbench_standard_sha = sha256_file(workbench_root / "skills" / "spec-authoring" / "SPEC_STANDARD.md")
    factory_standard_sha = sha256_file(required["standard"])

    validation_report = admission["factory_validation"]
    if not isinstance(validation_report, dict):
        raise SystemExit("Factory admission did not return a canonical validation report")
    expected_validator_sha = canonical_spec_sha(source_spec)
    if validation_report.get("spec_sha") != expected_validator_sha:
        raise SystemExit("factory validation report is not bound to the source specification")

    base_spec_sha_before = sha256_file(paths["canonical"]) if paths["canonical"].is_file() else None
    # Resolve the Factory helper before replacing the canonical spec. Preview
    # may be incomplete (artifacts still exist); it must not mutate anything.
    remove_module_artifacts(factory_root, structure, args.project,
                            change_scope["removed_modules"], apply=False)
    command = [sys.executable, str(required["bootstrap"]), "--project", args.project, "--spec", str(source)]
    if args.update_existing:
        command.extend(["--allow-existing", "--force-spec"])
    bootstrap = subprocess.run(command, cwd=factory_root, check=False)
    if bootstrap.returncode != 0:
        raise SystemExit(f"factory bootstrap failed with exit code {bootstrap.returncode}")

    if not paths["canonical"].is_file():
        raise SystemExit(f"factory did not create the canonical spec: {paths['canonical']}")
    source_sha = sha256_file(source)
    canonical_sha = sha256_file(paths["canonical"])
    canonical_spec = load_json(paths["canonical"])
    canonical_semantic_sha = canonical_spec_sha(canonical_spec)
    if canonical_spec != source_spec or canonical_semantic_sha != expected_validator_sha:
        raise SystemExit("canonical Factory specification differs semantically from the validated source")
    if not isinstance(canonical_spec, dict) or canonical_spec.get("standard_version") != standard_version:
        raise SystemExit("canonical Factory specification does not preserve source standard_version")

    change_scope["artifact_cleanup"] = remove_module_artifacts(
        factory_root, structure, args.project, change_scope["removed_modules"], apply=True,
    )
    semantic_handoff = export_semantic_tests(semantic_plan, paths["root"], args.update_existing)
    validation_path = paths["working"] / "spec_workbench_validation.json"
    write_json_atomic(validation_path, validation_report)
    admission_path = paths["working"] / "spec_workbench_factory_admission.json"
    exported_admission = dict(admission)
    exported_admission["status"] = "EXPORTED"
    exported_admission["ready"] = True
    write_json_atomic(admission_path, exported_admission)
    factory_git = git_metadata(factory_root)
    manifest = {
        "schema_version": HANDOFF_SCHEMA,
        "project": args.project,
        "exported_at": utc_now(),
        "codec_coverage": codec_coverage,
        "source": {
            "case": args.case,
            "path": str(source.relative_to(workbench_root)) if source.is_relative_to(workbench_root) else str(source),
            "spec_sha256": source_sha,
            "canonical_spec_sha": expected_validator_sha,
            "standard_version": standard_version,
            "standard_sha256": workbench_standard_sha,
            **workbench_git,
        },
        "factory": {
            "canonical_spec_path": str(paths["canonical"].relative_to(factory_root)),
            "canonical_spec_sha256": canonical_sha,
            "canonical_spec_sha": canonical_semantic_sha,
            "standard_version": standard_version,
            "standard_sha256": factory_standard_sha,
            "commit": factory_git["commit"],
            "validation_report_path": str(validation_path.relative_to(factory_root)),
            "admission_report_path": str(admission_path.relative_to(factory_root)),
            "admission_status": exported_admission["status"],
            "validation_status": validation_report.get("status"),
            "validation_spec_sha": validation_report.get("spec_sha"),
            "semantic_tests": semantic_handoff,
        },
    }
    manifest_path = paths["working"] / "spec_workbench_handoff.json"
    lineage_path = paths["working"] / "spec_editor_manifest.json"
    manifest["factory"]["accepted_lineage_manifest_path"] = str(lineage_path.relative_to(factory_root))
    write_json_atomic(manifest_path, manifest)
    lineage = stage9_lineage_manifest(
        project=args.project,
        source_sha=source_sha,
        source_commit=workbench_git.get("commit"),
        standard_version=standard_version,
        codec_coverage=codec_coverage,
        started_at=export_started_at,
        base_spec_path=paths["canonical"],
        base_spec_sha_before=base_spec_sha_before,
        base_spec_sha_after=canonical_sha,
        admission_path=admission_path,
        validation_path=validation_path,
        handoff_path=manifest_path,
        change_scope=change_scope,
    )
    write_json_atomic(lineage_path, lineage)
    recorded_sha = lineage["outputs"]["base_spec_sha256_after"]
    if recorded_sha != sha256_file(paths["canonical"]):
        raise SystemExit("accepted Stage 9 lineage does not cover the canonical Factory spec")
    if lineage["inputs"].get("standard_version") != standard_version:
        raise SystemExit("accepted Stage 9 lineage does not cover the source standard_version")
    if lineage["inputs"].get("codec_coverage") != codec_coverage:
        raise SystemExit("accepted Stage 9 lineage does not cover source codec evidence")

    # The files that prove acceptance also go, with this machine's checkout
    # roots removed from their paths, to the tracked specs/accepted/ beside the
    # canonical spec: specs/working/ is git-ignored, and every Factory checkout
    # that pulls the spec must hold its acceptance too (the Factory's
    # factory_control/accepted_lineage.py materializes it before Route B).
    accepted_dir = paths["root"] / ACCEPTED_DIR
    for working_file in (lineage_path, manifest_path, validation_path, admission_path):
        payload = json.loads(working_file.read_text(encoding="utf-8"))
        write_json_atomic(accepted_dir / working_file.name, path_free(payload, [factory_root, workbench_root]))

    print(f"exported spec: {source}")
    print(f"canonical spec: {paths['canonical']}")
    if semantic_handoff:
        print(f"semantic tests: {len(semantic_handoff['files'])} copied byte-exact; Factory execution not verified")
    print(f"handoff manifest: {manifest_path}")
    print(f"accepted lineage: {lineage_path}")
    print(f"tracked acceptance: {accepted_dir} (commit it with the canonical spec)")
    for line in verification_impact.summary_lines(impact):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
