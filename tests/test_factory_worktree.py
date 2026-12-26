"""A clean Factory worktree for one export (tools/factory_worktree.py)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import factory_worktree as fw


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True).stdout.strip()


def make_factory(tmp_path: Path) -> tuple[Path, Path]:
    """A main checkout with an origin whose main is ahead of the checkout, and a dirty working tree."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    main = tmp_path / "code_factory"
    subprocess.run(["git", "clone", "-q", str(origin), str(main)], check=True, capture_output=True)
    git(main, "config", "user.email", "t@example.invalid")
    git(main, "config", "user.name", "t")
    git(main, "checkout", "-q", "-b", "main")
    (main / "a.txt").write_text("one\n")
    git(main, "add", "a.txt")
    git(main, "commit", "-q", "-m", "one")
    git(main, "push", "-q", "origin", "main")
    # someone else merges to origin/main; the local checkout does not have it
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(origin), str(other)], check=True, capture_output=True)
    git(other, "config", "user.email", "t@example.invalid")
    git(other, "config", "user.name", "t")
    (other / "a.txt").write_text("two\n")
    git(other, "commit", "-q", "-am", "two")
    git(other, "push", "-q", "origin", "main")
    (main / "a.txt").write_text("dirty deploy leftovers\n")
    return main, origin


def test_create_starts_from_the_fetched_base_beside_the_main_checkout(tmp_path):
    main, origin = make_factory(tmp_path)
    worktree = fw.create(main, "demo", "0123456789abcdef")
    assert worktree.path == (tmp_path / "code_factory_worktrees" / "demo-export-01234567").resolve()
    assert worktree.branch == "agent/demo-export-01234567"
    assert (worktree.path / "a.txt").read_text() == "two\n"          # origin/main, fetched
    assert worktree.head == git(origin, "rev-parse", "main")
    assert git(worktree.path, "status", "--porcelain") == ""         # clean, whatever main holds
    assert (main / "a.txt").read_text() == "dirty deploy leftovers\n"


def test_an_existing_export_is_never_reused(tmp_path):
    main, _ = make_factory(tmp_path)
    first = fw.create(main, "demo", "0123456789abcdef")
    with pytest.raises(fw.WorktreeError, match="already exists"):
        fw.create(main, "demo", "0123456789abcdef")
    fw.remove(first)
    git(main, "branch", "agent/demo-export-01234567")
    with pytest.raises(fw.WorktreeError, match="branch agent/demo-export-01234567 already exists"):
        fw.create(main, "demo", "0123456789abcdef")


def test_remove_takes_the_worktree_and_its_branch(tmp_path):
    main, _ = make_factory(tmp_path)
    worktree = fw.create(main, "demo", "0123456789abcdef")
    (worktree.path / "b.txt").write_text("export output\n")
    fw.remove(worktree)
    assert not worktree.path.exists()
    assert git(main, "branch", "--list", worktree.branch) == ""


def test_a_base_without_a_remote_is_refused(tmp_path):
    main, _ = make_factory(tmp_path)
    with pytest.raises(fw.WorktreeError, match="<remote>/<branch>"):
        fw.create(main, "demo", "0123456789abcdef", base="main")


def test_an_unreachable_remote_is_an_error_not_a_stale_base(tmp_path):
    main, origin = make_factory(tmp_path)
    git(main, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    with pytest.raises(fw.WorktreeError, match="fetch"):
        fw.create(main, "demo", "0123456789abcdef")
