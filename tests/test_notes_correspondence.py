from __future__ import annotations

import json

from notes_workbench import correspondence, gate


MODELS = {
    "ConfirmedAction": {"kind": "enum", "values": ["erase", "audit", "import", "archive"]},
    "FormValueKind": {"kind": "enum", "values": ["text", "integer", "boolean"]},
    "ServiceExit": {"kind": "enum", "values": ["start_failed", "served", "server_failed"]},
    "OwnerAction": {"kind": "enum", "values": ["create", "read", "correct", "list"]},
    "ErasureInputs": {"kind": "model", "fields": {}},
    "AuditInputs": {"kind": "model", "fields": {}},
    "ImportInputs": {"kind": "model", "fields": {}},
    "NoInputs": {"kind": "model", "fields": {}},
    "Answer": {"kind": "discriminated_union", "discriminator": "kind",
               "variants": ["ListAnswer", "CardAnswer", "PointersAnswer"]},
    "ListAnswer": {"kind": "model", "fields": {}},
    "CardAnswer": {"kind": "model", "fields": {}},
    "PointersAnswer": {"kind": "model", "fields": {}},
}


def _tables(text):
    return correspondence.note_correspondences(text, MODELS)


def test_member_to_model_is_a_table():
    text = (
        "MUST answer for the ERASE member of = models.ConfirmedAction ErasureInputs of the erasure; "
        "for the AUDIT member of = models.ConfirmedAction AuditInputs of the date; "
        "for the IMPORT member of = models.ConfirmedAction ImportInputs of the choices; "
        "for the ARCHIVE member of = models.ConfirmedAction NoInputs."
    )
    [table] = _tables(text)
    assert table["family"] == "models.ConfirmedAction"
    assert table["keys"] == ["ARCHIVE", "AUDIT", "ERASE", "IMPORT"]
    assert "ImportInputs" in table["picks"]


def test_variant_to_members_is_a_table():
    text = (
        "MUST give for a ListAnswer the control of the CREATE member of = models.OwnerAction; "
        "for a CardAnswer the control of the CORRECT member of = models.OwnerAction; "
        "for a PointersAnswer the control of the LIST member of = models.OwnerAction."
    )
    [table] = _tables(text)
    assert table["family"] == "models.Answer"
    assert table["picks"] == ["OwnerAction.CORRECT", "OwnerAction.CREATE", "OwnerAction.LIST"]


def test_behaviour_per_member_stays_prose():
    text = (
        "MUST read a field's text as itself for the TEXT member of = models.FormValueKind, "
        "as decimal digits for the INTEGER member of = models.FormValueKind, "
        "as true or false for the BOOLEAN member of = models.FormValueKind."
    )
    assert _tables(text) == []


def test_member_chosen_by_condition_stays_prose():
    text = (
        "MUST return the status of its row: for the START_FAILED member of = models.ServiceExit "
        "when any step fails; for the SERVED member of = models.ServiceExit when the server "
        "returns; and for the SERVER_FAILED member of = models.ServiceExit for any other end."
    )
    assert _tables(text) == []


def test_two_keys_are_not_a_table():
    text = (
        "MUST answer for the ERASE member of = models.ConfirmedAction ErasureInputs and "
        "for the AUDIT member of = models.ConfirmedAction AuditInputs."
    )
    assert _tables(text) == []


def test_member_with_value_parenthesis_is_a_key():
    text = (
        "MUST answer for the ERASE member (value erase) of = models.ConfirmedAction ErasureInputs; "
        "for the AUDIT member (value audit) of = models.ConfirmedAction AuditInputs; "
        "for the IMPORT member (value import) of = models.ConfirmedAction ImportInputs."
    )
    [table] = _tables(text)
    assert table["keys"] == ["AUDIT", "ERASE", "IMPORT"]


def test_gate_blocks_correspondence_in_prose(tmp_path):
    (tmp_path / "30_modules.md").write_text("## `module:owner`\n", encoding="utf-8")
    (tmp_path / "60_contracts.json").write_text(json.dumps({
        "schema_version": "spec_workbench_state6_contracts.v1",
        "contracts": {"confirmation_inputs": "(action: ConfirmedAction) -> object"},
    }), encoding="utf-8")
    (tmp_path / "60_model_closure_domain.json").write_text(json.dumps({
        "schema_version": "spec_workbench_model_closure.v1", "status": "closed", "models": MODELS,
    }), encoding="utf-8")
    (tmp_path / "80_notes.md").write_text(
        "confirmation_inputs: [BEHAVIOR] MUST answer for the ERASE member of = models.ConfirmedAction "
        "ErasureInputs; for the AUDIT member of = models.ConfirmedAction AuditInputs; for the IMPORT "
        "member of = models.ConfirmedAction ImportInputs.\n",
        encoding="utf-8",
    )
    report = gate.coverage(tmp_path)
    [finding] = [item for item in report["findings"] if item["code"] == "correspondence_in_prose"]
    assert finding["severity"] == "block"
    assert finding["line"] == 1
    assert "record table of the data provider" in finding["hint"]
    assert report["summary"]["handoff_ready"] is False
