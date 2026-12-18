"""Regression cases from the first local authoring session."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import design_authoring_next as nxt
import factory_binding
import design_factory_admission as admission_cli


def test_question_round_is_primary_action(tmp_path, monkeypatch):
    sequence = nxt.load_sequence()
    monkeypatch.setattr(nxt.question_documents, "unnamed_state_document", lambda *a: None)
    monkeypatch.setattr(nxt.question_documents, "design_documents",
                        lambda case, state: [(7, case / "80_notes.md")] if state == 7 else [])
    monkeypatch.setattr(nxt.question_rounds, "status", lambda *a: {
        "closed": False, "reason": "changed", "needs_round": ["owner_interface"],
        "closed_at": "abcd"})
    monkeypatch.setattr(nxt.question_rounds, "carried_items", lambda *a: [])
    step = nxt._question_gate(sequence, tmp_path, str(tmp_path), "state8_assembly")
    assert step["phase"] == "state7_notes"
    assert step["action"]["tool"] == "tools/design_questions.py"
    assert step["action"]["args"] == ["ask", str(tmp_path), "--state", "7", "--since", "abcd"]


def test_factory_binding_never_guesses_and_explicit_overrides(tmp_path, monkeypatch):
    monkeypatch.delenv(factory_binding.ENV, raising=False)
    assert factory_binding.describe()["status"] == "unbound"
    with pytest.raises(ValueError, match="unbound"):
        factory_binding.require()
    for name in ("old", "intended"):
        root = tmp_path / name
        (root / "tools").mkdir(parents=True)
        (root / "tools/validate_spec.py").write_text("")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
    monkeypatch.setenv(factory_binding.ENV, str(tmp_path / "old"))
    assert factory_binding.require() == tmp_path / "old"
    assert factory_binding.require(tmp_path / "intended") == tmp_path / "intended"
    with pytest.raises(ValueError, match="invalid"):
        factory_binding.require(tmp_path / "missing")


def test_admission_cli_reads_env_and_refuses_invalid_without_traceback(tmp_path, monkeypatch, capsys):
    case = tmp_path / "case"
    case.mkdir()
    (case / "global_spec.json").write_text("{}")
    factory = tmp_path / "factory"
    (factory / "tools").mkdir(parents=True)
    (factory / "tools/validate_spec.py").write_text("")
    monkeypatch.setenv(factory_binding.ENV, str(factory))
    def fake(**kwargs):
        assert kwargs["factory_root"] == factory
        return {"ready": True}
    monkeypatch.setattr(admission_cli, "check", fake)
    assert admission_cli.main([str(case), "--project", "demo", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["ready"]
    assert admission_cli.main([str(case), "--project", "demo", "--factory-root",
                               str(tmp_path / "missing")]) == 2
    assert "Factory invalid" in capsys.readouterr().err


def test_late_step_uses_current_review_and_admission(tmp_path, monkeypatch):
    import assembly_workbench
    import spec_projection_workbench
    import factory_admission_workbench
    import factory_admission_workbench.service as service
    from factory_admission_workbench.model import AdmissionCheck

    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    case = tmp_path / "examples" / "demo"
    case.mkdir(parents=True)
    (case / "global_spec.json").write_text("{}")
    factory = tmp_path / "factory"
    (factory / "tools").mkdir(parents=True)
    (factory / "tools/validate_spec.py").write_text("")
    monkeypatch.setenv(factory_binding.ENV, str(factory))
    monkeypatch.setattr(nxt.question_rounds, "carried_items", lambda *a: [])
    monkeypatch.setattr(spec_projection_workbench, "verify", lambda p: {
        "ready": True, "in_sync": True, "summary": {}, "findings": []})
    monkeypatch.setattr(assembly_workbench, "verify", lambda p, **kw: {"ready": True})
    monkeypatch.setattr(service, "_review_check", lambda p: AdmissionCheck(
        "FA002", "BLOCK", "Stale module", {"changed_modules": ["owner"]}))
    sequence = nxt.load_sequence()
    def route():
        return nxt._late_step(sequence, case, str(case), {"phase": "state8_assembly"})
    step = route()
    assert step["phase"] == "stage8_1_module_review"
    # A closed ledger whose hashes only moved is refreshed, not re-sliced by hand.
    assert step["action"]["tool"] == "tools/design_module_review.py"
    assert step["action"]["args"] == ["refresh", str(case)]
    assert "owner" in step["reason"]
    monkeypatch.setattr(service, "_review_check", lambda p: AdmissionCheck(
        "FA002", "BLOCK", "Not passed", {"not_passed": ["owner"], "changed_modules": []}))
    step = route()
    assert step["action"]["args"] == [str(case), "--module", "owner", "--slice"]
    monkeypatch.setattr(service, "_review_check", lambda p: AdmissionCheck("FA002", "PASS", "Ready", {}))
    (case / "90_factory_target.json").write_text(json.dumps({
        "schema_version": service.FACTORY_TARGET_SCHEMA, "case": "demo", "factory_project": "target"}))
    monkeypatch.setattr(factory_admission_workbench, "check", lambda **kw: {
        "ready": False, "summary": {}, "checks": []})
    step = route()
    assert step["phase"] == "stage9_factory_admission"
    assert step["action"]["args"] == [str(case), "--project", "target", "--factory-root", str(factory), "--json"]
    monkeypatch.setattr(factory_admission_workbench, "check", lambda **kw: {
        "ready": True, "summary": {}, "checks": [{"id": "FA007", "evidence": {"action": "create"}}]})
    step = route()
    assert step["action"]["tool"] == "tools/export_to_factory.py"
    assert "--workbench-root" in step["action"]["args"]
    assert step["blocked"] is False
    # the export goes to a fresh worktree of origin/main; a first export replaces nothing
    assert "--fresh-worktree" in step["action"]["args"] and "--update-existing" not in step["action"]["args"]
    assert step["verification_impact"]["status"] in {"checked", "not_applicable", "unavailable"}
    assert step["edit_tool"] is None   # admission has no edit tool of its own

    # only a dirty Factory checkout blocks: check admission in a fresh worktree instead of a dead end
    monkeypatch.setattr(factory_admission_workbench, "check", lambda **kw: {
        "ready": False, "summary": {}, "checks": [
            {"id": "FA007", "status": "PASS", "evidence": {"action": "update"}},
            {"id": "FA008", "status": "BLOCK", "evidence": {}}]})
    step = route()
    assert step["blocked"] is True and step["action"]["tool"] == "tools/export_to_factory.py"
    assert step["action"]["args"][-3:] == ["--update-existing", "--fresh-worktree", "--check"]
    # with other blocks the admission report stays the action, and FA008 is said to need no cleaning
    monkeypatch.setattr(factory_admission_workbench, "check", lambda **kw: {
        "ready": False, "summary": {}, "checks": [
            {"id": "FA008", "status": "BLOCK", "evidence": {}}, {"id": "FA022", "status": "BLOCK", "evidence": {}}]})
    step = route()
    assert step["action"]["tool"] == "tools/design_factory_admission.py"
    assert "--fresh-worktree" in step["reason"]
