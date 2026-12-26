import json

import pytest

import design_behavior_checks as bc

MODELS = {
    "Facts": {"identity": "value", "fields": {"name": "str"}},
    "Kind": {"kind": "enum", "values": ["a", "b"]},
    "Store": {"kind": "interface"},
}

CONTRACTS = {
    "read_text": "(text: str | None) -> str | None",
    "kind_of": "(facts: Facts, kind: Kind) -> bool",
    "mint": "() -> str",
    "list_rows": "(store: Store, project_id: str) -> tuple[Facts, ...]",
    "check_forms": "(values: tuple[Facts, ...]) -> bool",
    "write": "(facts: Facts) -> None",
    "Store.read": "(self) -> Facts",
    "Facts.label": "(self) -> str",
}


@pytest.fixture
def case(tmp_path, monkeypatch):
    sections = {"determinism": {}, "properties": {}}

    def write(determinism=None, properties=None, excluded=None):
        sections["determinism"] = determinism or {}
        sections["properties"] = properties or {}
        if excluded is not None:
            (tmp_path / bc.CLOSURE_FILE).write_text(
                json.dumps({"schema_version": bc.SCHEMA, "excluded": excluded}), encoding="utf-8"
            )
        return tmp_path

    monkeypatch.setattr(bc, "projected_spec", lambda project: {"contracts": CONTRACTS, "models": MODELS})
    monkeypatch.setattr(bc.design_stage6_data, "load", lambda project: {"sections": sections})
    return write


def codes(report):
    return sorted(item["code"] for item in report["findings"])


def test_candidates_are_the_functions_the_factory_can_call():
    assert bc.candidate("read_text", CONTRACTS["read_text"], MODELS)[0]
    assert bc.candidate("kind_of", CONTRACTS["kind_of"], MODELS)[0]
    assert bc.candidate("mint", CONTRACTS["mint"], MODELS)[0]
    assert bc.candidate("Facts.label", CONTRACTS["Facts.label"], MODELS)[0]
    # an interface parameter, a top-level tuple, no result, a method of an interface
    assert not bc.candidate("list_rows", CONTRACTS["list_rows"], MODELS)[0]
    assert not bc.candidate("check_forms", CONTRACTS["check_forms"], MODELS)[0]
    assert not bc.candidate("write", CONTRACTS["write"], MODELS)[0]
    assert not bc.candidate("Store.read", CONTRACTS["Store.read"], MODELS)[0]


def test_an_empty_decision_leaves_every_candidate_open(case):
    report = bc.coverage(case())
    assert not report["summary"]["handoff_ready"]
    assert report["summary"]["candidates"] == 4
    assert codes(report) == ["BC001", "BC001", "BC001", "BC001", "BC006"]


def test_every_candidate_decided_closes_the_phase(case):
    project = case(
        determinism={"read_text": True, "kind_of": True, "mint": False},
        excluded={"Facts.label": {"reason": "inputs_not_constructible", "why": "its fields are constrained"}},
    )
    report = bc.coverage(project)
    assert report["findings"] == []
    assert report["summary"]["handoff_ready"]


def test_true_on_a_function_the_factory_cannot_call_is_refused(case):
    project = case(
        determinism={"read_text": True, "kind_of": True, "mint": False, "Facts.label": True, "list_rows": True},
    )
    assert codes(bc.coverage(project)) == ["BC005"]


def test_only_false_decisions_leave_the_factory_gate_nothing_to_check(case):
    project = case(determinism={"read_text": False, "kind_of": False, "mint": False, "Facts.label": False})
    assert codes(bc.coverage(project)) == ["BC006"]


def test_a_property_is_something_to_check(case):
    project = case(
        determinism={"read_text": False, "kind_of": False, "mint": False, "Facts.label": False},
        properties={"kind_of": ["result in (True, False)"]},
    )
    assert bc.coverage(project)["summary"]["handoff_ready"]


def test_exclusions_take_a_closed_reason_and_say_why(case):
    project = case(
        determinism={"read_text": True, "kind_of": True, "mint": False},
        excluded={"Facts.label": {"reason": "too_hard", "why": ""}},
    )
    assert codes(bc.coverage(project)) == ["BC002", "BC002"]


def test_stale_and_double_decisions_are_refused(case):
    project = case(
        determinism={"read_text": True, "kind_of": True, "mint": False, "gone": True},
        excluded={
            "mint": {"reason": "reads_random", "why": "a fresh value"},
            "Facts.label": {"reason": "inputs_not_constructible", "why": "constrained"},
            "list_rows": {"reason": "reads_store", "why": "store rows"},
            "vanished": {"reason": "reads_store", "why": "x"},
        },
    )
    assert codes(bc.coverage(project)) == ["BC003", "BC003", "BC004", "BC007"]


def test_a_case_that_does_not_project_blocks(case, monkeypatch):
    from spec_projection_workbench.model import SpecProjectionError

    def refuse(project):
        raise SpecProjectionError("the authored sources do not project: X")

    monkeypatch.setattr(bc, "projected_spec", refuse)
    report = bc.coverage(case())
    assert codes(report) == ["BC000"]
    assert not report["summary"]["handoff_ready"]


def test_the_phase_is_a_link_of_the_authoring_sequence():
    import design_authoring_next

    sequence = design_authoring_next.load_sequence()
    phases = {phase["id"]: phase for phase in sequence["phases"]}
    assert phases["stage7_1_semantic_handoff"]["next"] == "behavior_checks_closure"
    assert phases["behavior_checks_closure"]["next"] == "imports_closure"
    assert phases["behavior_checks_closure"]["gate_tool"] == "tools/design_behavior_checks.py"


