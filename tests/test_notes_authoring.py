"""The deterministic half of the State 7 notes-writing environment
(tools/DATA_CLOSURE_WORKBENCH.md §4, §6, §10): M2, M3, M4, M6 and lint L2–L5."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from notes_authoring import binding
from notes_authoring.index import SpecIndex
from notes_authoring.lint import lint
from notes_authoring.signals import detect
from notes_workbench import language

FIXTURE = Path(__file__).parent / "fixtures" / "notes_authoring" / "cabinet_kernel_b3bee2e"


@pytest.fixture(scope="module")
def kernel() -> dict:
    notes = language.authored_notes(FIXTURE)
    surface = json.loads((FIXTURE / "surface.json").read_text(encoding="utf-8"))
    return lint(notes, surface)


def at(report: dict, line: int) -> list[dict]:
    return [f for f in report["findings"] if f["line"] == line]


def codes(report: dict, line: int) -> set[str]:
    return {f"{f['rule']}:{f['signal'] if f['rule'] == 'L3' else f['code']}" for f in at(report, line)}


# ── §10 regressions on Cabinet Kernel @ b3bee2e ──────────────────────────

def test_every_note_binds_to_a_module(kernel):
    assert kernel["summary"]["notes"] == 507
    assert not [f for f in kernel["findings"] if f["code"] == "note_unbound"]


def test_10_2_store_page_records_enumerates_record_types(kernel):
    # :145 lists RecordType members without = models.RecordType; :595 is the pair table
    record_types = set(json.loads((FIXTURE / "surface.json").read_text(encoding="utf-8"))["models"]["RecordType"]["values"])
    listed = [f for f in at(kernel, 145) if f["rule"] == "L3" and f["signal"] in ("list", "enum_members")]
    assert any(len(set(f["items"]) & record_types) >= 3 for f in listed)
    # §10.2: L3 must fire on the enumeration of list_*_rows methods
    methods = [f for f in at(kernel, 145) if f["rule"] == "L3" and f["signal"] == "mapping"]
    assert any({"list_slot_rows", "list_run_rows"} <= set(f["items"]) for f in methods)
    assert {"L3:list", "L3:enum_members"} <= codes(kernel, 595)


def test_10_3_runner_message_kinds_block_and_report_fields_do_not(kernel):
    kinds = [f for f in at(kernel, 212) if f["rule"] == "L3" and f["signal"] == "list"]
    assert any({"trap", "resource", "crashed", "returned"} <= set(f["items"]) for f in kinds)
    assert not [f for f in at(kernel, 213) if f["rule"] == "L2"]


def test_10_4_surface_actor_table_handler_registry_design_order_and_codes(kernel):
    assert "L3:list" in codes(kernel, 481)
    handlers = [f for f in at(kernel, 484) if f["rule"] == "L3" and f["signal"] == "list"]
    assert any(len(f["items"]) >= 30 for f in handlers)
    assert any(f["signal"] == "design_reference" and f["value"] == "State 5" for f in at(kernel, 487))
    assert {f["value"] for f in at(kernel, 490) if f["signal"] == "number"} >= {"-32600", "-32700", "-32601"}


def test_10_4_imported_constants_are_never_signals(kernel):
    # :482 names five RELEASE_CEILING_* constants: none of them is a finding.
    # (The note also cites "A16 rules 4 and 6" and "below 1"; the contract
    # §10.4 calls the line clean, these numbers are flagged — see the PR.)
    values = {f.get("value") for f in at(kernel, 482)}
    assert not any("RELEASE_CEILING" in str(v) for v in values)
    assert values <= {"1", "4", "6"}
    assert {f["rule"] for f in at(kernel, 482)} <= {"L2", "L3"}


def test_10_5_sort_keys_are_field_names_and_their_copies_agree(kernel):
    for line in (114, 135):
        assert not [f for f in at(kernel, line) if f["rule"] == "L3"]
    shared = [f for f in kernel["findings"] if f["code"] == "shared_prose" and {f["line"], int(f["other"].split(":")[1].split()[0])} == {114, 135}]
    assert shared and all(f["severity"] == "report" for f in shared)
    assert not [f for f in kernel["findings"] if f["code"] == "diverged_copies"]


def test_10_6_negative_examples(kernel):
    assert at(kernel, 109) == []
    assert [f["code"] for f in at(kernel, 125)] == ["addressed_enumeration_restated"]


def test_l4_blocks_the_restated_list_f3_and_not_the_algorithm_f4(kernel):
    # research Q9 §2.2: :125 is F3 (members with nothing between them);
    # :226 and :159 are F4 (a condition behind every member) — prose
    assert [f["line"] for f in kernel["findings"] if f["rule"] == "L4"] == [125]


def test_a_grouped_number_is_one_literal_with_its_home(kernel):
    found = [f for f in at(kernel, 220) if f.get("value") == "1048576"]
    assert found and found[0]["rule"] == "L2"
    assert any("RELEASE_CEILING" in home for home in found[0]["homes"])
    assert not [f for f in at(kernel, 220) if f.get("value") in ("048", "576")]


def test_a_list_in_parentheses_is_one_signal(kernel):
    for line in (113, 169):
        lists = [tuple(f["items"]) for f in at(kernel, line) if f.get("signal") == "list"]
        assert len(lists) == len(set(lists))


def test_deterministic_modules_are_bound_but_unfound(kernel):
    # models (StoreRepository), store_persistence, clock, data_provider: present, 0 blocks
    for module in ("models", "store_persistence", "clock", "data_provider"):
        assert kernel["modules"][module]["blocks"] == 0


# ── M3 ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("text", [
    "MUST hash with sha256 under the UTF-8 encoding and SHA-256 digest",
    "MUST read = rules.x.limit_30 and the imported LIMIT_30 constant",
    "it reads no file, no clock, no environment and no store",
    "MUST read and/or write the value",
])
def test_m3_finds_no_signal_in_names_encodings_addresses_and_prose(text):
    assert detect(text) == []


@pytest.mark.parametrize("text, kind, value", [
    ("MUST wait 30 seconds", "number", "30"),
    ("answers -32600 on a bad body", "number", "-32600"),
    ('MUST write "application/json"', "quoted", "application/json"),
    ("MUST read /proc/self/status", "path", "/proc/self/status"),
    ("keeps it under ~/.codex/auth.json", "path", "~/.codex/auth.json"),
    ("in State 5 catalogue order", "design_reference", "State 5"),
    ("as 50_public_apis.md says", "design_reference", "50_public_apis.md"),
    ("open → closed", "arrow", "→"),
])
def test_m3_signals(text, kind, value):
    assert (kind, value) in {(s.kind, s.text) for s in detect(text)}


def test_m3_a_list_needs_identifier_like_items():
    assert [s.items for s in detect("one of slot_id, run_id or flow_id") if s.kind == "list"] == [
        ("slot_id", "run_id", "flow_id")
    ]
    assert not [s for s in detect("a trap, a resource or a crash") if s.kind == "list"]


def test_m_e1_field_names_do_not_count_and_m_e5_shared_members_need_their_enum():
    enums = {"Part": ("nodes", "edges", "constants"), "Outcome": ("ok", "lost", "late"), "Other": ("ok", "lost", "late")}
    assert not [s for s in detect("flow nodes, edges and constants", enums, field_names=frozenset({"nodes"})) if s.kind == "enum_members"]
    assert [s.enum for s in detect("flow nodes, edges and constants", enums) if s.kind == "enum_members"] == ["Part"]
    # members of two enums count only for the one the note names
    assert not [s for s in detect("ok, lost or late", enums) if s.kind == "enum_members"]
    assert [s.enum for s in detect("an Outcome: ok, lost or late", enums) if s.kind == "enum_members"] == ["Outcome"]



def test_m_e1_counts_members_named_by_their_member_name():
    """SPEC_STANDARD §15.3.1 names a member by its NAME; on 2026-12-08 a note
    of schema_within_subset wrote nine members of = models.SchemaValueForm as
    TYPE_NAME, DISTINCT_SCALARS, ... and M-E1, matching values only, saw none."""
    enums = {"Form": ("type_name", "distinct_scalars", "count")}
    names = {"Form": {"type_name": "TYPE_NAME", "distinct_scalars": "DISTINCT_SCALARS", "count": "COUNT"}}
    text = "the TYPE_NAME member, a name; the DISTINCT_SCALARS member, scalars; the COUNT member, a count"
    assert not [s for s in detect(text, enums) if s.kind == "enum_members"]
    found = [s for s in detect(text, enums, member_names=names) if s.kind == "enum_members"]
    assert [(s.enum, s.items) for s in found] == [("Form", ("type_name", "distinct_scalars", "count"))]
    mixed = "type_name, then DISTINCT_SCALARS, then count"
    assert [s.items for s in detect(mixed, enums, member_names=names) if s.kind == "enum_members"] == [
        ("type_name", "distinct_scalars", "count")]


def test_member_order_reads_values_and_member_names():
    from notes_authoring.signals import member_order
    names = {"open": "OPEN", "closed": "CLOSED"}
    assert member_order("CLOSED before open", ("open", "closed"), names) == ["closed", "open"]
    assert member_order("CLOSED before open", ("open", "closed")) == ["open"]


# ── M2, M4 ────────────────────────────────────────────────────────────────

SPEC = {
    "models": {"Status": {"kind": "enum", "values": ["open", "closed"]}, "Row": {"fields": {"row_id": "str"}}},
    "rules": {
        "data_provider_backend": {"kind": "data_provider_backend", "constants": {"PAGE_MAX": {"value": 200}}},
        "time_source_policy": {"kind": "time_source_policy", "samples_per_read": 1},
    },
    "config": {"persistence": {"row_table_name": "rows"}},
    "contracts": {"Store.load": "(self) -> Row"},
    "module_functions": {"store": ["Store", "load_rows"], "models": ["Row"]},
}


def test_m2_homes_and_the_homes_that_reach_code():
    index = SpecIndex.build(SPEC)
    assert index.homes("200") == ["the imported PAGE_MAX constant"]
    assert index.homes("open") == ["= models.Status"]
    assert index.homes("1") == ["rules.time_source_policy.samples_per_read"]
    assert index.homes("1", reaching_code=True) == []
    assert index.homes("rows") == ["config.persistence.row_table_name"]


def test_m4_absence_names_matches_and_namespace_digests():
    index = SpecIndex.build(SPEC)
    report = index.absence(["timeout", "page"])
    assert report["terms"]["timeout"] == []
    assert "rules.data_provider_backend.constants.PAGE_MAX" in report["terms"]["page"]
    digest = hashlib.sha256(json.dumps(SPEC["models"], sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert report["namespaces"]["models"] == digest


# ── M6 ────────────────────────────────────────────────────────────────────

def test_m6_binds_functions_methods_by_their_class_and_modules():
    notes = [{"scope": s, "line": i} for i, s in enumerate(["load_rows", "Store.load", "store", "nowhere"])]
    by_module, unbound = binding.bind(notes, SPEC)
    assert [n["scope"] for n in by_module["store"]] == ["load_rows", "Store.load", "store"]
    assert by_module["models"] == [] and [n["scope"] for n in unbound] == ["nowhere"]


# ── L2, L4, L5 on small inputs ────────────────────────────────────────────

def _note(scope: str, text: str, line: int = 1) -> dict:
    return {"path": "80_notes.md", "line": line, "scope": scope, "class": "BEHAVIOR", "text": text}


def test_l2_names_the_home_of_a_literal_that_reaches_code():
    report = lint([_note("load_rows", "MUST return at most 200 rows")], SPEC)
    assert [(f["rule"], f["homes"]) for f in report["findings"]] == [("L2", ["the imported PAGE_MAX constant"])]


def test_l4_claimed_order_must_be_the_declared_one():
    spec = {**SPEC, "models": {**SPEC["models"], "Phase": {"kind": "enum", "values": ["first", "second", "third"]}}}
    good = lint([_note("load_rows", "checks in this order of = models.Phase: first when a, second when b")], spec)
    bad = lint([_note("load_rows", "checks in this order of = models.Phase: second when b, first when a")], spec)
    assert not [f for f in good["findings"] if f["rule"] == "L4"]
    assert [f["code"] for f in bad["findings"] if f["rule"] == "L4"] == ["claimed_order_differs"]


# ── L6: a member is named by its NAME (SPEC_STANDARD §15.3.1, owner 2026-11-09) ──

ACTION = {"kind": "enum", "values": ["expense.create", "staff.login", "staff.login_failed", "pending"]}


def _l6(text: str, model: dict = ACTION) -> list[dict]:
    spec = {**SPEC, "models": {**SPEC["models"], "AuditAction": model}}
    return [f for f in lint([_note("load_rows", text)], spec)["findings"] if f["rule"] == "L6"]


def test_l6_member_names_are_the_emitters():
    index = SpecIndex.build({"models": {"AuditAction": ACTION, "Kind": {
        "kind": "enum", "values": ["a.b", "c"], "member_names": ["FIRST", "second"]}}})
    assert index.member_names["AuditAction"] == {"expense.create": "EXPENSE_CREATE", "staff.login": "STAFF_LOGIN",
                                                 "staff.login_failed": "STAFF_LOGIN_FAILED", "pending": "PENDING"}
    assert index.member_names["Kind"] == {"a.b": "FIRST", "c": "SECOND"}


def test_l6_a_member_named_by_its_value_alone_blocks_with_its_name():
    [finding] = _l6("MUST append the expense.create member of = models.AuditAction.")
    assert (finding["code"], finding["severity"], finding["member"]) == ("enum_member_by_value", "block", "EXPENSE_CREATE")
    # a longer value is not its prefix's member
    assert [f["value"] for f in _l6("MUST append the staff.login_failed member of = models.AuditAction")] == [
        "staff.login_failed"]


@pytest.mark.parametrize("text", [
    "MUST append the EXPENSE_CREATE member of = models.AuditAction.",
    "MUST append the EXPENSE_CREATE member (value expense.create) of = models.AuditAction.",
    "MUST append the PENDING member of = models.AuditAction while pending.",  # an identifier value is prose too
    "MUST read expense.create without the enumeration's address.",  # navigation: the attribute check's
])
def test_l6_the_name_the_name_with_its_value_and_prose_pass(text):
    assert _l6(text) == []


def test_l5_diverged_copies_block_and_equal_copies_only_report():
    span = "MUST sort the rows by the declared keys before hashing them so that equal content"
    same = [_note("load_rows", f"{span}: by (row_id, row_name, row_kind)"),
            _note("Row", f"{span}: by (row_id, row_name, row_kind)", 2)]
    diverged = [_note("load_rows", f"{span}: by (row_id, row_name, row_kind)"),
                _note("Row", f"{span}: by (row_id, row_kind, row_name)", 2)]
    l5 = lambda notes: {f["code"] for f in lint(notes, SPEC)["findings"] if f["rule"] == "L5"}
    assert l5(same) == {"shared_prose"}
    assert l5(diverged) == {"shared_prose", "diverged_copies"}


def test_l5_finds_both_sides_of_a_pair_whatever_the_module_order():
    span = "MUST sort the rows by the declared keys before hashing them so that equal content"
    notes = [_note("load_rows", f"{span}: by (row_id, row_name, row_kind)"),
             _note("Row", f"{span}: by (row_id, row_kind, row_name)", 2)]
    for ordered in (notes, notes[::-1]):
        found = {(f["scope"], f["code"]) for f in lint(ordered, SPEC)["findings"] if f["rule"] == "L5"}
        assert found == {(scope, code) for scope in ("load_rows", "Row") for code in ("shared_prose", "diverged_copies")}


def test_l5_identical_copies_with_two_lists_only_report():
    span = "MUST sort the rows by the declared keys before hashing them so that equal content"
    text = f"{span}: first by (key_a, key_b, key_c), then by (key_a, key_b, key_d)."
    codes = {f["code"] for f in lint([_note("load_rows", text), _note("Row", text, 2)], SPEC)["findings"] if f["rule"] == "L5"}
    assert codes == {"shared_prose"}


def test_l5_divergence_in_a_later_shared_sentence_blocks():
    s1 = "MUST sort the rows by the declared keys before hashing them so that equal content hashes alike."
    s2 = "MUST then write the columns in the stored order of the table so that readers see"
    a = f"{s1} {s2} (col_a, col_b, col_c)."
    b = f"{s1} {s2} (col_a, col_c, col_b)."
    codes = {f["code"] for f in lint([_note("load_rows", a), _note("Row", b, 2)], SPEC)["findings"] if f["rule"] == "L5"}
    assert "diverged_copies" in codes


def test_a_v2_table_s_enum_column_is_no_second_home_of_the_members():
    spec = {
        "models": {"OrderStatus": {"kind": "enum", "values": ["draft", "shipped"]},
                   "OrderStatusClass": {"fields": {"status": "OrderStatus", "terminal": "bool", "label": "str"}}},
        "rules": {"data_provider_backend": {"kind": "data_provider_backend", "schema_version": 2, "constants": {
            "ORDER_STATUS_CLASSES": {"value_type": "record_tuple", "row_model": "OrderStatusClass",
                                     "key": ["status"], "total": True,
                                     "value": [{"status": "draft", "terminal": False, "label": "Draft"},
                                               {"status": "shipped", "terminal": True, "label": "Sent"}]}}}},
    }
    from notes_authoring.index import SpecIndex

    index = SpecIndex.build(spec)
    assert index.homes("shipped") == ["= models.OrderStatus"]
    assert index.homes("Sent") == ["the imported ORDER_STATUS_CLASSES constant"]


def test_a_value_without_a_home_names_the_data_room_form(kernel):
    # a number or a quoted value with no home may become a data-provider constant; a list may not
    l3 = [f for f in kernel["findings"] if f["rule"] == "L3"]
    scalar = [f for f in l3 if f["signal"] in ("number", "quoted")]
    assert scalar and all("design_data_room.py <case> set_constant" in f["edit"] for f in scalar)
    assert all("edit" not in f for f in l3
               if f["signal"] not in ("number", "quoted") and f["code"] == "uncovered_data_signal")


def test_l4_restated_list_blocks_when_written_by_member_names():
    from notes_authoring.lint import _l4
    index = SpecIndex.build({"models": {"Level": {"kind": "enum", "values": ["low", "mid", "high"]}}})
    note = {"text": "f: [BEHAVIOR] by the declared order of = models.Level (LOW, then MID, then HIGH)",
            "path": "x", "line": 1, "scope": "f"}
    assert [f["code"] for f in _l4(note, "m", index)] == ["addressed_enumeration_restated"]
    algorithm = {**note, "text": "f: [BEHAVIOR] = models.Level: LOW when idle; MID when busy; HIGH when full"}
    assert _l4(algorithm, "m", index) == []


def test_a_blocking_lint_finding_blocks_the_notes_gate_and_admission(monkeypatch, tmp_path):
    """Owner's decision 2026-12-08: the lint is a gate, not a report."""
    from notes_authoring import lint as lint_module
    from notes_workbench import gate
    from factory_admission_workbench import service

    finding = {"rule": "L3", "code": "uncovered_data_signal", "severity": "block", "path": "80_notes.md",
               "line": 1, "scope": "f", "module": "m", "message": "number '7' is not covered",
               "signal": "number", "edit": "python tools/design_data_room.py <case> set_constant X"}
    report = {"summary": {"notes": 1, "blocks": 1, "reports": 0, "by_rule": {"L3:uncovered_data_signal": 1}},
              "findings": [finding]}
    monkeypatch.setattr(lint_module, "lint_project", lambda project: report)
    [blocked] = gate._data_lint(tmp_path)
    assert (blocked["severity"], blocked["code"], blocked["scope"]) == ("block", "data_lint_L3_uncovered_data_signal", "f")
    assert blocked["hint"].startswith("python tools/design_data_room.py")
    check = service._notes_data_lint_check(tmp_path)
    assert (check.check_id, check.status) == ("FA025", "BLOCK")

    def unprojected(project):
        from spec_projection_workbench.model import SpecProjectionError
        raise SpecProjectionError("the authored sources do not project")

    monkeypatch.setattr(lint_module, "lint_project", unprojected)
    assert gate._data_lint(tmp_path) == []  # earlier phases block it
    assert service._notes_data_lint_check(tmp_path).status == "BLOCK"  # admission does not wait for them
    assert service._notes_data_lint_check(None).status == "NOT_APPLICABLE"


