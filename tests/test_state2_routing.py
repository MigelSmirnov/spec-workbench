"""State 2 handoffs are read-only and preserve the ordinary lint gate."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import decision_route
import design_editor
import design_lint
import state2_delegation as delegation
import state2_gate
import state_forms
from kernel_workbench import graphs


class State2Routing(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name) / "examples/presupro"
        self.case.mkdir(parents=True)
        (self.case / "00_frame.md").write_text("# State 0 — Loans\n")
        (self.case / "01_models.md").write_text("# State 1 — Models\n\n## Model M01 — Tool\n")
        self.output = self.case / delegation.OUTPUT

    def test_kernel_stops_at_author_before_research(self):
        graph = graphs.GRAPHS["state2"]
        node = graph.nodes[0]
        self.assertEqual(node, "state2_delegation")
        args = dict(snapshot="case", tools="tools")
        result = graph.direct(self.case, node, factory_root=None, **args)
        self.assertEqual(graph.served(self.case, node, factory_root=None, **args), result)
        self.assertEqual(graph.decide({node: result}, **args)["action"], "delegate.author")
        self.assertFalse(self.output.exists())

    @patch.object(design_lint.cards, "required", return_value=False)
    def test_draft_repair_owner_and_drift(self, _cards):
        with self.assertRaisesRegex(design_lint.DesignLintError, "delegation"):
            design_lint.lint_project(self.case, state=2)
        draft = "# State 2 — Rules\n\n## Accepted decision A1 — Return\n"
        delegation.submit(self.case, delegation.issue(self.case), draft, "first")
        self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-REPAIR")
        clean = (state_forms.EXAMPLES / "state2.md").read_text()
        question = "\n## Open question OQ-1 — When must a tool be returned?\n"
        delegation.submit(self.case, delegation.issue(self.case, repair=True), clean + question, "second")
        self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-ROUTE")
        with patch.object(decision_route, "status", return_value=("ready", {"OQ-1": {"destination": "current"}})):
            self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-OWNER")
        graph = graphs.GRAPHS["state2"]
        node = graph.nodes[0]
        args = dict(snapshot="case", tools="tools")
        result = graph.direct(self.case, node, factory_root=None, **args)
        self.assertEqual(graph.decide({node: result}, **args)["action"], "decision.route")
        with self.assertRaisesRegex(ValueError, "decision.route"):
            delegation.issue(self.case, repair=True)
        plan = design_editor.plan_edit(self.case, "replace-item", "A1", draft.encode())
        with self.assertRaisesRegex(design_editor.DesignEditorError, "delegation"):
            design_editor.apply_plan(plan)
        self.assertEqual(self.output.read_text(), clean + question)
        self.output.write_text(clean)
        self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-VERIFY")

    @patch.object(design_lint.cards, "required", return_value=False)
    def test_unresolved_security_needs_owner_only_with_valid_question(self, _cards):
        draft = (state_forms.EXAMPLES / "state2.md").read_text().replace(
            "authorization: APPLICABLE; references: A1", "authorization: UNRESOLVED; references: OQ-1")
        draft += "\n## Open question OQ-1 — Who may lend a tool?\n"
        delegation.submit(self.case, delegation.issue(self.case), draft, "first")
        lint = design_lint.lint_project(self.case, state=2)
        self.assertEqual([f.code for f in lint.findings if f.severity == "error"], ["security_unresolved"])
        self.assertTrue(state2_gate.needs_owner(lint))
        self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-ROUTE")
        with patch.object(decision_route, "status", return_value=("ready", {"OQ-1": {"destination": "current"}})):
            self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-OWNER")
            broken = draft.replace("references: OQ-1", "references: A1")
            delegation.submit(self.case, delegation.issue(self.case, repair=True), broken, "second")
            self.assertEqual(state2_gate.status(self.case)["findings"][0]["code"], "STATE2-REPAIR")

    def test_ordinary_case(self):
        self.assertTrue(state2_gate.status(self.case.parent)["ready"])
