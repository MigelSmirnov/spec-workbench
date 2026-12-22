from __future__ import annotations

import json

from notes_workbench import propagation


def _project(tmp_path, *, source: str, notes: list[str], contracts=None, module_functions=None):
    (tmp_path / "80_notes.md").write_text(source, encoding="utf-8")
    spec = {
        "contracts": contracts or {},
        "module_functions": module_functions or {},
        "notes": notes,
    }
    (tmp_path / "global_spec.json").write_text(
        json.dumps(spec, indent=2) + "\n",
        encoding="utf-8",
    )
    return tmp_path


def _assembled_notes(project):
    return json.loads((project / "global_spec.json").read_text(encoding="utf-8"))["notes"]


def test_modal_repair_replaces_exact_canonical_note_and_preserves_modular_note(tmp_path):
    old = "parse: [BEHAVIOR] Return the parsed value.\n"
    new = "parse: [BEHAVIOR] MUST return the parsed value.\n"
    modular = "Parser.parse: [PROVENANCE] MUST preserve the source offset."
    project = _project(
        tmp_path,
        source=new,
        notes=["parse: [BEHAVIOR] Return the parsed value.", modular],
    )

    report = propagation.propagate(project, base_text=old)

    assert report["status"] == "applied"
    assert report["summary"]["replacements"] == 1
    assert _assembled_notes(project) == [
        "parse: [BEHAVIOR] MUST return the parsed value.",
        modular,
    ]


def test_new_canonical_note_is_inserted_without_rebuilding_other_notes(tmp_path):
    old = "first: [BEHAVIOR] MUST keep the first value.\n"
    new = (
        "first: [BEHAVIOR] MUST keep the first value.\n"
        "second: [BEHAVIOR] MUST keep the second value.\n"
    )
    modular = "Other.method: [BEHAVIOR] MUST remain untouched."
    project = _project(
        tmp_path,
        source=new,
        notes=["first: [BEHAVIOR] MUST keep the first value.", modular],
    )

    report = propagation.propagate(project, base_text=old)

    assert report["status"] == "applied"
    assert "second: [BEHAVIOR] MUST keep the second value." in _assembled_notes(project)
    assert modular in _assembled_notes(project)


def test_wrong_assembly_only_dependency_bindings_are_reconciled(tmp_path):
    old = "calculate: [BEHAVIOR] MUST calculate.\n"
    new = (
        old
        + "handle: [DEPENDENCY_BOUNDARY] MUST obtain the exact PlanActualService "
        "bound to request.app.state.plan_actual and pass it to calculate.\n"
    )
    wrong_archive = (
        "handle: [DEPENDENCY_BOUNDARY] MUST obtain the exact DurableArchiveService "
        "bound to request.app.state.archive and pass it to calculate."
    )
    wrong_gateway = (
        "handle: [DEPENDENCY_BOUNDARY] MUST obtain the exact HoldedGatewayService "
        "bound to request.app.state.holded_gateway and pass it to calculate."
    )
    project = _project(
        tmp_path,
        source=new,
        notes=[
            "calculate: [BEHAVIOR] MUST calculate.",
            wrong_archive,
            wrong_gateway,
        ],
        contracts={
            "create_app": (
                "(archive: DurableArchiveService, holded_gateway: HoldedGatewayService, "
                "plan_actual: PlanActualService) -> FastAPI"
            ),
            "handle": "(request: Request) -> None",
            "calculate": "(service: PlanActualService) -> None",
        },
        module_functions={"api": ["handle"], "plan_actual": ["calculate"]},
    )

    report = propagation.propagate(project, base_text=old)

    correct = (
        "handle: [DEPENDENCY_BOUNDARY] MUST obtain the exact PlanActualService "
        "bound to request.app.state.plan_actual and pass it to calculate."
    )
    notes = _assembled_notes(project)
    assert report["status"] == "applied"
    assert report["summary"]["dependency_binding_blocks_before"] == 2
    assert report["summary"]["dependency_binding_blocks_after"] == 0
    assert wrong_archive not in notes
    assert wrong_gateway not in notes
    assert correct in notes


def test_ambiguous_assembly_only_scope_class_fails_closed(tmp_path):
    old = ""
    new = "handle: [BEHAVIOR] MUST return the exact result.\n"
    existing = "handle: [BEHAVIOR] MUST return a cached result."
    project = _project(tmp_path, source=new, notes=[existing])

    report = propagation.propagate(project, base_text=old)

    assert report["status"] == "blocked"
    assert report["written"] is False
    assert _assembled_notes(project) == [existing]
    assert {item["code"] for item in report["findings"]} == {
        "ambiguous_scope_class_match",
        "canonical_note_not_closed",
    }


def test_check_mode_does_not_write(tmp_path):
    old = "parse: [BEHAVIOR] Return the parsed value.\n"
    new = "parse: [BEHAVIOR] MUST return the parsed value.\n"
    project = _project(
        tmp_path,
        source=new,
        notes=["parse: [BEHAVIOR] Return the parsed value."],
    )

    report = propagation.propagate(project, base_text=old, write=False)

    assert report["status"] == "drift"
    assert report["changed"] is True
    assert report["written"] is False
    assert _assembled_notes(project) == ["parse: [BEHAVIOR] Return the parsed value."]


