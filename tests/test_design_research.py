"""The research of a state against the decision map and the sources a case declares."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import authoring_advance
import design_authoring_next as sequencer
import design_research
import source_ledger
from kernel_workbench import adapter, graphs
from research_workbench import service

SKILL = Path(__file__).resolve().parents[1] / "skills" / "spec-authoring"
MODELS = "# State 1 — Models\n\n## Model M01 — Estimate\n\nIt carries its label (OR-01) and its waste percentage.\n"
RULES = "### OR-01 — Labels\n\nThe owner gives every estimate a short label.\n"


class Model:
    name = "fake"

    def __init__(self, answer: dict) -> None:
        self.answer, self.files = answer, {}

    def complete_with_files(self, instruction: str, text: str, files: dict[str, str]):
        self.files = files
        return json.dumps(self.answer), {}


def _case(tmp_path: Path, sources: list[dict] | None = None) -> Path:
    case = tmp_path / "case"
    (case / "sources").mkdir(parents=True)
    (case / "01_models.md").write_text(MODELS, encoding="utf-8")
    (case / "sources" / "owner_rules.md").write_text(RULES, encoding="utf-8")
    if sources is not None:
        (case / service.SOURCES_FILE).write_text(json.dumps({
            "schema_version": service.SOURCES_SCHEMA, "owner_language": "Russian", "sources": sources}))
        if sources == OWNER:  # its place is settled: these tests are about the research that follows
            source_ledger.settle(case, "owner_rules:OR-01", {"fate": "recorded", "at": ["M01"]})
    return case


OWNER = [{"path": "sources/owner_rules.md", "authority": "owner"}]
QUESTION = {"kind": "business", "owner_reason": "Правила не определяют показ запаса.",
            "recommendation": "Показать запас отдельно", "needed_by_state": 1, "situation": "Плитка 20 м², запас 10 %.", "why": "S1-03",
            "options": [{"answer": "22 м²", "sees": "запас виден"}, {"answer": "20 м²", "sees": "запас в цене"}]}


def _finding(**changes: object) -> dict:
    return {"class": "invented", "unit": "Model M01 — Estimate", "item": "S1-03",
            "statement": "its waste percentage", "source": "", "source_file": "", "note": "no source", **changes}


def test_every_item_of_the_map_names_a_document_of_the_method() -> None:
    decision_map = service.load_map()
    assert set(decision_map["states"]) == {str(state) for state in service.STATES}
    ids = [item["id"] for entry in decision_map["states"].values() for item in entry["items"]]
    assert len(ids) == len(set(ids))
    for entry in decision_map["states"].values():
        for item in entry["items"]:
            assert (SKILL / item["source"].split()[0]).is_file(), item


@pytest.mark.parametrize("state", service.STATES)
def test_the_map_given_to_a_researcher_says_who_owns_a_passage_two_states_could_claim(state: int) -> None:
    decision_map = service.load_map()
    text = service._map_text(decision_map, state)
    boundary = text.split("## Boundary cases\n", 1)[1]
    assert boundary.startswith(decision_map["tie_rule"]["rule"])
    cases = [item["case"] for item in decision_map["boundary_cases"]]
    assert len(cases) == len(set(cases))
    for item in decision_map["boundary_cases"]:
        assert f"- {item['case']}: {item['owner']}" in boundary
        first = item["source"].removeprefix("inference from ").split()[0].rstrip(";")
        assert (SKILL / first).is_file(), item


def test_a_case_that_declares_no_sources_owes_no_research(tmp_path: Path) -> None:
    case = _case(tmp_path)
    report = service.status(case, 1)
    assert (report["declared"], report["ready"], report["findings"]) == (False, True, [])
    assert not service.owed(case, 1)


@pytest.mark.parametrize("sources, said", [
    ([{"path": "sources/owner_rules.md", "authority": "king"}], "authority"),
    ([{"path": "sources/absent.md", "authority": "owner"}], "a file of this repository"),
    ([{"path": "sources/owner_rules.md", "authority": "marked"}], "what in it binds"),
    ([], "names no source"),
])
def test_a_declaration_that_cannot_be_read_is_a_finding_not_a_pass(tmp_path: Path, sources: list, said: str) -> None:
    report = service.status(_case(tmp_path, sources), 1)
    assert report["ready"] is False and said in report["findings"][0]["message"]


def test_a_declared_research_is_owed_until_it_is_run_once(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNER)
    assert service.owed(case, 1) and not service.owed(case, 2)  # no State 2 document
    model = Model({"findings": [_finding()], "candidates": [QUESTION]})
    done = service.run(case, 1, model)
    assert (done["research"], done["invented"], done["unverified"], done["owner_questions"]) == ("research-01", 1, 0, 1)
    assert set(model.files) == {"map.md", "states/01_models.md", "sources/owner_rules.md"}
    report = service.status(case, 1)
    assert report["ready"] and report["research"] == "research-01.json" and not service.owed(case, 1)
    assert "Плитка" in (case / "research/state1/research-01.md").read_text(encoding="utf-8")


def test_a_changed_text_or_source_is_reported_and_owes_no_second_research(tmp_path: Path) -> None:
    case = _case(tmp_path, OWNER)
    service.run(case, 1, Model({"findings": [], "candidates": []}))
    (case / "01_models.md").write_text(MODELS + "\nMore.\n", encoding="utf-8")
    (case / "sources" / "owner_rules.md").write_text(RULES + "\nMore.\n", encoding="utf-8")
    report = service.status(case, 1)
    assert (report["text_changed"], report["sources_changed"], report["ready"]) == (True, True, True)


@pytest.mark.parametrize("finding, verified", [
    (_finding(), True),
    (_finding(statement="its   waste\npercentage"), True),  # the line breaks of a quotation do not matter
    (_finding(statement="its markup percentage"), False),
    (_finding(**{"class": "contradicts"}, source="The owner gives every estimate a short label."), True),
    (_finding(**{"class": "contradicts"}), False),  # a contradiction quotes both sides
    (_finding(**{"class": "missing"}, statement="", source="a short label", source_file="owner_rules.md"), True),
    (_finding(**{"class": "missing"}, statement="", source="a long label"), False),
])
def test_a_quotation_that_is_not_in_the_texts_is_kept_and_marked(tmp_path: Path, finding: dict, verified: bool) -> None:
    case = _case(tmp_path, OWNER)
    service.run(case, 1, Model({"findings": [finding], "candidates": []}))
    kept = service.latest(case, 1)["findings"][0]
    assert kept["verified"] is verified and bool(kept["failure"]) is not verified


@pytest.mark.parametrize("answer", [
    {"findings": [_finding(**{"class": "style"})], "candidates": []},
    {"findings": [], "candidates": [{**QUESTION, "options": QUESTION["options"][:1]}]},
    {"findings": []},
])
def test_an_answer_of_another_shape_writes_nothing(tmp_path: Path, answer: dict) -> None:
    case = _case(tmp_path, OWNER)
    with pytest.raises(service.ResearchError):
        service.run(case, 1, Model(answer))
    assert not (case / "research").exists()


def _reached(phase: str, blocked: bool = False) -> dict:
    return {"phase": phase, "blocked": blocked}


def test_next_names_the_research_before_the_round_of_a_reached_state(tmp_path: Path) -> None:
    case, sequence = _case(tmp_path, OWNER), sequencer.load_sequence()
    step = sequencer._research_step(sequence, case, "case", _reached("state2_rules_decisions"))
    assert step["phase"] == "state1_models" and step["action"]["operation"] == "research.run"
    assert step["action"]["args"] == ["run", "case", "--state", "1"]
    assert "research.run" in sequencer.MODEL_STEPS and "research.run" not in sequencer.PERFORMABLE
    # a state the chain has not reached, a state whose own gate blocks, a researched state: none of them
    assert sequencer._research_step(sequence, case, "case", _reached("state0_product_frame")) is None
    assert sequencer._research_step(sequence, case, "case", _reached("state1_models", blocked=True)) is None
    service.run(case, 1, Model({"findings": [], "candidates": []}))
    assert sequencer._research_step(sequence, case, "case", _reached("state2_rules_decisions")) is None


def test_advance_runs_the_research_only_when_the_author_says_so(tmp_path: Path) -> None:
    case, sequence = _case(tmp_path, OWNER), sequencer.load_sequence()

    def following() -> dict:
        return sequencer._research_step(sequence, case, "case", _reached("state2_rules_decisions")) or \
            {"phase": "state2_rules_decisions", "blocked": True, "action": None}

    report = authoring_advance.advance(case, following=following, engine="direct")
    assert not report["performed"] and "--rounds" in report["stopped"]
    model = Model({"findings": [_finding()], "candidates": []})
    report = authoring_advance.advance(case, following=following, engine="direct", provider=model)
    assert [(item["operation"], item["research"], item["engine"]) for item in report["performed"]] == \
        [("research.run", "research-01", "direct")]
    assert report["stopped"] == "a person decides this step"


@pytest.mark.parametrize("graph, changes, step, action", [
    ("state1", {}, "", "none"),
    ("state1", {"state1_research": {"ready": False}}, "state1_research", "research.run"),
    ("state1", {"state1_research": {"ready": False, "errors": 1}}, "state1_research", "repair_research_sources"),
    ("state2", {"state2_round": {"ready": False}}, "state2_round", "questions.ask"),
    ("state2", {"state2_research": {"ready": False}, "state2_round": {"ready": False}},
     "state2_research", "research.run"),
    ("state0", {"state0_research": {"ready": False}, "state0_round": {"ready": False}},
     "state0_research", "research.run"),
    ("state0", {"state0_frame": {"ready": False, "errors": 1}, "state0_research": {"ready": False}},
     "state0_frame", "author_product_frame"),
])
def test_the_graph_of_a_state_names_the_research_before_its_round(graph: str, changes: dict, step: str,
                                                                  action: str) -> None:
    chosen = graphs.GRAPHS[graph]
    results = {name: {"ready": True, "errors": 0, "outcome": "reported", "codes": {}, **changes.get(name, {})}
               for name in chosen.nodes}
    decision = chosen.decide(results, snapshot="s", tools="t")
    assert (decision["step"], decision["action"], decision["ready"]) == (step, action, not step)


@pytest.mark.parametrize("state", (1, 2))
def test_the_described_commands_answer_as_their_functions(tmp_path: Path, state: int) -> None:
    case, graph = _case(tmp_path, OWNER), graphs.GRAPHS[f"state{state}"]
    assert set(graph.nodes) <= set(adapter.load_operations())
    for name in graph.nodes:
        bound = {"factory_root": None, "snapshot": "s", "tools": "t"}
        served = graph.served(case, name, **bound)
        assert served["outcome"] == "reported" and served == graph.direct(case, name, **bound)
        # This research fixture is outside the opt-in delegation pilot.
        assert served["ready"] is (name in graphs.DELEGATED_STEPS or name.endswith("_sources"))


def test_the_command_reports_by_its_exit_code(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    case = _case(tmp_path, OWNER)
    assert design_research.main(["status", str(case), "--state", "1", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["declared"] is True
    assert design_research.main(["map", "--state", "2"]) == 0 and "S2-01" in capsys.readouterr().out
    assert design_research.main(["status", str(tmp_path / "absent"), "--state", "1"]) == 2


@pytest.mark.parametrize("kind,action", [
    ("engineering", "design"), ("reversible", "propose_and_notify"), ("research", "research"),
    ("business", "ask"), ("approval", "ask"),
])
def test_decision_authority(kind, action):
    result = service.route_candidates([{**QUESTION, "kind": kind}], [], 1)
    if action == "ask":
        assert result["owner_questions"][0]["recommendation"] == QUESTION["recommendation"]
        assert not result["agent_work"]
    else:
        assert not result["owner_questions"]
        assert result["agent_work"][0]["action"] == action


def test_hold_only_the_affected_question():
    findings = [{"verified": True, "removable": False, **_finding(**changes)} for changes in
                ({"verified": False}, {"removable": True}, {"class": "later_state"})]
    candidates = [{**QUESTION, "finding": i} for i in (1, 2, 3)] + [{**QUESTION, "needed_by_state": 2}, QUESTION]
    result = service.route_candidates(candidates, findings, 1)
    assert [task["action"] for task in result["agent_work"]] == [
        "verify_quote", "review_removal", "defer", "defer"]
    assert len(result["owner_questions"]) == 1


@pytest.mark.parametrize("changes", [{"owner_reason": " "}, {"recommendation": ""}, {"finding": 1},
                                     {"options": [QUESTION["options"][0]] * 2}, {"kind": "unknown"}])
def test_invalid_escalation(changes):
    with pytest.raises(service.ResearchError):
        service.route_candidates([{**QUESTION, **changes}], [], 1)
