"""First local common entry: two rooms, one real working copy, no snapshot writes."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import authoring
import authoring_rooms as rooms
import design_authoring_next


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


@pytest.fixture
def worktree(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Workbench Test")
    write(root / "PROJECT_INDEX.json", {"projects": [{
        "id": "demo", "title": "Demo", "canonical_ref": "agent/demo",
        "path": "examples/demo", "aliases": ["demo alias"]}]})
    git(root, "add", ".")
    git(root, "commit", "-m", "index")
    git(root, "checkout", "-b", "agent/demo")
    case = root / "examples" / "demo"
    case.mkdir(parents=True)
    (case / "02_rules.md").write_text(
        "# State 2\n\n## Accepted decision A01 — Routing\n\nOne route is accepted.\n",
        encoding="utf-8")
    (case / "80_notes.md").write_text("# State 7\n\nA note needs a routing table.\n", encoding="utf-8")
    write(case / "60_model_closure_values.json", {
        "schema_version": "spec_workbench_model_closure.v1", "status": "closed",
        "identity_scope": "contract_only", "models": {
            "Route": {"identity": "value", "fields": {"action": "str", "field": "str"}}}})
    write(case / "70_data_provider_closure.json", {
        "schema_version": "spec_workbench_data_provider_backend_closure.v1",
        "status": "closed", "source_refs": ["decision:A01"], "rationale": "Routing.",
        "backend_ir": {"kind": "data_provider_backend", "schema_version": 2,
            "backend": {"emitter": "python_constant_data_v1"},
            "wiring": {"module": "data", "models_module": "demo.models"},
            "constants": {"OTHER": {"value_type": "string", "value": "unchanged"}}}})
    git(root, "add", ".")
    git(root, "commit", "-m", "case")
    return root, case


@pytest.fixture
def call(worktree, capsys):
    root, _ = worktree

    def run(*args, origin=None, query="demo"):
        capsys.readouterr()
        prefix = ["local", "--worktree", str(root)]
        if origin:
            prefix.extend(["--from", origin])
        code = authoring.main([*prefix, query, *args])
        capture = capsys.readouterr()
        return code, capture.out, capture.err
    return run


def test_local_catalog_and_real_next(worktree, call, monkeypatch):
    root, case = worktree
    code, out, _ = call("rooms", query="demo alias")
    assert code == 0
    catalog = json.loads(out)
    assert {r["id"] for r in catalog["rooms"]} == {"data", "state2"}
    assert catalog["workspace"]["working_copy"] == str(case)
    assert catalog["workspace"]["source"] == "local_working_copy"
    assert catalog["workspace"]["dirty"] is False
    (case / "80_notes.md").write_text("# State 7\n\nUncommitted note.\n")
    def inspect(path, **kwargs):
        assert path == case
        assert "Uncommitted" in (path / "80_notes.md").read_text()
        return {"phase": "state7_notes", "blocked": False}
    monkeypatch.setattr(design_authoring_next, "next_step", inspect)
    code, out, _ = call("next")
    assert code == 0 and json.loads(out)["workspace"]["dirty"] is True
    assert json.loads(out)["rooms"] == rooms._command(rooms.open_workspace(root, "demo"), "rooms")
    code, out, _ = call("context", "80_notes.md:3")
    assert code == 0 and "Uncommitted note." in out
    assert git(root, "branch", "--show-current") == "agent/demo"


def test_data_room_round_trip_and_return(worktree, call, tmp_path):
    root, case = worktree
    head = git(root, "rev-parse", "HEAD")
    code, out, err = call("data", "create", "ROUTES", "--row-model", "Route",
                          "--key", "action", "field", origin="80_notes.md:3")
    assert code == 0 and "Return to task:" in err
    form = json.loads(out)
    assert form["authoring_context"]["origin"] == "80_notes.md:3"
    form.update(rows=[{"action": "read", "field": "id"}],
                source_refs=["decision:A01"], basis="Accepted routes.")
    path = tmp_path / "form.json"
    write(path, form)
    code, out, err = call("data", "preview", str(path))
    assert code == 0 and "Return to task:" in err
    report = json.loads(out)
    assert report["status"] == "preview"
    assert git(root, "status", "--porcelain") == ""
    code, out, err = call("data", "apply", str(path), "--preview-digest", report["approval_digest"])
    assert code == 0 and json.loads(out)["status"] == "applied"
    assert "80_notes.md:3" in err
    code, out, _ = call("data", "open", "ROUTES")
    assert code == 0 and json.loads(out)["table"]["value"] == form["rows"]
    assert git(root, "rev-parse", "HEAD") == head
    assert git(root, "status", "--porcelain").endswith("examples/demo/70_data_provider_closure.json")
    code, out, _ = call("rooms")
    assert json.loads(out)["workspace"]["dirty"] is True


def test_state2_proposal_and_question(worktree, call, tmp_path):
    _, case = worktree
    source = (case / "02_rules.md").read_bytes()
    code, out, _ = call("state2", "list")
    assert code == 0 and json.loads(out)[0]["key"] == "A01"
    code, out, _ = call("state2", "template", "A01", origin="80_notes.md:3")
    assert code == 0
    form = json.loads(out)
    form.update(disposition="proposal", title="One route", situation="Two requests arrive.",
                source_quote="One route is accepted.", outcome="Use a lock.",
                guarantee="One route.", observation="Count accepted routes.", consequence="Owner decides.")
    path = tmp_path / "decision.json"
    write(path, form)
    code, out, err = call("state2", "preview", str(path))
    assert code == 0 and "names a mechanism" in out and "Return to task:" in err
    assert not (case / "proposals").exists()
    code, out, _ = call("state2", "apply", str(path))
    assert code == 0 and "Saved P-001" in out
    assert (case / "02_rules.md").read_bytes() == source
    assert call("state2", "review")[0] == 0
    assert call("state2", "accept", "P-001")[0] == 2
    code, out, _ = call("state2", "template", "A01")
    form = json.loads(out)
    form.update(disposition="question", situation="Two requests arrive.",
                owner_question="What does the second observe?")
    write(path, form)
    assert call("state2", "preview", str(path))[0] == 0
    assert call("state2", "apply", str(path))[0] == 0
    assert "Open question OQ-001" in (case / "02_rules.md").read_text()


def test_wrong_branch_copy_and_origin_refused(worktree, call, tmp_path):
    root, case = worktree
    code, out, _ = call("state2", "template", "A01", origin="80_notes.md:3")
    assert code == 0
    form = json.loads(out)
    path = tmp_path / "form.json"
    form["return_to"]["working_copy"] = str(tmp_path / "other")
    write(path, form)
    assert call("state2", "preview", str(path))[0] == 2
    form["return_to"]["working_copy"] = str(case)
    form["authoring_context"]["binding"]["branch"] = "other"
    write(path, form)
    assert call("state2", "preview", str(path))[0] == 2
    assert call("data", "list", origin="../outside.md:1")[0] == 2
    git(root, "checkout", "-b", "other")
    code, _, err = call("rooms")
    assert code == 2 and "canonical local worktree" in err
    assert git(root, "branch", "--show-current") == "other"


def test_missing_preview_digest_names_current_option(worktree, call, tmp_path, capsys):
    _, _ = worktree
    code, out, _ = call("data", "create", "ROUTES", "--row-model", "Route",
                        "--key", "action", "field")
    assert code == 0
    path = tmp_path / "form.json"
    write(path, json.loads(out))
    with pytest.raises(SystemExit) as exc:
        call("data", "apply", str(path))
    assert exc.value.code == 2
    assert "apply requires --preview-digest" in capsys.readouterr().err