def test_removed_canonical_note_is_deleted_by_exact_identity(tmp_path):
    old = (
        "keep: [BEHAVIOR] MUST keep the value.\n"
        "drop: [BEHAVIOR] MUST drop the value.\n"
    )
    new = "keep: [BEHAVIOR] MUST keep the value.\n"
    modular = "Other.drop: [BEHAVIOR] MUST remain."
    project = _project(
        tmp_path,
        source=new,
        notes=[
            "keep: [BEHAVIOR] MUST keep the value.",
            "drop: [BEHAVIOR] MUST drop the value.",
            modular,
        ],
    )

    report = propagation.propagate(project, base_text=old)

    assert report["status"] == "applied"
    assert _assembled_notes(project) == [
        "keep: [BEHAVIOR] MUST keep the value.",
        modular,
    ]


# --- stale propagated notes (collab letter 005) --------------------------------
#
# Propagation diffs 80_notes.md at the base revision against the working tree.
# A note that an earlier, uncommitted propagation wrote into global_spec.json is
# in neither of the two, so a second run never removed it: rewriting a note
# between two runs left both versions, and --check reported in_sync.

import subprocess

import pytest

SIBLING = "show: [FIELD_PROJECTION] MUST show an attempt with every field copied."
V1 = "show: [FIELD_PROJECTION] MUST show every other record with every field copied."
V2 = "show: [FIELD_PROJECTION] MUST show each other record as its own handler shows it."


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


def _committed_case(tmp_path):
    """A case committed with one canonical note under show/[FIELD_PROJECTION]."""
    case = tmp_path / "case"
    case.mkdir()
    _project(case, source=SIBLING + "\n", notes=[SIBLING])
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")
    return case


def test_rewriting_a_note_between_two_uncommitted_runs_leaves_no_stale_version(tmp_path):
    case = _committed_case(tmp_path)

    (case / "80_notes.md").write_text(SIBLING + "\n" + V1 + "\n", encoding="utf-8")
    first = propagation.propagate(case, base_ref="HEAD")
    assert first["status"] == "applied"
    assert _assembled_notes(case) == [SIBLING, V1]

    (case / "80_notes.md").write_text(SIBLING + "\n" + V2 + "\n", encoding="utf-8")
    second = propagation.propagate(case, base_ref="HEAD")

    # Fails closed: before the fix this run wrote [SIBLING, V2, V1].
    assert second["status"] == "blocked"
    assert [f["note"] for f in second["findings"] if f["code"] == "stale_propagated_note"] == [V1]
    assert _assembled_notes(case) == [SIBLING, V1]

    third = propagation.propagate(case, base_ref="HEAD", prune_stale=True)

    assert third["status"] == "applied"
    assert third["summary"]["stale_notes"] == 1
    assert _assembled_notes(case) == [SIBLING, V2]
    assert propagation.propagate(case, base_ref="HEAD", write=False)["status"] == "in_sync"


