"""A clean Factory worktree for one export (export_to_factory.py --fresh-worktree).

Admission refuses a dirty Factory checkout (FA008), and the main checkout is
rarely clean: a failed deploy leaves product files, other lines leave their
work. Exports were therefore made by hand from a worktree of origin/main
(client-portal 2026-12-02: ``code_factory_worktrees/client-portal-export`` on
``agent/client-portal-export``), created before and removed after.

``create`` fetches the base branch and adds a worktree of it on a new branch
beside the main checkout, under ``code_factory_worktrees/``; ``remove`` takes
both away again. Nothing existing is reused or overwritten: a path or branch
that already exists is an error naming it.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

WORKTREES_DIR = "code_factory_worktrees"


class WorktreeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Worktree:
    main: Path       # the checkout the worktree belongs to
    path: Path
    branch: str
    base: str        # e.g. origin/main
    head: str        # the base commit the worktree starts from


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def _must(root: Path, *args: str) -> str:
    done = _git(root, *args)
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        raise WorktreeError(f"git {' '.join(args)} failed in {root}: {detail}")
    return done.stdout.strip()


def names(project: str, source_commit: str | None) -> tuple[str, str]:
    """(directory name, branch) for an export of ``project`` from ``source_commit``."""
    suffix = (source_commit or "uncommitted")[:8]
    return f"{project}-export-{suffix}", f"agent/{project}-export-{suffix}"


def create(main: Path, project: str, source_commit: str | None, base: str = "origin/main",
           parent: Path | None = None) -> Worktree:
    """Fetch ``base`` and add a worktree of it on a new branch; refuse anything that exists."""
    main = main.resolve()
    remote, _, ref = base.partition("/")
    if not ref:
        raise WorktreeError(f"--factory-base must be <remote>/<branch>, got {base!r}")
    _must(main, "fetch", remote, ref)
    head = _must(main, "rev-parse", "--verify", f"{base}^{{commit}}")
    directory, branch = names(project, source_commit)
    path = (parent or main.parent / WORKTREES_DIR).resolve() / directory
    if path.exists():
        raise WorktreeError(f"{path} already exists: commit or remove the earlier export worktree first")
    if _git(main, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode == 0:
        raise WorktreeError(f"branch {branch} already exists in {main}: an export of this source was made; "
                            "remove it or export another commit")
    path.parent.mkdir(parents=True, exist_ok=True)
    _must(main, "worktree", "add", "-b", branch, str(path), head)
    return Worktree(main=main, path=path, branch=branch, base=base, head=head)


def remove(worktree: Worktree) -> None:
    """Remove the worktree and its branch (a failed export or a check leaves nothing)."""
    _git(worktree.main, "worktree", "remove", "--force", str(worktree.path))
    _git(worktree.main, "worktree", "prune")
    _git(worktree.main, "branch", "-D", worktree.branch)
    try:
        worktree.path.parent.rmdir()  # only when no other export worktree is left there
    except OSError:
        pass


def next_steps(worktree: Worktree, project: str) -> list[str]:
    """What the author does with a successful export."""
    return [
        f"Factory worktree: {worktree.path} (branch {worktree.branch}, from {worktree.base} {worktree.head[:8]})",
        "next: review, commit and push the export, then open its pull request:",
        f"  git -C {worktree.path} add projects/{project}",
        f"  git -C {worktree.path} commit -m \"{project}: accept the Workbench spec\"",
        f"  git -C {worktree.path} push -u origin {worktree.branch}",
        f"after the merge: git -C {worktree.main} worktree remove {worktree.path} "
        f"&& git -C {worktree.main} branch -D {worktree.branch}",
    ]
