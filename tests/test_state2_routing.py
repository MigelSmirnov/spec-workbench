"""Delegated State 2 as steps of the kernel graph: one order for the graph, the served commands and `next`."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import decision_answer
import decision_route
import design_authoring_next
import design_editor
import design_lint
import state2_delegation as delegation
import state2_gate
import state_forms
from kernel_workbench import graphs
from test_decision_route import Classifier, Judge

CLEAN = (state_forms.EXAMPLES / "state2.md").read_text()
QUESTION = "\n## Open question OQ-1 — When must a tool be returned?\n"
BOUND = {"factory_root": None, "snapshot": "case", "tools": "tools"}


class Delegated(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name) / "examples/presupro"
        self.case.mkdir(parents=True)
        (self.case / "00_frame.md").write_text("# State 0 — Loans\n")
        (self.case / "01_models.md").write_text((state_forms.EXAMPLES / "state1.md").read_text())
        self.output = self.case / delegation.OUTPUT
        self.owner = self.case / "owner.md"
        self.owner.write_text("# Decisions\n")
        (self.case / "research_sources.json").write_text(json.dumps({
            "schema_version": "spec_workbench_research_sources.v1",
            "sources": [{"path": "owner.md", "authority": "owner"}]}))
        for state in (0, 1):  # researched before the pilot's State 2 is reached
            self.record(state)
        self.cards = patch.object(design_lint.cards, "required", return_value=False)
        self.cards.start()
        self.addCleanup(patch.stopall)

    def record(self, state, *questions):
        folder = self.case / f"research/state{state}"
        folder.mkdir(parents=True)
        (folder / "research-01.json").write_text(json.dumps({
            "findings": [], "digests": {"texts": "", "sources": ""},
            "owner_questions": [dict(situation=q, owner_reason="Choice") for q in questions]}))

    def submit(self, text, worker):
        repair = (self.case / delegation.RECEIPT).exists()
        delegation.submit(self.case, delegation.issue(self.case, repair=repair), text, worker)

    def step(self):
        """The action the graph names; `next` and the served commands must name the same."""
        decision, _ = graphs.delegated_step(self.case)
        following = design_authoring_next.next_step(self.case)
        if decision["ready"]:
            self.assertNotIn(following["action"].get("operation"), set(state2_gate.QUESTION_STEPS.values()))
            return "ready"
        self.assertEqual(following["action"]["operation"], decision["action"])
        self.assertTrue(following["blocked"])
        return decision["action"]

    def decide(self, number, *keys):
        self.owner.write_text(self.owner.read_text() + f"\n## {number} — Decision\n\nThe owner says so, {number}.\n")
        questions = {key: item["question"] for key, item in decision_route.questions(self.case).items()}
        for key in keys:
            decision_answer.record(self.case, questions, key, [number])

    def test_the_whole_way_from_the_first_draft_to_the_round(self):
        self.assertEqual(self.step(), "delegate.author")
        self.submit("# State 2 — Rules\n\n## Accepted decision A1 — Return\n", "w1")
        self.assertEqual(self.step(), "delegate.repair")
        self.submit(CLEAN + QUESTION, "w2")
        self.assertEqual(self.step(), "decision.route")
        with self.assertRaisesRegex(ValueError, "decision.route required"):
            delegation.issue(self.case, repair=True)
        decision_route.run(self.case, Classifier([2]))
        self.assertEqual(self.step(), "owner.answer")
        self.decide("OR-1", "OQ-1")
        self.assertEqual(self.step(), "delegate.repair")
        ticket = delegation.issue(self.case, repair=True)
        self.assertEqual(ticket["brief"]["answered"]["OQ-1"]["decisions"], ["OR-1"])
        self.assertEqual(ticket["decision_routes"]["OQ-1"]["destination"], "answered")
        self.submit(CLEAN, "w3")
        self.assertEqual(self.step(), "ready")
        # the research of the finished text asks more: two routed to the owner, one judged and given back to him
        self.record(2, "Who may lend?", "May a loan be cancelled?", "Is the borrower kept?")
        self.assertEqual(self.step(), "decision.route")
        decision_route.run(self.case, Classifier([2, 2, 1]))
        self.assertEqual(self.step(), "decision.review")
        judge = Judge(verdict="current", remaining="Is he shown?")
        decision_route.review(self.case, judge)
        self.assertEqual(self.step(), "owner.answer")
        following = design_authoring_next.next_step(self.case)
        self.assertEqual([q["key"] for q in following["owner_questions"]],
                         ["research-01:1", "research-01:2", "research-01:3"])
        self.decide("OR-2", "research-01:1", "research-01:2")
        self.assertEqual(self.step(), "owner.answer")
        self.decide("OR-3", "research-01:3")
        self.assertEqual(self.step(), "delegate.repair")
        self.submit(CLEAN + "\nThe answers are taken in.\n", "w4")
        # neither the owner nor a model is asked again about what is settled
        self.assertEqual(self.step(), "ready")

    def test_the_served_commands_answer_as_their_functions(self):
        self.submit(CLEAN + QUESTION, "w1")
        graph = graphs.GRAPHS["state2"]
        self.assertEqual(graph.nodes[:len(graphs.DELEGATED_STEPS)], graphs.DELEGATED_STEPS)
        self.assertEqual(set(state2_gate.STEPS), set(graphs.DELEGATED_STEPS))
        results = {name: graph.direct(self.case, name, **BOUND) for name in graph.nodes}
        decision = graph.decide(results, snapshot="case", tools="tools")
        self.assertEqual((decision["step"], decision["action"]), ("state2_route", "decision.route"))
        self.cards.stop()  # a served command runs in its own process, with the State 1 cards this case lacks
        for name in graph.nodes:
            self.assertEqual(graph.served(self.case, name, **BOUND), graph.direct(self.case, name, **BOUND))

    def test_a_judge_that_cannot_settle_holds_the_chain(self):
        self.submit(CLEAN + QUESTION, "w1")
        decision_route.run(self.case, Classifier([1]))
        self.assertEqual(self.step(), "decision.review")
        decision_route.review(self.case, Judge(verdict="unresolved", state=None, remaining="?"))
        self.assertEqual(self.step(), "decision.hold")

    def test_a_question_of_a_later_state_leaves_with_a_revision(self):
        self.submit(CLEAN + QUESTION, "w1")
        decision_route.run(self.case, Classifier([4]))
        self.assertEqual(self.step(), "delegate.repair")
        self.assertEqual(delegation.issue(self.case, repair=True)["decision_routes"]["OQ-1"]["destination"], "defer")
        self.submit(CLEAN, "w2")
        self.assertEqual(self.step(), "ready")

    def test_changed_inputs_ask_for_a_revision_and_an_edit_for_restoring(self):
        self.submit(CLEAN, "w1")
        self.assertEqual(self.step(), "ready")
        self.owner.write_text("# Decisions\n\n## OR-9 — New\n\nChanged.\n")
        with self.assertRaisesRegex(design_lint.DesignLintError, "stale"):
            design_lint.lint_project(self.case, state=2)
        self.assertEqual(self.step(), "delegate.repair")
        plan = design_editor.plan_edit(self.case, "replace-item", "A1", b"## Accepted decision A1 - x\n")
        with self.assertRaisesRegex(design_editor.DesignEditorError, "delegation"):
            design_editor.apply_plan(plan)
        self.output.write_text(CLEAN + "\nBy hand.\n")
        self.assertEqual(self.step(), "delegate.verify")

    def test_an_unresolved_security_topic_waits_only_for_a_question(self):
        draft = CLEAN.replace("authorization: APPLICABLE; references: A1", "authorization: UNRESOLVED; references: OQ-1")
        self.submit(draft + QUESTION, "w1")
        self.assertEqual(self.step(), "decision.route")
        decision_route.run(self.case, Classifier([2]))
        self.assertEqual(self.step(), "owner.answer")
        self.decide("OR-1", "OQ-1")
        self.submit(draft.replace("references: OQ-1", "references: A1") + QUESTION.replace("OQ-1", "OQ-2"), "w2")
        self.assertEqual(self.step(), "delegate.repair")

    def test_unreadable_reports_are_a_failed_step_not_a_verdict(self):
        self.submit(CLEAN, "w1")
        folder = self.case / "research/state2"
        folder.mkdir(parents=True)
        (folder / "research-01.json").write_text("{}")
        self.assertEqual(graphs.delegated_step(self.case)[0]["action"], "repair_tool_run")
        self.assertEqual(graphs.GRAPHS["state2"].served(self.case, "state2_route", **BOUND)["outcome"], "error")

    def test_an_ordinary_case_has_no_such_step(self):
        for step in state2_gate.STEPS:
            self.assertTrue(state2_gate.status(self.case.parent, step)["ready"])