def test_check_does_not_report_in_sync_while_a_stale_version_remains(tmp_path):
    case = _committed_case(tmp_path)
    # The state the defect left behind: both versions in the assembled notes.
    (case / "80_notes.md").write_text(SIBLING + "\n" + V2 + "\n", encoding="utf-8")
    spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
    spec["notes"] = [SIBLING, V1, V2]
    (case / "global_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    report = propagation.propagate(case, base_ref="HEAD", write=False)

    assert report["status"] != "in_sync"
    assert report["ready"] is False
    assert [f["note"] for f in report["findings"] if f["code"] == "stale_propagated_note"] == [V1]


def test_note_added_then_removed_before_commit_is_reported(tmp_path):
    case = _committed_case(tmp_path)
    extra = "show: [FIELD_PROJECTION] MUST show a draft with every field copied."
    (case / "80_notes.md").write_text(SIBLING + "\n" + extra + "\n", encoding="utf-8")
    assert propagation.propagate(case, base_ref="HEAD")["status"] == "applied"

    (case / "80_notes.md").write_text(SIBLING + "\n", encoding="utf-8")
    report = propagation.propagate(case, base_ref="HEAD", write=False)

    assert report["status"] == "blocked"
    assert [f["note"] for f in report["findings"] if f["code"] == "stale_propagated_note"] == [extra]


def test_assembled_note_of_another_scope_added_since_base_is_left_alone(tmp_path):
    case = _committed_case(tmp_path)
    modular = "Other.method: [BEHAVIOR] MUST remain untouched."
    spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
    spec["notes"] = [SIBLING, modular]
    (case / "global_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    report = propagation.propagate(case, base_ref="HEAD", write=False)

    assert report["status"] == "in_sync"
    assert report["findings"] == []


def _commit(tmp_path, message):
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-am", message)


def _touch_spec(case, value):
    """A projection commit: global_spec.json changes, its notes do not."""
    spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
    spec["projected"] = value
    (case / "global_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")


def test_a_committed_removal_is_seen_from_the_last_sync_and_not_from_head(tmp_path):
    case = _committed_case(tmp_path)
    (case / "80_notes.md").write_text(SIBLING + "\n" + V1 + "\n", encoding="utf-8")
    propagation.propagate(case)
    _commit(tmp_path, "both notes")
    (case / "80_notes.md").write_text(SIBLING + "\n", encoding="utf-8")
    _commit(tmp_path, "one note removed")
    _touch_spec(case, 1)
    _commit(tmp_path, "a projection")

    assert propagation.propagate(case, write=False)["status"] == "in_sync"  # HEAD already holds the removal
    assert propagation.propagate(case, base_ref="last-sync", write=False)["status"] == "drift"
    assert propagation.propagate(case, base_ref="last-sync")["status"] == "applied"
    assert _assembled_notes(case) == [SIBLING]
    _commit(tmp_path, "propagated")
    assert propagation.propagate(case, base_ref="last-sync", write=False)["status"] == "in_sync"


def test_a_committed_rewrite_is_paired_from_the_last_sync(tmp_path):
    case = _committed_case(tmp_path)
    (case / "80_notes.md").write_text(V2 + "\n", encoding="utf-8")
    _commit(tmp_path, "rewritten")

    assert propagation.propagate(case, write=False)["status"] == "blocked"
    report = propagation.propagate(case, base_ref="last-sync")
    assert report["status"] == "applied" and len(report["base_ref"]) == 40
    assert _assembled_notes(case) == [V2]


def test_a_round_is_refused_while_a_removed_note_is_still_assembled(tmp_path, monkeypatch):
    import spec_projection_workbench
    from questions_workbench import service

    monkeypatch.setattr(spec_projection_workbench, "verify", lambda case: {"ready": True, "in_sync": True})
    case = _committed_case(tmp_path)
    modular = "Other.method: [BEHAVIOR] MUST remain untouched."
    (case / "80_notes.md").write_text(SIBLING + "\n" + V1 + "\n", encoding="utf-8")
    propagation.propagate(case)
    spec = json.loads((case / "global_spec.json").read_text(encoding="utf-8"))
    spec["notes"].append(modular)
    (case / "global_spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    _commit(tmp_path, "synced")
    assert service._spec_out_of_sync(case) is None

    (case / "80_notes.md").write_text(SIBLING + "\n", encoding="utf-8")
    assert "1 note(s) removed" in service._spec_out_of_sync(case)  # not committed yet
    _commit(tmp_path, "one note removed")
    assert "1 note(s) removed" in service._spec_out_of_sync(case)

    propagation.propagate(case, base_ref="last-sync")
    assert service._spec_out_of_sync(case) is None
    assert modular in _assembled_notes(case)


def test_without_an_earlier_source_nothing_counts_as_removed(tmp_path):
    project = _project(tmp_path, source=SIBLING + "\n", notes=[SIBLING, V1])
    assert propagation.removed_but_assembled(project) == []


def test_a_case_that_was_never_committed_has_no_last_sync(tmp_path):
    _git(tmp_path, "init", "-q")
    with pytest.raises(propagation.NotesPropagationError, match="no last sync|no commit|git log"):
        propagation.propagate(_project(tmp_path, source=SIBLING + "\n", notes=[SIBLING]), base_ref="last-sync")


def _gate_ready(monkeypatch, ready: bool):
    from notes_workbench import gate

    monkeypatch.setattr(gate, "handoff", lambda project: {"ready": ready})


def test_replace_all_makes_assembled_notes_exactly_the_canonical_source(tmp_path, monkeypatch):
    _gate_ready(monkeypatch, True)
    source = (
        "first: [BEHAVIOR] MUST keep the first value.\n"
        "second: [BEHAVIOR] MUST keep the second value.\n"
    )
    project = _project(
        tmp_path,
        source=source,
        notes=[
            "first: [BEHAVIOR] Keep the first value.",
            "first: [RULE_REFERENCE] = rules.old_policy.leaf",
            "Gone.method: [BEHAVIOR] MUST vanish.",
        ],
    )

    report = propagation.propagate(project, replace_all=True)

    assert report["status"] == "applied"
    assert report["mode"] == "replace_all"
    assert report["summary"]["deletions"] == 3
    assert report["summary"]["insertions"] == 2
    assert _assembled_notes(project) == [
        "first: [BEHAVIOR] MUST keep the first value.",
        "second: [BEHAVIOR] MUST keep the second value.",
    ]


def test_replace_all_refuses_an_incomplete_note_source(tmp_path, monkeypatch):
    import pytest

    _gate_ready(monkeypatch, False)
    project = _project(tmp_path, source="first: [BEHAVIOR] MUST keep it.\n", notes=["x: [BEHAVIOR] MUST stay."])

    with pytest.raises(propagation.NotesPropagationError, match="handoff-ready"):
        propagation.propagate(project, replace_all=True)
    assert _assembled_notes(project) == ["x: [BEHAVIOR] MUST stay."]
