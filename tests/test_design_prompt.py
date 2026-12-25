import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import design_prompt as builder
import state2_delegation as delegation
from questions_workbench import documents, prompts


class RolePrompts(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name)
        (self.case / "00_product.md").write_text("# State 0 — Library\n")
        (self.case / "01_models.md").write_text("# State 1 — Loans\n")

    def test_preview_and_worker_ticket(self):
        task = delegation.issue(self.case)
        before = builder.preview(self.case, "author")
        self.assertEqual(before, {k: task[k] for k in before})
        wrong = dict(task, instruction=builder.policy("repair"))
        body = "# State 2 — Rules\n\n## Accepted decision A1 — Return\n"
        with self.assertRaises(ValueError):
            delegation.submit(self.case, wrong, body, "worker1")
        delegation.submit(self.case, task, body, "worker1")
        repair = builder.preview(self.case, "repair")
        self.assertEqual(repair, delegation.issue(self.case, repair=True))
        self.assertNotEqual(repair["instruction"], task["instruction"])
        self.assertEqual(repair["brief"], task["brief"])

    def test_round_instructions(self):
        scope = documents.question_scope(2)
        sections = documents.standard_sections(2)
        review = prompts.ask_instruction(2, scope, sections)
        judge = prompts.judge_instruction(2, False, scope=scope, witness=True,
                                          standard=True, requirement=True)
        for role, actual in (("reviewer", review), ("judge", judge)):
            self.assertEqual(actual, builder.preview(self.case, role)["instruction"])
            self.assertIn(builder.policy(role), actual)
        self.assertTrue(judge.startswith("You judge the topics"))
        self.assertEqual(review.count(scope), 1)
        self.assertNotIn("forces a guess", review)
        self.assertIn("forces a guess", prompts.ask_instruction(1, "scope"))
        self.assertIn(builder.policy("judge"), prompts.judge_instruction(2, True, state_files=["rules.md"]))
        self.assertEqual(len(set(builder.policy(role) for role in builder.ROLES)), 4)
