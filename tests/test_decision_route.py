"""Questions of State 2: classified one by one, judged on evidence, closed by a recorded owner decision."""
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import decision_answer as answer
import decision_review
import decision_route as route

OWNER = "# Rules\n\n## Kept\n\n### OR-1 — Editing\n\nOnly the owner may edit.\n\n## Cancelled\n\n### OR-2 — Old\n\nNo.\n"


class Classifier:
    """Answers each statement with the next target; counts what it was asked."""
    name = route.PROVIDER

    def __init__(self, targets, confidence="high"):
        self.targets, self.confidence, self.asked = targets, confidence, 0

    def complete(self, prompt, text):
        items = [json.loads(line) for line in text.splitlines()[1:]]
        self.asked = len(items)
        assert len(items) == len(self.targets) and "PresuPro" not in prompt
        return json.dumps([dict(statement_id=item["statement_id"], owning_state=target, kind="rule",
                                confidence=self.confidence, normative_reference="rules")
                           for item, target in zip(items, self.targets)]), {"tokens": 1}


class Judge:
    name = route.PROVIDER

    def __init__(self, **row):
        self.row, self.payload = {"evidence": [], "why": "because", "remaining": "", "state": 2, **row}, None

    def complete(self, prompt, text):
        self.payload = json.loads(text)
        assert "owning_state" not in text and "confidence" not in text
        return json.dumps([dict(self.row, id=item["id"]) for item in self.payload["questions"]]), {"tokens": 2}


class Case(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name)
        self.draft = self.case / "02_rules.md"
        self.draft.write_text("# State 2 — Rules\n\n## Open question OQ-1 — Who may edit?\n")
        (self.case / "00_product.md").write_text("# State 0 — Product\n")
        self.models = self.case / "01_models.md"
        self.models.write_text("# State 1 — Models\nF01: the responsible person\n")
        self.owner = self.case / "owner.md"
        self.owner.write_text(OWNER)
        (self.case / "research_sources.json").write_text(json.dumps({
            "schema_version": "spec_workbench_research_sources.v1",
            "sources": [{"path": "owner.md", "authority": "owner", "note": "Check cancellations."}]}))

    def research(self, *questions, number=1):
        folder = self.case / "research/state2"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"research-{number:02}.json").write_text(json.dumps({"owner_questions": [
            dict(situation=q, owner_reason="Business choice", needed_by_state=2, recommendation="Yes",
                 options=[{"answer": "Yes", "sees": "It works"}]) for q in questions]}))

    def questions(self):
        return {key: item["question"] for key, item in route.questions(self.case).items()}


