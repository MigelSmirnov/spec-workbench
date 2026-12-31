"""The accepted line: a case branch older than what its Factory project accepted is said to be so."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

import accepted_line
import authoring_advance
import design_authoring_next as sequencer


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                          check=True, capture_output=True, text=True).stdout.strip()


def _write(root: Path, path: str, version: int) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps({"version": version}) + "\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", f"version {version}")


CASE, ACCEPTED = "examples/demo/global_spec.json", "projects/demo/specs/base/global_spec.json"


@pytest.fixture
def lines(tmp_path):
    """A Workbench whose case is at version 1 and a Factory that accepted version 1."""
    workbench, factory = tmp_path / "workbench", tmp_path / "factory"
    for root in (workbench, factory):
        root.mkdir()
        _git(root, "init", "-q", "-b", "main")
    case = workbench / "examples/demo"
    case.mkdir(parents=True)
    (case / "90_factory_target.json").write_text('{"factory_project": "demo"}')
    _write(workbench, CASE, 1)
    _write(factory, ACCEPTED, 1)
    return workbench, factory, case


def test_the_accepted_case_and_later_design_work_are_in_order(lines):
    workbench, factory, case = lines
    assert accepted_line.compare(case, factory)["status"] == "same"
    (case / "global_spec.json").write_text('{"version": 2}\n')  # not committed yet
    assert accepted_line.compare(case, factory)["status"] == "ahead"
    _write(workbench, CASE, 2)
    found = accepted_line.compare(case, factory)
    assert found["status"] == "ahead" and accepted_line.line(found) is None


def test_a_branch_left_behind_the_accepted_one_names_where_that_is(lines):
    workbench, factory, case = lines
    _git(workbench, "checkout", "-q", "-b", "unpushed")
    _write(workbench, CASE, 2)
    commit = _git(workbench, "rev-parse", "HEAD")
    _git(workbench, "checkout", "-q", "main")
    _write(factory, ACCEPTED, 2)
    found = accepted_line.compare(case, factory)
    assert found["status"] == "behind"
    assert found["accepted_is_at"] == {"commit": commit, "branches": ["unpushed"]}
    assert "earlier accepted" in accepted_line.line(found) and "unpushed" in accepted_line.line(found)


def test_an_accepted_file_no_branch_holds_is_said_to_be_unknown(lines):
    workbench, factory, case = lines
    _write(factory, ACCEPTED, 2)
    assert "no branch of this repository" in accepted_line.line(accepted_line.compare(case, factory))
    _write(workbench, CASE, 3)
    assert accepted_line.compare(case, factory)["status"] == "diverged"


def test_without_a_target_or_an_accepted_specification_nothing_is_claimed(lines, tmp_path):
    _, factory, case = lines
    assert accepted_line.compare(tmp_path, factory) is None
    (case / "90_factory_target.json").write_text('{"factory_project": "new"}')
    assert accepted_line.compare(case, factory) is None


def test_next_carries_the_warning_and_advance_writes_nothing_behind(lines, monkeypatch):
    _, factory, case = lines
    _write(factory, ACCEPTED, 2)
    monkeypatch.setenv("SPEC_WORKBENCH_FACTORY_ROOT", str(factory))
    monkeypatch.setattr(sequencer, "_promoted_states_step", lambda sequence, project, text: {
        "phase": "state7_notes", "blocked": True, "action": {"operation": "notes.propagate"}})
    monkeypatch.setattr(authoring_advance, "_perform", lambda *args: pytest.fail("wrote on an outdated case"))
    step = sequencer.next_step(case)
    assert step["accepted_line"]["status"] == "behind" and "NOT THE ACCEPTED" in step["accepted_line_warning"]
    with pytest.raises(authoring_advance.AdvanceError, match="NOT THE ACCEPTED"):
        authoring_advance.advance(case, engine="direct", following=lambda: sequencer.next_step(case))
