"""Evidence from the accepted code (IMPORTS_WORKBENCH.md §8).

The Factory's own read-only report says which project symbols each module's
code names directly (``code_imports``). It runs in the Factory checkout as
factory_slice_workbench runs the Factory's tools: a subprocess, cwd at the
Factory root. Authority stays with the Factory; nothing here parses code.

- no 90_factory_target.json  -> not_applicable (a new project has no code);
- a target whose Factory project has no specification yet -> not_applicable:
  the first export creates it, so there is no accepted code to compare with;
- a target, but no Factory, a Factory that is not a git checkout, no report or
  a report without code -> unavailable, which the gate turns into a block,
  never a skip.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from imports_workbench.model import AVAILABLE, NOT_APPLICABLE, UNAVAILABLE

FACTORY_ROOT_ENV = "SPEC_WORKBENCH_FACTORY_ROOT"
REPORT_TIMEOUT_SECONDS = 600
SLICER = Path("tools") / "slicer" / "__main__.py"
STRUCTURE = Path("project_index") / "structure.json"
GIT_TIMEOUT_SECONDS = 120
DIRTY_SAMPLE = 20


def factory_root(project: Path, explicit: Path | None = None) -> tuple[Path | None, str]:
    """The Factory checkout and where it came from.

    A root the author names (--factory-root, then SPEC_WORKBENCH_FACTORY_ROOT) is
    final: when it has no slicer the evidence is unavailable, never a checkout
    found elsewhere. Only with neither is a sibling ``code_factory`` looked for.
    """
    named = Path(explicit) if explicit is not None else (
        Path(os.environ[FACTORY_ROOT_ENV]) if os.environ.get(FACTORY_ROOT_ENV) else None)
    if named is not None:
        source = "--factory-root" if explicit is not None else FACTORY_ROOT_ENV
        return (named.resolve() if (named / SLICER).is_file() else None), f"{source} {named}"
    for parent in [project, *project.parents]:
        for candidate in (parent / "code_factory", parent.parent / "code_factory"):
            if (candidate / SLICER).is_file():
                return candidate.resolve(), "sibling code_factory"
    return None, "no --factory-root, no SPEC_WORKBENCH_FACTORY_ROOT and no sibling code_factory"


def _unavailable(reason: str, **extra: Any) -> dict[str, Any]:
    return {"status": UNAVAILABLE, "reason": reason, "modules": {}, **extra}


def _project_paths(root: Path, factory_project: str) -> tuple[PurePosixPath, PurePosixPath]:
    """The project's product tree and base specification, relative to the Factory root."""
    structure = json.loads((root / STRUCTURE).read_text(encoding="utf-8"))
    project_root = PurePosixPath(structure["projects_dir"]) / factory_project
    return project_root, project_root / structure["files"]["global_spec"]


def _git(root: Path, *args: str, binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False,
                          text=not binary, timeout=GIT_TIMEOUT_SECONDS)


def _git_error(result: subprocess.CompletedProcess) -> str:
    err = result.stderr.decode("utf-8", "replace") if isinstance(result.stderr, bytes) else result.stderr
    lines = (err or "").strip().splitlines()
    return lines[-1] if lines else f"exit {result.returncode}"


def _head(root: Path) -> tuple[str | None, str]:
    """HEAD's commit and the Factory root's path inside its repository (``prefix/`` or "")."""
    try:
        result = _git(root, "rev-parse", "--verify", "HEAD^{commit}")
        prefix = _git(root, "rev-parse", "--show-prefix")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if result.returncode != 0:
        return None, _git_error(result)
    if prefix.returncode != 0:
        return None, _git_error(prefix)
    return result.stdout.strip(), prefix.stdout.strip()


def _dirty(root: Path, rel_project: PurePosixPath) -> list[str]:
    """Working-tree changes under the project: reported, never read."""
    result = _git(root, "status", "--porcelain", "--untracked-files=all", "--", f":(top){rel_project.as_posix()}")
    return [line[3:] for line in result.stdout.splitlines() if line.strip()] if result.returncode == 0 else []


