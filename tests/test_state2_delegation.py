"""Delegation is a provenance gate independent of ordinary quality checks."""
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import state2_delegation as d

DRAFT = "# State 2 — Rules\n\n## Accepted decision A1 — Return\n"


class State2Delegation(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.case = Path(temp.name) / "examples" / "library"
        self.case.mkdir(parents=True)
        index = Path(temp.name) / "PROJECT_INDEX.json"
        index.write_text(json.dumps({"projects": [{"path": "examples/library", "state2_delegated": True}]}))
        policy = patch.object(d, "INDEX", index)
        policy.start()
        self.addCleanup(policy.stop)
        self.frame = self.case / "00_frame.md"
        self.frame.write_text("# State 0 — Loans\n")
        (self.case / "01_models.md").write_text("# State 1 — Models\n\n## Model M01 — Book\n")
        self.output = self.case / d.OUTPUT

    def test_scoped_ticket(self):
        self.assertTrue(d.required(self.case))
        self.assertFalse(d.required(self.case.parent / "other"))
        (self.case / "30_modules.md").write_text("# State 3 — PRIVATE")
        questions = self.case / "questions/state1/round-001"
        questions.mkdir(parents=True)
        (questions / "dispositions.json").write_text(json.dumps({"dispositions": [
            {"disposition": "carried", "to": 2, "what": "loan period"},
            {"disposition": "carried", "to": 4, "what": "PRIVATE"},
        ]}))
        ticket = d.issue(self.case)
        self.assertNotIn("PRIVATE", json.dumps(ticket))
        brief = ticket["brief"]
        self.assertEqual(brief["carried"][0]["what"], "loan period")
        self.assertTrue(brief["standard"][0]["text"])
        self.assertIn("Total review procedure", brief["security"])
        self.assertFalse(self.output.exists())

    def test_declared_authority_and_checkout_boundary(self):
        manifest = self.case / "research_sources.json"
        source = self.case.parent.parent / "brief.md"
        source.write_text("owner fact")
        subprocess.run(["git", "init", "-q", str(source.parent)], check=True)  # a source is a file of the repository
        (self.case / "01_model_cards.json").write_text("{}")
        def declare(path):
            manifest.write_text(json.dumps({
                "schema_version": "spec_workbench_research_sources.v1",
                "sources": [{"authority": "owner", "path": path}]}))
        declare("../../brief.md")
        inputs = d.issue(self.case)["brief"]["inputs"]
        self.assertIn("01_model_cards.json", inputs)
        self.assertEqual(inputs["../../brief.md"], "owner fact")
        self.assertIn("owner", inputs["research_sources.json"])
        declare("../../../outside.md")
        with self.assertRaisesRegex(ValueError, "checkout"):
            d.issue(self.case)

    def test_revision_and_repair(self):
        with self.assertRaises(ValueError):
            d.verify(self.case)
        ticket = d.issue(self.case)
        first = d.submit(self.case, ticket, DRAFT, "worker1")
        self.assertEqual(d.verify(self.case), first)
        questions = self.case / "questions/state2/round-01"
        questions.mkdir(parents=True)
        (questions / "summary.json").write_text(json.dumps({"contradiction_units": ["A1"]}))
        self.assertEqual(d.verify(self.case), first)
        repair = d.issue(self.case, repair=True)
        self.assertEqual(repair["question_round"]["contradiction_units"], ["A1"])
        self.assertEqual(repair["base_sha256"], first["output_sha256"])
        self.assertIn("Findings", repair["findings"])
        for task, worker in [(ticket, "worker2"), (repair, "worker1")]:
            with self.assertRaises(ValueError):
                d.submit(self.case, task, DRAFT, worker)
        d.submit(self.case, repair, DRAFT + "Updated", "worker2")
        self.assertEqual(d.verify(self.case)["revision"], 2)

    def test_upstream_change_is_repairable(self):
        task = d.issue(self.case)
        self.frame.write_text("# State 0 — Changed\n")
        with self.assertRaises(ValueError):
            d.submit(self.case, task, DRAFT, "worker1")
        d.submit(self.case, d.issue(self.case), DRAFT, "worker2")
        self.frame.write_text("# State 0 — New\n")
        with self.assertRaisesRegex(ValueError, "stale"):
            d.verify(self.case)
        d.submit(self.case, d.issue(self.case, repair=True), DRAFT, "worker3")
        self.assertEqual(d.verify(self.case)["worker"], "worker3")

    def test_no_overwrite_or_extra_source(self):
        d.submit(self.case, d.issue(self.case), DRAFT, "worker1")
        task = d.issue(self.case, repair=True)
        extra = self.case / "20_more.md"
        extra.write_text(DRAFT)
        with self.assertRaisesRegex(ValueError, "additional"):
            d.verify(self.case)
        extra.unlink()
        self.output.write_text("manual")
        with self.assertRaises(ValueError):
            d.submit(self.case, task, DRAFT, "worker2")
        self.assertEqual(self.output.read_text(), "manual")
        (self.case / d.RECEIPT).unlink()
        with self.assertRaises(ValueError):
            d.issue(self.case)