class Routing(Case):
    def test_each_question_keeps_its_own_classification(self):
        self.assertEqual(route.status(self.case)[0], "decision.route")
        self.assertEqual(route.run(self.case, Classifier([2]))[0], "owner.answer")
        self.research("What may a user do?", "When?")
        operation, routes = route.status(self.case)
        self.assertEqual((operation, list(routes)), ("decision.route", ["OQ-1"]))
        asked = Classifier([2, 4])
        self.assertEqual(route.run(self.case, asked)[0], "owner.answer")
        self.assertEqual(asked.asked, 2)
        self.assertEqual(route.status(self.case)[1]["research-01:2"]["destination"], "defer")
        self.draft.write_text(self.draft.read_text().replace("edit", "delete"))
        self.assertEqual(route.classified(self.case)[1], ["OQ-1"])

    def test_a_round_asks_the_owner_only_what_its_judge_gave_him(self):
        folder = self.case / "questions/state2/round-01"
        folder.mkdir(parents=True)
        (folder / "summary.json").write_text(json.dumps({
            "topics": [{"id": "T1", "topic": "The author's"}, {"id": "T2", "topic": "x"}, {"id": "T3", "topic": "y"}],
            "owner_questions": [{"round": "round-01", "topic": "T2", "question": "Who?", "options": ["a", "b"]},
                                {"round": "round-01", "topic": "T3", "question": "When?", "options": []}]}))
        (folder / "dispositions.json").write_text(json.dumps({"dispositions": [{"topic": "T3"}]}))
        self.assertEqual(self.questions(), {"OQ-1": self.questions()["OQ-1"], "round-01:T2": "Who?"})
        route.run(self.case, Classifier([4, 2]))
        self.assertEqual(route.owner_questions(self.case),
                         [{"key": "round-01:T2", "question": "Who?", "options": ["a", "b"]}])

    def test_a_malformed_classification_unlocks_nothing(self):
        route.run(self.case, Classifier([2]))
        path = self.case / route.REPORT
        before = path.read_bytes()
        self.draft.write_text(self.draft.read_text().replace("edit", "delete"))
        with patch.object(tempfile, "tempdir", str(self.case)):
            with self.assertRaisesRegex(ValueError, "Raw response saved"):
                route.run(self.case, Classifier([99]))
        kept, = self.case.glob("decision-route-failed-*.json")
        self.assertIn("S-001", json.loads(kept.read_text())["responses"][0]["raw"])
        self.assertEqual(path.read_bytes(), before)
        record = json.loads(before)
        record["rows"]["OQ-1"]["answer"].pop("confidence")
        path.write_text(json.dumps(record))
        self.assertEqual(route.status(self.case)[0], "decision.route")

    def test_a_list_without_its_brackets_is_read(self):
        # the answer of PresuPro, 2026-12-30: one object a line, as asked, and no array around them
        class Lines(Classifier):
            def complete(self, prompt, text):
                raw, usage = super().complete(prompt, text)
                return "\n".join(json.dumps(row) for row in json.loads(raw)), usage
        self.research("What may a user do?", "When?")
        self.assertEqual(route.run(self.case, Lines([2, 4, 2]))[0], "owner.answer")

    def test_an_unreadable_answer_is_asked_again_once_with_the_reason(self):
        class Twice(Classifier):
            answers, texts = ["I cannot say.", None], []

            def complete(self, prompt, text):
                self.texts.append(prompt)
                said = self.answers.pop(0)
                return (said, {}) if said else super().complete(prompt, text)
        asked = Twice([2])
        self.assertEqual(route.run(self.case, asked)[0], "owner.answer")
        self.assertIn("holds no list of decisions", asked.texts[1])

    def test_nothing_is_asked_twice(self):
        route.run(self.case, Classifier([2]))
        with self.assertRaisesRegex(ValueError, "no State 2 question waits"):
            route.run(self.case, Classifier([]))


class Answers(Case):
    def test_an_answer_closes_any_question_until_either_side_changes(self):
        self.research("Who may archive?")
        route.run(self.case, Classifier([2, 1]))
        self.assertEqual(route.status(self.case)[0], "decision.review")
        for key in ("OQ-1", "research-01:1"):  # one the classifier gave the owner, one it disputed
            found = answer.record(self.case, self.questions(), key, ["OR-1"])
        self.assertEqual((found[0]["section"], found[0]["text"].splitlines()[-1]), ("Kept", "Only the owner may edit."))
        operation, routes = route.status(self.case)
        self.assertEqual((operation, routes["OQ-1"]["decisions"]), ("ready", ["OR-1"]))
        self.owner.write_text(OWNER + "\n### OR-3 — Another\n\nMore.\n")
        self.assertEqual(route.status(self.case)[0], "ready")
        self.owner.write_text(OWNER.replace("may edit", "may read"))
        self.assertEqual(route.status(self.case)[0], "decision.review")
        self.owner.write_text(OWNER)
        self.draft.write_text(self.draft.read_text().replace("edit", "delete"))
        self.assertEqual(route.classified(self.case)[1], ["OQ-1"])

    def test_what_cannot_be_bound(self):
        for key, number, message in (("OQ-9", "OR-1", "not a State 2 question"), ("OQ-1", "OR-9", "write the decision"),
                                     ("OQ-1", "OR", "write the decision")):
            with self.assertRaisesRegex(ValueError, message):
                answer.record(self.case, self.questions(), key, [number])
        self.owner.write_text(OWNER + "\n### OR-1 — Twice\n\nAgain.\n")
        with self.assertRaisesRegex(ValueError, "one decision has one number"):
            answer.record(self.case, self.questions(), "OQ-1", ["OR-1"])
        (self.case / "research_sources.json").unlink()
        with self.assertRaisesRegex(ValueError, "authority owner"):
            answer.record(self.case, self.questions(), "OQ-1", ["OR-1"])
        self.assertFalse((self.case / answer.FILE).exists())

    def test_the_command_shows_the_passage_and_the_section_it_stands_in(self):
        out = StringIO()
        with redirect_stdout(out):
            answer.main([str(self.case), "OQ-1", "OR-2"])
        self.assertEqual(json.loads(out.getvalue())["decisions"][0]["section"], "Cancelled")
        out = StringIO()
        with redirect_stdout(out):
            answer.main([str(self.case), "--list"])
        self.assertEqual(json.loads(out.getvalue())["OQ-1"]["decisions"], ["OR-2"])
        with self.assertRaises(SystemExit), redirect_stderr(StringIO()):
            answer.main([str(self.case), "OQ-1"])