def test_an_addressed_enumeration_given_per_member_is_a_suspect_for_the_judge(kernel):
    """F4 (judge_execution, read_records) and F6 read alike: the lint asks, the judge decides."""
    found = {f["scope"]: f for f in kernel["findings"] if f["code"] == "addressed_enum_correspondence"}
    assert {"judge_execution", "read_records"} <= set(found)
    assert all(f["certainty"] == "suspect" and "design_data_room.py" in f["edit"] for f in found.values())
    # the bare restatement (F3) stays L4's, certain
    assert "highest_disclosure_class" not in found
    l4 = [f for f in kernel["findings"] if f["rule"] == "L4"]
    assert l4 and all(f["certainty"] == "certain" for f in l4)


def test_a_judgement_settles_its_suspect_until_the_note_changes():
    from notes_authoring import judge
    from notes_authoring.lint import lint

    spec = {"contracts": {"f": "(x: int) -> int"}, "module_functions": {"m": ["f"]}}
    note = {"path": "80_notes.md", "line": 1, "scope": "f", "class": "BEHAVIOR",
            "text": "MUST return x plus 7."}
    report = lint([note], spec)
    [suspect] = [f for f in report["findings"] if f.get("certainty") == "suspect"]
    assert judge.apply(lint([note], spec), {})["findings"][0]["judgement"] == "missing"
    judged = {judge.finding_key(suspect): {"verdict": "not_data", "reason": "wording", "form": "wording"}}
    waiting = judge.apply(lint([note], spec), judged)
    assert waiting["summary"]["blocks"] == 1 and waiting["summary"]["not_data_unconfirmed"] == 1
    assert "confirm" in waiting["findings"][0]["edit"]  # the judge alone clears nothing
    batch = judge.unconfirmed(lint([note], spec), judged)
    with pytest.raises(ValueError):
        judge.confirm(judged, batch, "not-the-digest")
    assert judge.confirm(judged, batch, judge.batch_digest(batch)) == 1
    cleared = judged
    settled = judge.apply(lint([note], spec), cleared)
    assert settled["summary"]["blocks"] == 0 and settled["findings"][0]["severity"] == "report"
    data = {judge.finding_key(suspect): {"verdict": "data", "reason": "a bound", "home": "set_constant STEP"}}
    blocked = judge.apply(lint([note], spec), data)
    assert blocked["summary"]["blocks"] == 1 and blocked["findings"][0]["edit"] == "set_constant STEP"
    edited = {**note, "text": "MUST return x plus 8."}
    assert judge.apply(lint([edited], spec), cleared)["summary"]["blocks"] == 1  # a new text, a new question


