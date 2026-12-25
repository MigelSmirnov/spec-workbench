"""State 1 authoring must go through complete model cards on the active path."""
import json
import shutil

import pytest

import design_authoring_next as sequencer
import design_editor
import design_lint
import design_model_cards as cards
import state_forms


@pytest.fixture
def case(tmp_path, monkeypatch):
    folder = tmp_path / "examples" / "library"
    folder.mkdir(parents=True)
    index = tmp_path / "index.json"
    index.write_text(json.dumps({"projects": [{"path": "examples/library", "state1_format": "cards"}]}))
    monkeypatch.setattr(cards, "INDEX", index)
    shutil.copy(state_forms.EXAMPLES / "state0.md", folder / "00_product.md")
    return folder


def filled(form):
    for model in form["models"]:
        model["name"] = "Loan"
        values = [
            "One loan of one tool.", "The owner lends and receives the tool.",
            "Tool, borrower, dates.", "R0-01 needs a holder and R0-02 requires history.",
            "Loan and tool change separately.", "All the facts are named.",
            "Identical loans are distinct events.", "Return closes the same loan.",
            "entity", "The product mints an ID at lending.", "A loan has independent history.",
            "Owner's record.", "lent → returned", "Day lent is fixed.",
            "One tool.", "Durable for history.", "Only the owner has access.", "None.",
        ]
        model["answers"] = {f"S1-{n:02}": value for n, value in enumerate(values, 1)}
        model["answers"].update({"S1-03": {"F01": "Current holder"},
                                 "S1-04": {"F01": {"decision": "R0-01"}},
                                 "S1-18": {"status": "resolved"}})
    return form


def test_card_transition_and_revision(case):
    step = sequencer.next_step(case)
    assert len(step["model_cards"]["questions"]) == 18
    form = filled(cards.draft(case, "create", "M01"))
    cards.submit(case, form)
    assert sequencer.next_step(case)["phase"] == "state2_rules_decisions"
    with pytest.raises(ValueError, match="stale"):
        cards.submit(case, form)
    revision = cards.draft(case, "revise", "M01")
    revision["models"][0]["name"] = "Rental"
    cards.submit(case, revision)
    assert "## Model M01 — Rental" in (case / cards.OUTPUT).read_text()
    assert design_lint.lint_project(case, state=1).summary.models == 1


@pytest.mark.parametrize("bad", ["", "  ", None, "TODO", "fact\n## Model M02 — injected"])
def test_missing_or_structural_answer_cannot_write(case, bad):
    form = filled(cards.draft(case, "create", "M01"))
    form["models"][0]["answers"]["S1-04"]["F01"]["decision"] = bad
    with pytest.raises(ValueError):
        cards.submit(case, form)
    assert not (case / cards.CARDS).exists() and not (case / cards.OUTPUT).exists()


def test_migration_requires_every_model_and_matches_source(case):
    path = case / cards.OUTPUT
    source = (state_forms.EXAMPLES / "state1.md").read_text()
    path.write_text(source + "\n" + source[source.index("## Model"):].replace("M01", "M02"))
    step = sequencer.next_step(case)
    assert step["blocked"] and step["edit_tool"] == cards.TOOL and step["form"] is None
    form = filled(cards.draft(case, "migrate"))
    with pytest.raises(ValueError):
        cards.submit(case, {**form, "models": form["models"][:1]})
    path.write_text(path.read_text() + "\n")
    with pytest.raises(ValueError, match="stale"):
        cards.submit(case, form)
    cards.submit(case, filled(cards.draft(case, "migrate")))
    assert design_lint.lint_project(case, state=1).summary.models == 2


def test_direct_edit_extra_file_and_deleted_cards_block(case):
    cards.submit(case, filled(cards.draft(case, "create", "M01")))
    path = case / cards.OUTPUT
    plan = design_editor.plan_edit(case, "replace-section", "M01", b"### Meaning\n\nChanged\n\n",
                                   section_title="Meaning")
    with pytest.raises(design_editor.DesignEditorError, match="generated"):
        design_editor.apply_plan(plan)
    body = path.read_bytes()
    path.write_bytes(body + b"\n")
    assert sequencer.next_step(case)["blocked"]
    for state in (1, 2):
        with pytest.raises(design_lint.DesignLintError, match="differs"):
            design_lint.lint_project(case, state=state)
    assert cards.main(["render", str(case)]) == 0
    assert path.read_bytes() == body
    extra = case / "10_other.md"
    extra.write_bytes(body)
    with pytest.raises(ValueError, match="additional"):
        cards.verify(case)
    extra.unlink()
    (case / cards.CARDS).unlink()
    assert sequencer.next_step(case)["blocked"]


def test_missing_answer_in_stored_card_blocks_even_if_not_rendered(case):
    cards.submit(case, filled(cards.draft(case, "create", "M01")))
    path = case / cards.CARDS
    data = json.loads(path.read_text())
    del data["models"][0]["answers"]["S1-05"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="every"):
        cards.verify(case)


def test_assembly_identity_refuses_unmanaged_markdown(case):
    from assembly_workbench import inspect_check
    shutil.copy(state_forms.EXAMPLES / "state1.md", case / cards.OUTPUT)
    check = inspect_check(case, "identity")["check"]
    assert not check["ready"]
    assert check["findings"][0]["code"] == "state1_card_mismatch"


def test_unresolved_identity_never_closes_state_one(case):
    form = filled(cards.draft(case, "create", "M01"))
    answers = form["models"][0]["answers"]
    answers["S1-09"] = "UNRESOLVED"
    with pytest.raises(ValueError, match="BLOCK"):
        cards.submit(case, form)
    answers["S1-18"] = {"status": "blocked", "impact": "classification", "question": "Are equal loans interchangeable?"}
    cards.submit(case, form)
    assert sequencer.next_step(case)["blocked"]


def test_failed_second_write_preserves_previous_pair(case, monkeypatch):
    cards.submit(case, filled(cards.draft(case, "create", "M01")))
    form = cards.draft(case, "revise", "M01")
    form["models"][0]["name"] = "Changed"
    before = cards._version(case)
    replace = design_editor._atomic_replace

    def fail(path, content, mode):
        if path.name == cards.OUTPUT and b"Changed" in content:
            raise OSError("write failed")
        replace(path, content, mode)

    monkeypatch.setattr(design_editor, "_atomic_replace", fail)
    with pytest.raises(OSError, match="write failed"):
        cards.submit(case, form)
    assert before == cards._version(case)


def test_fact_coverage_identity_and_review_context(case):
    form = filled(cards.draft(case, "create", "M01"))
    answers = form["models"][0]["answers"]
    answers["S1-03"]["F02"] = "Lending date"
    with pytest.raises(ValueError, match="matching"):
        cards.submit(case, form)
    answers["S1-04"]["F02"] = {"inference": "Needed to distinguish loans over time"}
    answers["S1-18"] = {"status": "resolved", "question": "Which format?"}
    with pytest.raises(ValueError, match="S1-18"):
        cards.submit(case, form)
    answers["S1-18"] = {"status": "resolved"}
    cards.submit(case, form)
    body = (case / cards.OUTPUT).read_text()
    for key in ("S1-05", "S1-06", "S1-11"):
        assert answers[key] in body
    assert "F02: Lending date (inference:" in body
