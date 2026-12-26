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

    def test_blind_review_and_stale_evidence(self):
        (self.case / "00_product.md").write_text("# State 0 — Product")
        models = self.case / "01_models.md"
        models.write_text("# State 1 — Models\nF01: the responsible person")
        route.run(self.case, Recorded([1]))
        answer = dict(id="S-001", verdict="current", state=2, why="permission",
                      remaining="Who may edit?", evidence=[dict(file=models.name, quote="the responsible person")])

        class Judge:
            name = "claude-cli:haiku"

            def complete(self, prompt, text):
                assert "owning_state" not in text and "confidence" not in text
                return json.dumps([answer]), {}

        op, rows = route.review(self.case, Judge())
        self.assertEqual(op, "ready")
        self.assertEqual(rows["OQ-1"]["destination"], "current")
        with self.assertRaises(ValueError):
            route.review(self.case, Judge())
        models.write_text("# State 1 — Changed")
        self.assertEqual(route.status(self.case)[0], "decision.review")
        with self.assertRaisesRegex(ValueError, "quotation"):
            route.review(self.case, Judge())
        answer.update(verdict="previous_missing", state=1, evidence=[])
        self.assertEqual(route.review(self.case, Judge())[0], "decision.hold")

    def test_review_coverage_and_evidence(self):
        route.run(self.case, Recorded([1]))
        payload = route.review_packet(self.case)[1]
        for rows in ([], [dict(id="S-001", verdict="answered", state=1, remaining="", why="ok", evidence=[])]):
            with self.assertRaises(ValueError):
                route.decision_review.validate(payload, rows)

    def test_owner_without_indexed_questions(self):
        self.draft.write_text("# State 2 — Rules\n")
        folder = self.case / "research/state2"
        folder.mkdir(parents=True)
        (folder / "research-01.json").write_text(json.dumps({"owner_questions": [
            dict(situation=q, owner_reason="Choice") for q in ("Delete or merge?", "When?", "Later?")]}))
        folder = self.case / "questions/state2/round-01"
        folder.mkdir(parents=True)
        (folder / "summary.json").write_text(json.dumps({"topics": [{"topic": "Who?"}]}))
        _, rows = route.run(self.case, Recorded([2, 2, 4, 2]))
        rows["research-01:1"]["review"] = {"remaining": "Delete?"}
        rows["research-01:2"]["destination"] = "answered"
        self.assertEqual(route.owner_questions(self.case, rows), [
            {"key": "research-01:1", "title": "Delete or merge?", "owner_reason": "Choice", "remaining": "Delete?"},
            {"key": "round-01:1", "title": "Who?"},
        ])

    def test_owner_evidence_and_source_drift(self):
        (self.case / "00_product.md").write_text("# State 0 — Product")
        (self.case / "01_models.md").write_text("# State 1 — Models")
        owner = self.case / "owner.md"
        owner.write_text("Only the owner may edit.")
        (self.case / "research_sources.json").write_text(json.dumps({
            "schema_version": "spec_workbench_research_sources.v1",
            "sources": [{"path": owner.name, "authority": "owner", "note": "Check cancellations."}]}))
        route.run(self.case, Recorded([1]))
        answer = dict(id="S-001", verdict="answered", state=2, why="Policy", remaining="",
                      evidence=[dict(file=self.draft.name, quote="Who may edit?")])

        class Judge:
            name = "claude-cli:haiku"

            def complete(self, prompt, text):
                assert json.loads(text)["sources"]["owner.md"]["note"] == "Check cancellations."
                return json.dumps([answer]), {}

        op, rows = route.review(self.case, Judge())
        self.assertEqual(op, "ready")
        self.assertEqual(rows["OQ-1"]["destination"], "current")
        owner.write_text("Only the owner may edit. No exceptions.")
        self.assertEqual(route.status(self.case)[0], "decision.review")
        answer["evidence"].append(dict(file=owner.name, quote="Only the owner may edit."))
        op, rows = route.review(self.case, Judge())
        self.assertEqual(rows["OQ-1"]["destination"], "answered")
        self.assertEqual(route.owner_questions(self.case, rows), [])

    def test_failed_response_is_diagnostic_only(self):
        from unittest.mock import patch
        import tempfile

        class Invalid:
            name = "claude-cli:haiku"

            def complete(self, prompt, text):
                return "bad output", {"tokens": 7}

        (self.case / "00_product.md").write_text("# State 0 — Product")
        (self.case / "01_models.md").write_text("# State 1 — Models")
        route.run(self.case, Recorded([1]))
        with patch.object(tempfile, "tempdir", str(self.case)):
            with self.assertRaisesRegex(ValueError, "Raw response saved"):
                route.review(self.case, Invalid())
        diagnostic, = self.case.glob("decision-review-failed-*.json")
        self.assertEqual(json.loads(diagnostic.read_text())["responses"],
                         [{"raw": "bad output", "usage": {"tokens": 7}}])
        self.assertFalse((self.case / route.decision_review.REPORT).exists())
        self.assertEqual(route.status(self.case)[0], "decision.review")

    def test_bad_classification_preserves_previous_report(self):
        from unittest.mock import patch
        import tempfile

        route.run(self.case, Recorded([2]))
        before = (self.case / route.REPORT).read_bytes()
        with patch.object(tempfile, "tempdir", str(self.case)):
            with self.assertRaisesRegex(ValueError, "Raw response saved"):
                route.run(self.case, Recorded([99]))
        diagnostic, = self.case.glob("decision-route-failed-*.json")
        self.assertIn("S-001", json.loads(diagnostic.read_text())["responses"][0]["raw"])
        self.assertEqual((self.case / route.REPORT).read_bytes(), before)