def test_the_judge_answer_parses_strictly():
    from notes_authoring import judge
    assert judge.parse('noise {"verdict": "data", "reason": "a bound", "home_kind": "constant"} tail')["home_kind"] == "constant"
    # a finding that is no data has no home, whatever the answer says
    assert judge.parse('{"verdict": "not_data", "reason": "wording", "home_kind": "table"}')["home_kind"] == ""
    for bad in ("no json", '{"verdict": "maybe", "reason": "r"}', '{"verdict": "data", "reason": ""}',
                '{"verdict": "data", "reason": "r"}', '{"verdict": "data", "reason": "r", "home_kind": "F6"}'):
        with pytest.raises(ValueError):
            judge.parse(bad)


def test_the_judge_reads_the_rules_from_the_documents():
    from notes_authoring import judge
    text = judge.rules()
    for marker in ("15.2", "Q7", "Q9-b", "F4", "F6"):
        assert marker in text, marker


def test_a_rule_per_member_must_cover_every_member():
    """Owner 2026-12-08: the per-member rule stays prose; a new member without its rule blocks."""
    from notes_authoring.lint import _l4
    index = SpecIndex.build({"models": {"Form": {"kind": "enum", "values": ["name", "count", "flag"]}}})
    full = {"path": "x", "line": 1, "scope": "f", "text":
            "MUST judge a value against each member of = models.Form as follows: the NAME member, a string; "
            "the COUNT member, a whole number; the FLAG member, a boolean."}
    assert _l4(full, "m", index) == []
    short = {**full, "text": full["text"].replace(" the FLAG member, a boolean.", "")}
    [found] = _l4(short, "m", index)
    assert (found["code"], found["missing"], found["certainty"]) == ("claimed_members_incomplete", ["flag"], "certain")
    walk = {**full, "text": "MUST visit the classes in the declared order of = models.Form, starting at name."}
    assert _l4(walk, "m", index) == []