def test_assembly_and_admission_register_the_check():
    from assembly_workbench import checks
    from assembly_workbench.model import CHECK_ORDER
    from factory_admission_workbench import service

    assert checks.CHECKS["behavior"] is bc.coverage
    # verify() runs CHECK_ORDER, not CHECKS: a check registered only in CHECKS never runs
    assert "behavior" in CHECK_ORDER
    assert set(CHECK_ORDER) == set(checks.CHECKS)
    result = service._behavior_checks_check(None)
    assert (result.check_id, result.status) == ("FA024", "NOT_APPLICABLE")


IDENTITY_CONTRACTS = {
    **CONTRACTS,
    "conceal_failure": "(reason: str) -> Rejected",
    "binary_response": "(content: bytes) -> Response",
}


def test_a_result_that_compares_by_identity_is_a_closed_reason(case, monkeypatch):
    monkeypatch.setattr(bc, "projected_spec", lambda project: {"contracts": IDENTITY_CONTRACTS, "models": MODELS})
    decided = {"read_text": True, "kind_of": True, "mint": False}
    not_constructible = {"Facts.label": {"reason": "inputs_not_constructible", "why": "constrained"}}

    # undecided, the identity results are open candidates
    assert codes(bc.coverage(case(determinism=decided, excluded=not_constructible))) == ["BC001", "BC001"]

    identity = {
        **not_constructible,
        "conceal_failure": {"reason": "result_compares_by_identity", "why": "a new exception instance per call"},
        "binary_response": {"reason": "result_compares_by_identity", "why": "a starlette Response"},
    }
    report = bc.coverage(case(determinism=decided, excluded=identity))
    assert report["findings"] == []
    assert report["summary"]["handoff_ready"]

    # a reason outside the closed set is still refused
    unknown = {**identity, "binary_response": {"reason": "compares_by_identity", "why": "a starlette Response"}}
    assert codes(bc.coverage(case(determinism=decided, excluded=unknown))) == ["BC002"]


def test_an_identity_exclusion_of_a_value_result_is_refused(case):
    project = case(
        determinism={"kind_of": True, "mint": False},
        excluded={
            "Facts.label": {"reason": "inputs_not_constructible", "why": "constrained"},
            "read_text": {"reason": "result_compares_by_identity", "why": "claimed"},
        },
    )
    assert codes(bc.coverage(project)) == ["BC008"]


# Properties read statically: a field the argument's model does not have is refused
# before generation (client-portal _context_from_validation, 2026-12-02).

PROPERTY_MODELS = {
    "Validation": {"identity": "value", "fields": {"exists": "bool", "is_active": "bool"}},
    "Project": {"identity": "value", "fields": {"project_id": "UUID"}},
    "Context": {"identity": "value", "fields": {"project_id": "UUID", "project": "Project | None"}},
    "Kind": {"kind": "enum", "values": ["a", "b"]},
}
PROPERTY_CONTRACTS = {
    "context_from": "(project_id: UUID, validation: Validation, kind: Kind) -> Context",
    "Context.describe": "(self) -> str",
}


def property_codes(expressions, function="context_from"):
    return [(item["code"], item.get("missing_field"))
            for item in bc.property_field_findings(function, expressions, PROPERTY_CONTRACTS, PROPERTY_MODELS)]


def test_a_property_reading_a_field_its_model_lacks_is_refused():
    assert property_codes(["result.project_id == validation.project_id"]) == [("BC009", "Validation.project_id")]


def test_a_property_reading_existing_fields_passes():
    assert property_codes([
        "result.project_id == project_id and validation.exists",
        "validation.is_active implies result.project.project_id == project_id",
        "kind.value == 'a' implies result.describe() != None",
        "all(item.anything for item in [validation])",
    ]) == []


def test_chained_access_follows_model_typed_fields():
    assert property_codes(["result.project.name == 'x'"]) == [("BC009", "Project.name")]
    assert property_codes(["self.project.project_id == self.project_id"], function="Context.describe") == []
    assert property_codes(["self.missing"], function="Context.describe") == [("BC009", "Context.missing")]


def test_both_sides_of_implies_are_read_and_unparsable_text_is_refused():
    assert property_codes(["validation.active implies result.project_id == project_id"]) == [
        ("BC009", "Validation.active")
    ]
    assert property_codes(["result.project_id =="]) == [("BC010", None)]


def test_the_coverage_reports_a_property_field_finding_as_a_block(tmp_path, monkeypatch):
    sections = {"determinism": {"context_from": True},
                "properties": {"context_from": ["result.project_id == validation.project_id"]}}
    monkeypatch.setattr(bc, "projected_spec", lambda project: {"contracts": PROPERTY_CONTRACTS, "models": PROPERTY_MODELS})
    monkeypatch.setattr(bc.design_stage6_data, "load", lambda project: {"sections": sections})
    report = bc.coverage(tmp_path)
    assert not report["summary"]["handoff_ready"]
    assert [item["function"] for item in report["findings"] if item["code"] == "BC009"] == ["context_from"]


def test_a_property_finding_names_the_edit_command():
    def edits(expressions):
        return [item["edit"] for item in
                bc.property_field_findings("context_from", expressions, PROPERTY_CONTRACTS, PROPERTY_MODELS)]
    [single] = edits(["result.project_id == validation.project_id"])
    assert single.startswith("python tools/design_data_edit.py <case> property context_from --set ")
    assert "--index" not in single and "--reason" in single
    # several properties: the edit names the one to correct
    assert edits(["result.project_id == project_id", "result.project_id =="]) == [
        edits(["result.project_id =="])[0].replace("--set '<corrected expression>' ",
                                                   "--set '<corrected expression>' --index 1 ")]