class Review(Case):
    def setUp(self):
        super().setUp()
        route.run(self.case, Classifier([1]))

    def test_a_question_the_judge_returns_stays_judged(self):
        quote = [{"file": "01_models.md", "quote": "the responsible person"}]
        judge = Judge(verdict="current", remaining="Who may edit?", evidence=quote)
        self.assertEqual(route.review(self.case, judge)[0], "owner.answer")
        self.assertEqual(judge.payload["sources"]["owner.md"], {"authority": "owner", "note": "Check cancellations."})
        self.assertEqual(route.owner_questions(self.case)[0]["remaining"], "Who may edit?")
        # a revision and a new source leave the question what it was: the paid verdict stands
        self.draft.write_text(self.draft.read_text() + "\n## Notes\n\nMore text.\n")
        self.models.write_text("# State 1 — Changed\n")
        self.owner.write_text(OWNER + "\n### OR-3 — Another\n\nMore.\n")
        self.assertEqual(route.status(self.case)[0], "owner.answer")
        with self.assertRaisesRegex(ValueError, "no question waits"):
            route.review(self.case, judge)

    def test_only_the_owners_words_settle_a_question(self):
        draft = {"file": "02_rules.md", "quote": "Who may edit?"}
        self.assertEqual(route.review(self.case, Judge(verdict="answered", evidence=[draft]))[0], "owner.answer")
        self.assertIn("No verified owner quotation", route.status(self.case)[1]["OQ-1"]["review"]["why"])
        (self.case / decision_review.REPORT).unlink()
        owner = {"file": "owner.md", "quote": "Only the owner may edit."}
        self.assertEqual(route.review(self.case, Judge(verdict="answered", evidence=[draft, owner]))[0], "ready")
        self.owner.write_text(OWNER.replace("may edit", "may read"))
        self.assertEqual(route.status(self.case)[0], "decision.review")

    def test_a_held_question_waits_for_its_evidence_or_the_owner(self):
        self.assertEqual(route.review(self.case, Judge(verdict="unresolved", state=None, remaining="?"))[0],
                         "decision.hold")
        self.draft.write_text(self.draft.read_text() + "\n## Notes\n\nThe draft proves nothing about itself.\n")
        self.assertEqual(route.status(self.case)[0], "decision.hold")
        self.models.write_text("# State 1 — Changed\n")
        self.assertEqual(route.status(self.case)[0], "decision.review")
        answer.record(self.case, self.questions(), "OQ-1", ["OR-1"])
        self.assertEqual(route.status(self.case)[0], "ready")

    def test_an_invalid_answer_is_kept_outside_and_judges_nothing(self):
        with patch.object(tempfile, "tempdir", str(self.case)):
            with self.assertRaisesRegex(ValueError, "unverified quotation.*Raw response saved"):
                route.review(self.case, Judge(verdict="current", remaining="?", evidence=[
                    {"file": "owner.md", "quote": "words nobody wrote"}]))
        kept, = self.case.glob("decision-review-failed-*.json")
        self.assertEqual(json.loads(kept.read_text())["responses"][0]["usage"], {"tokens": 2})
        self.assertFalse((self.case / decision_review.REPORT).exists())
        payload = decision_review.packet(self.case, route.disputed(self.case))
        for rows in ([], [dict(id="OQ-1", verdict="answered", state=1, remaining="", why="ok", evidence=[])]):
            with self.assertRaises(ValueError):
                decision_review.validate(payload, rows)