# ── L7: a kind of an object parameter is known by a type the module reaches (owner 2026-12-15) ──

L7_SPEC = {
    **SPEC,
    "contracts": {**SPEC["contracts"], "write_value": "(value: object) -> bytes", "load_rows": "(limit: int) -> list[Row]"},
    "module_functions": {**SPEC["module_functions"], "values": ["write_value", "ValueError"]},
    "imports": {"third_party_by_module": {"values": ["from pydantic import BaseModel"]},
                "stdlib_by_module": {"values": ["from enum import Enum", "from collections.abc import Mapping"]}},
}
TYPED = ("MUST write the JSON value value reads as: a model is a value of the imported BaseModel and reads as "
         "its JSON form; an enumeration member is a value of the imported Enum and reads as its value; a value of "
         "the imported Mapping whose keys are all text an object; a tuple an array.")


def _l7(*texts: str, spec: dict = L7_SPEC) -> list[dict]:
    notes = [_note("write_value", text, line) for line, text in enumerate(texts, 1)]
    return [f for f in lint(notes, spec)["findings"] if f["rule"] == "L7"]


def test_l7_each_kind_known_by_a_reachable_type_passes():
    assert _l7(TYPED, "MUST raise ValueError when value is none of those kinds or is a mapping with a key that is not text.") == []