def _extract_head(root: Path, commit: str, rel_project: PurePosixPath, into: Path) -> str | None:
    """Write the committed project tree of ``commit`` under ``into``; an error text or None.

    Run from the repository's top: from a subdirectory ``git archive`` keeps only that subdirectory.
    """
    top = _git(root, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return _git_error(top)
    result = _git(Path(top.stdout.strip()), "archive", "--format=tar", f"{commit}:{rel_project.as_posix()}", binary=True)
    if result.returncode != 0:
        return _git_error(result)
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        archive.extractall(into, filter="data")
    return None


def evidence(project: Path, factory_project: str | None, explicit_root: Path | None = None) -> dict[str, Any]:
    if factory_project is None:
        return {"status": NOT_APPLICABLE, "reason": "the case has no Factory target (90_factory_target.json)",
                "modules": {}}
    root, source = factory_root(project, explicit_root)
    if root is None:
        return _unavailable(f"no Factory checkout with {SLICER.as_posix()} ({source}); "
                            f"pass --factory-root or set {FACTORY_ROOT_ENV}")
    try:
        rel_project, rel_spec = _project_paths(root, factory_project)
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        return _unavailable(f"the Factory structure cannot be read: {exc}", factory_root=str(root))
    commit, prefix_or_error = _head(root)
    if commit is None:
        return _unavailable(f"the Factory at {root} is not a git checkout with a commit ({prefix_or_error}): "
                            "accepted code is the committed tree at its HEAD", factory_root=str(root))
    # git addresses paths from the repository's top; the structure gives them from the Factory root
    rel_project = PurePosixPath(prefix_or_error or ".") / rel_project
    rel_spec = PurePosixPath(prefix_or_error or ".") / rel_spec
    where = {"factory_root": str(root), "factory_commit": commit, "code_source": "HEAD"}
    if _git(root, "cat-file", "-e", f"{commit}:{rel_spec.as_posix()}").returncode != 0:
        # Before the first export there is no accepted code; the export creates the spec.
        return {"status": NOT_APPLICABLE, "modules": {}, **where,
                "reason": f"the Factory project {factory_project} has no committed specification yet "
                          f"({rel_spec} at {commit[:12]}): the first export creates it, and the code is "
                          "compared from then on"}
    dirty = _dirty(root, rel_project)
    with tempfile.TemporaryDirectory(prefix="imports-code-evidence-") as tmp:
        failure = _extract_head(root, commit, rel_project, Path(tmp))  # the project's tree, at tmp
        if failure is not None:
            return _unavailable(f"the committed project tree cannot be read: {failure}", **where)
        code_root = Path(tmp)
        spec = code_root / rel_spec.relative_to(rel_project)
        report_or_error = _report(root, spec, code_root)
    if isinstance(report_or_error, str):
        return _unavailable(report_or_error, **where)
    modules = report_or_error
    for name, module in modules.items():
        imports = module["code_imports"]
        if imports is not None and not (isinstance(imports, dict) and all(
                isinstance(p, str) and isinstance(s, list) and all(isinstance(x, str) for x in s)
                for p, s in imports.items())):
            return _unavailable(f"the Factory report's code_imports of {name} is not provider -> symbols", **where)
    found: dict[str, Any] = {
        "status": AVAILABLE,
        **where,
        "factory_project": factory_project,
        "code_root": f"{commit[:12]}:{rel_project.as_posix()}",
        # None: the module has no file in the product tree yet
        "modules": {name: m["code_imports"] for name, m in modules.items()},
    }
    if dirty:
        found["working_tree_ignored"] = {"count": len(dirty), "paths": dirty[:DIRTY_SAMPLE]}
        found["reason"] = (f"{len(dirty)} uncommitted change(s) under {rel_project} were not read: the evidence is "
                           f"the committed code at {commit[:12]}")
    return found


def _report(root: Path, spec: Path, code_root: Path) -> dict[str, Any] | str:
    """The report's modules, or why there are none."""
    command = [sys.executable, "-m", "tools.slicer", "report", "--spec", str(spec), "--code-root", str(code_root),
               "--json"]
    try:
        result = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False,
                                timeout=REPORT_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        return f"the Factory report did not finish in {REPORT_TIMEOUT_SECONDS}s"
    if result.returncode != 0:
        tail = (result.stderr or result.stdout).strip().splitlines()
        return f"the Factory report failed: {tail[-1] if tail else result.returncode}"
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        return f"the Factory report is not JSON: {exc}"
    modules = report.get("modules") if isinstance(report, dict) else None
    if not isinstance(modules, dict) or any(not isinstance(m, dict) or "code_imports" not in m
                                            for m in modules.values()):
        return "the Factory report has no code_imports (the Factory predates --code-root)"
    return modules
