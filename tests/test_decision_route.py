import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import decision_route as route


class Recorded:
    name = "claude-cli:haiku"

    def __init__(self, targets):
        self.targets = targets

    def complete(self, prompt, text):
        items = [json.loads(line) for line in text.splitlines()[1:]]
        assert len(items) == len(self.targets)
        assert "needed_by_state" not in text
        return json.dumps([dict(statement_id=item["statement_id"], owning_state=target, kind="rule",
                                confidence="high", normative_reference="rules")
                           for item, target in zip(items, self.targets)]), {}


class Routing(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name)
        self.draft = self.case / "02_rules.md"
        self.draft.write_text("# State 2 — Rules\n\n## Open question OQ-1 — Who may edit?\n")

    def test_question_and_input_change(self):
        self.assertEqual(route.status(self.case)[0], "decision.route")
        result, rows = route.run(self.case, Recorded([2]))
        self.assertEqual(result, "ready")
        self.assertEqual(rows["OQ-1"]["destination"], "current")
        self.draft.write_text(self.draft.read_text().replace("edit", "delete"))
        self.assertEqual(route.status(self.case)[0], "decision.route")

    def test_research_and_review(self):
        folder = self.case / "research/state2"
        folder.mkdir(parents=True)
        (folder / "research-01.json").write_text(json.dumps({"owner_questions": [
            dict(situation="What may a user do?", owner_reason="Business choice", needed_by_state=2)]}))
        folder = self.case / "questions/state2/round-01"
        folder.mkdir(parents=True)
        (folder / "summary.json").write_text(json.dumps({"topics": [{"topic": "What data persists?"}]}))
        result, rows = route.run(self.case, Recorded([2, 4, 1]))
        self.assertEqual(result, "decision.review")
        self.assertEqual(rows["research-01:1"]["destination"], "defer")
        self.assertEqual(rows["round-01:1"]["destination"], "check_previous")
        self.assertEqual(route.run(self.case, Recorded([2, 2, "ambiguous"]))[0], "decision.review")

    def test_incomplete_receipt_cannot_unlock(self):
        route.run(self.case, Recorded([2]))
        path = self.case / route.REPORT
        record = json.loads(path.read_text())
        record["answers"].clear()
        path.write_text(json.dumps(record))
        self.assertEqual(route.status(self.case)[0], "decision.route")

    def test_invalid_result_never_unlocks(self):
        with self.assertRaises(ValueError):
            route.run(self.case, Recorded([99]))
        self.assertEqual(route.status(self.case)[0], "decision.route")