def test_l7_a_kind_with_no_type_blocks_once_per_kind():
    found = _l7("MUST write a model the object of its own JSON form, so the code never reads a tag; "
                "an enumeration member its value; a mapping an object.",
                "MUST raise ValueError when value is a mapping with a key that is not text.")
    assert sorted((f["kind"], f["severity"], f["code"]) for f in found) == [
        ("enumeration member", "block", "kind_without_type"),
        ("mapping", "block", "kind_without_type"),
        ("model", "block", "kind_without_type")]


def test_l7_a_named_type_the_module_does_not_import_blocks():
    spec = {**L7_SPEC, "imports": {"stdlib_by_module": L7_SPEC["imports"]["stdlib_by_module"]}}
    [found] = _l7(TYPED, spec=spec)
    assert found["kind"] == "model" and "BaseModel" in found["message"]


def test_l7_an_exception_never_types_a_kind():
    [found] = _l7("MUST raise ValueError when value is a mapping with a key that is not text.")
    assert found["kind"] == "mapping"


def test_l7_reads_only_object_parameters():
    notes = [_note("load_rows", "MUST return a model for each row, any mapping read as an object.")]
    assert [f for f in lint(notes, L7_SPEC)["findings"] if f["rule"] == "L7"] == []


# ── L8: an optional input a member of an enumeration needs is a form (owner 2026-12-27) ──

