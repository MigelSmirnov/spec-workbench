"""Whether a case stands on the specification its Factory project has accepted.

A case branch can be older than the accepted specification: the work was exported and accepted, and the
branch was never pushed. Everything read from that branch is then sound and out of date, and an edit made on
it would take back what was accepted. This compares the two files by their Git object ids, reads history on
both sides, fetches nothing and writes nothing.

- ``same``      the case holds the accepted specification;
- ``ahead``     the accepted one is in the case's history: later design work, the ordinary state;
- ``behind``    the case's one is an earlier accepted specification: the case line is out of date;
- ``diverged``  neither side knows the other's file.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

SPEC = "global_spec.json"
STALE = frozenset({"behind", "diverged"})


def _git(root: Path, *args: str) -> str | None:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def _holds(root: Path, path: str, blob: str, *revisions: str) -> str | None:
    """The newest commit of ``revisions`` that wrote this very file at ``path``."""
    log = _git(root, "log", *revisions, "--format=commit %H", "--raw", "--no-abbrev", "-m", "--", path) or ""
    commit = None
    for line in log.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith(":") and line.split()[3] == blob:
            return commit
    return None


def _factory(explicit: Path | None) -> Path | None:
    from assembly_workbench.checks import _factory_root

    return explicit or _factory_root()


def compare(case: Path, factory_root: Path | None = None) -> dict[str, Any] | None:
    """None when there is nothing to compare: no target, no Factory, or nothing accepted yet."""
    try:
        project = json.loads((case / "90_factory_target.json").read_text(encoding="utf-8")).get("factory_project")
    except (OSError, ValueError, AttributeError):
        return None
    factory = _factory(factory_root)
    if not isinstance(project, str) or not project or factory is None or not (case / SPEC).is_file():
        return None
    accepted_path = f"projects/{project}/specs/base/{SPEC}"
    accepted = _git(factory, "rev-parse", "--verify", "--quiet", f"HEAD:{accepted_path}")
    held = _git(case, "hash-object", "--no-filters", SPEC)
    if not accepted or not held:
        return None
    result = {"factory_project": project, "factory_commit": _git(factory, "rev-parse", "HEAD"),
              "accepted_blob": accepted, "case_blob": held}
    if accepted == held:
        return {**result, "status": "same"}
    if _holds(case, SPEC, accepted, "HEAD"):
        return {**result, "status": "ahead"}
    result["status"] = "behind" if _holds(factory, accepted_path, held, "HEAD") else "diverged"
    commit = _holds(case, SPEC, accepted, "--all")
    if commit:
        names = _git(case, "for-each-ref", "--contains", commit, "--format=%(refname:short)",
                     "refs/heads", "refs/remotes") or ""
        result["accepted_is_at"] = {"commit": commit, "branches": names.splitlines()}
    return result


def line(found: dict[str, Any] | None) -> str | None:
    """What an author must read before working on this case, or None when it is in order."""
    if not found or found["status"] not in STALE:
        return None
    what = ("this case holds an earlier accepted specification" if found["status"] == "behind"
            else "this case and the accepted specification do not know each other")
    at = found.get("accepted_is_at")
    where = (f"the accepted one is at {at['commit'][:8]} ({', '.join(at['branches']) or 'no branch'}): bring it "
             "into the canonical branch first" if at else
             "no branch of this repository holds the accepted one: find where it was authored first")
    return (f"NOT THE ACCEPTED SPECIFICATION: {what} (Factory project {found['factory_project']} at "
            f"{str(found['factory_commit'])[:8]}); {where}.")