L8_SPEC = {
    "models": {"Mode": {"kind": "enum", "values": ["upload", "mapping"]},
               "Step": {"kind": "enum", "values": ["copy", "delete"]}},
    "contracts": {"read_import": "(mode: Mode, body: Body | None, kept: bytes | None, choices: dict[str, int] | None) -> Answer",
                  "report": "(step: Step, file_name: str | None) -> None",
                  "plain": "(mode: Mode, body: Body) -> None"},
    "module_functions": {"imports_": ["read_import", "report", "plain"]},
}
NEEDS = ("MUST raise ValueError when the inputs its mode needs are not given: body in the UPLOAD member of "
         "= models.Mode, or choices in the MAPPING member of = models.Mode.")


def _l8(*notes: dict, spec: dict = L8_SPEC) -> list[dict]:
    return [f for f in lint(list(notes), spec)["findings"] if f["rule"] == "L8"]


def test_l8_inputs_tied_to_members_ask_one_question_per_callable():
    [found] = _l8(_note("read_import", NEEDS, 1),
                  _note("read_import", "In the MAPPING member of = models.Mode it MUST work on kept alone.", 2))
    assert (found["code"], found["severity"], found["certainty"]) == ("input_depends_on_member", "block", "suspect")
    assert found["items"] == ["body", "kept", "choices"] and found["members"] == ["UPLOAD", "MAPPING"]
    assert found["line"] == 1 and len(found["clauses"]) == 2 and "kept alone" in found["message"]


def test_l8_names_an_input_that_is_a_port():
    spec = {**L8_SPEC, "models": {**L8_SPEC["models"], "Body": {"kind": "interface"}}}
    [plain], [port] = _l8(_note("read_import", NEEDS)), _l8(_note("read_import", NEEDS), spec=spec)
    assert "ports" not in plain and port["ports"] == ["body"]


@pytest.mark.parametrize("scope, text", [
    # the enumeration addressed as a whole, no member named (Registry _report_run_failure)
    ("report", "MUST name the failed step by its member of = models.Step and, when file_name is given, that name."),
    # the member and the input in different clauses
    ("report", "MUST write one line for the COPY member of = models.Step; MUST add file_name when it is given."),
    # a member of an enumeration that is no parameter of the callable
    ("report", "MUST write file_name for the UPLOAD member of = models.Mode."),
    # an input the signature requires
    ("plain", "In the UPLOAD member of = models.Mode it MUST read body."),
])
def test_l8_an_input_no_member_decides_is_not_asked_about(scope, text):
    assert _l8(_note(scope, text)) == []


def test_l8_a_judgement_lives_until_any_of_the_tied_notes_changes():
    from notes_authoring import judge
    first, second = _note("read_import", NEEDS, 1), _note(
        "read_import", "In the MAPPING member of = models.Mode it MUST read choices.", 2)
    [before] = _l8(first, second)
    [same] = _l8(first, second)
    [after] = _l8(first, {**second, "text": "In the MAPPING member of = models.Mode it MUST refuse without choices."})
    assert judge.finding_key(before) == judge.finding_key(same) != judge.finding_key(after)
    assert before["note_sha"] == after["note_sha"]


def test_the_judge_is_told_what_the_input_signal_asks():
    from notes_authoring import judge
    [found] = _l8(_note("read_import", NEEDS))
    assert "input_by_member" in judge.INSTRUCTION and "discriminated_union" in judge.INSTRUCTION
    assert "body in the UPLOAD member" in judge.prompt(found, NEEDS, "")
