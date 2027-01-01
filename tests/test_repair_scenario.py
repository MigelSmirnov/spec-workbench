"""The repair scenario: one graph over States 0 to 2, exact revisions of States 0 and 1, and a host that stops."""
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import design_lint
import design_state0
import repair_scenario as scenario
import state01_revision as revision
import state_forms
from kernel_workbench import graphs

FRAME = """# State 0 — Loans

### R0-03 — one computer

## Product statement

It holds no name of a borrower.

## Actors and trust boundaries

The owner.

## Primary actions

| action | output | failure |
|---|---|---|
| lend | a loan | refused |

## Decisions

### R0-01 — Comments are free text

A name typed into a comment is kept.

### R0-02 — Loans are kept

The history stays.

## Open questions

None
"""
CLASH = {"key": "state0/round-01:T1", "topic": "names", "questions": ["Is a name kept?"], "why": "both stand",
         "divergence": "kept or not", "quotes": ["It holds no name of a borrower."]}


def answer(old="It holds no name of a borrower.", new="It asks for no name of a borrower.", **changes):
    return {"edits": [{"document": "00_product.md", "old": old, "new": new}], "cards": [], "report": "one", **changes}


class Worker:
    name = "claude-cli:test"

    def __init__(self, reply):
        self.reply, self.asked = reply, []

    def complete(self, instruction, text):
        self.asked.append(json.loads(text))
        return self.reply, {}


class Case(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(patch.stopall)
        self.root = Path(temp.name)
        self.case = self.root / "examples/loans"
        self.case.mkdir(parents=True)
        self.frame = self.case / "00_product.md"
        self.frame.write_text(FRAME)
        (self.case / "01_models.md").write_text((state_forms.EXAMPLES / "state1.md").read_text())
        (self.case / "owner.md").write_text("# Decisions\n\n## OR-1 — Names\n\nThe product asks for none.\n")
        (self.case / "research_sources.json").write_text(json.dumps({
            "schema_version": "spec_workbench_research_sources.v1",
            "sources": [{"path": "owner.md", "authority": "owner"}]}))
        self.git("init", "-q")
        self.commit()
        self.clashes = patch.object(revision, "contradictions", side_effect=lambda case, state: [CLASH] if state == 0
                                    and CLASH["quotes"][0] in self.frame.read_text() else []).start()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                       check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "state", "--allow-empty")


class OwedLater(Case):
    """A round that waits only for a later state's text lets the decision reach that text."""

    def round(self, *judgements, **status):
        folder = self.case / "questions/state2/round-01"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "summary.json").write_text(json.dumps({"topics": [{"judgement": j} for j in judgements]}))
        shown = {"round": "round-01", "changed_units": [], "awaiting_disposition": {}, **status}
        with patch("questions_workbench.service.status", return_value=shown):
            return scenario.owed_later(self.case, 2)

    def test_only_violations_owned_later_open_the_way(self):
        later = {"kind": "standard_violation", "blocking": True, "decision_owner": "6"}
        self.assertEqual(self.round(later, {"kind": "answered"}), 6)
        self.assertEqual(self.round(later, {"kind": "contradiction", "blocking": True, "decision_owner": "6"}), 0)
        self.assertEqual(self.round({**later, "decision_owner": "2"}), 0)
        self.assertEqual(self.round({**later, "decision_owner": ""}), 0)
        self.assertEqual(self.round({"kind": "answered"}), 0)
        self.assertEqual(self.round(later, changed_units=["A01"]), 0)
        self.assertEqual(self.round(later, awaiting_disposition={"T2": {}}), 0)

    def test_the_decision_goes_as_far_as_the_owner_of_the_text(self):
        here = {"step": "state2_round", "action": "questions.ask", "state": 2, "graph_action": "", "codes": {}}
        session = scenario.Session(self.root / "session", self.case)
        with patch.object(scenario, "next_action", return_value=here), \
                patch.object(scenario, "_revise", side_effect=lambda *a, **k: a[2]["state"]), \
                patch.object(scenario, "owed_later", return_value=5):
            go = lambda at: scenario.run(self.case, session, decisions=["OR-1"], consents=[], worker=None, asker=None,
                                         at=at, through=6)
            self.assertEqual(go(5), 5)
            with self.assertRaisesRegex(scenario.ScenarioError, "State 2 is open"):
                go(6)


class Revision(Case):
    def test_exact_edits_are_applied_with_a_receipt(self):
        ticket = revision.issue(self.case, ["OR-1"])
        self.assertEqual(ticket["contradictions"], [CLASH])
        self.assertIn("The product asks for none.", ticket["decisions"]["OR-1"]["text"])
        revision.submit(self.case, ticket, answer(), "w1")
        self.assertIn("asks for no name", self.frame.read_text())
        row = json.loads((self.case / revision.RECEIPT).read_text())[0]
        self.assertEqual((row["worker"], row["contradictions"]), ("w1", ["state0/round-01:T1"]))

    def test_a_case_without_cards_may_answer_null(self):
        ticket = revision.issue(self.case, ["OR-1"])
        self.assertIsNone(ticket["cards"])
        self.assertEqual(revision.preview(ticket, answer(cards=None)), revision.preview(ticket, answer()))
        self.assertEqual(revision.submit(self.case, ticket, answer(cards=None), "w1")["revision"], 1)

    def test_an_answer_that_does_not_fit_changes_nothing(self):
        ticket = revision.issue(self.case, [])
        for wrong in (answer(old="no such passage"), answer(old="a"), answer(new="It holds no name of a borrower."),
                      answer(old="## Primary actions", new="Primary"), {"edits": []},
                      answer(cards=[{"id": "M01", "path": ["S1-01"], "new": "x"}])):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                revision.submit(self.case, ticket, wrong, "w1")
            self.assertEqual(self.frame.read_text(), FRAME)
            self.assertFalse((self.case / revision.RECEIPT).exists())

    def test_passages_are_found_in_the_text_the_worker_read(self):
        ticket = revision.issue(self.case, ["OR-1"])
        first, second = "A name typed into a comment is kept.", "The history stays."
        both = {"edits": [{"document": "00_product.md", "old": first, "new": f"{first} {second}"},
                          {"document": "00_product.md", "old": second, "new": "The history is kept."}],
                "cards": [], "report": "r"}
        texts, _ = revision._edited(ticket, both)
        self.assertIn(f"{first} {second}", texts["00_product.md"])
        self.assertIn("\nThe history is kept.\n", texts["00_product.md"])
        both["edits"][1]["old"] = "comment is kept."
        with self.assertRaisesRegex(ValueError, "overlap"):
            revision._edited(ticket, both)

    def test_a_card_edit_reaches_the_basis_of_a_fact(self):
        ticket = {"documents": {}, "cards": [{"id": "M01", "name": "Loan", "answers": {
            "S1-01": "A loan.", "S1-03": {"F01": "lender"}, "S1-04": {"F01": {"inference": "the brief implies it"}}}}]}
        edit = lambda path, new="OR-1": {"edits": [], "cards": [{"id": "M01", "path": path, "new": new}], "report": "r"}
        basis = lambda given: revision._edited(ticket, given)[1][0]["answers"]["S1-04"]["F01"]
        self.assertEqual(basis(edit(["S1-04", "F01", "inference"], "OR-1 implies it")), {"inference": "OR-1 implies it"})
        # a fact has one basis: another kind takes the place of the old one, and the preview shows what goes
        other = edit(["S1-04", "F01", "decision"])
        self.assertEqual(basis(other), {"decision": "OR-1"})
        self.assertIn("- {'inference': 'the brief implies it'}\n+ OR-1", revision.preview(ticket, other))
        for path in (["S1-04", "F01", "reason"], ["S1-04", "F01", "inference", "x"], ["S1-04", "F09", "inference"],
                     ["S1-03", "F01", "decision"], ["S1-01", "F01"], ["S1-01", "F01", "inference"], ["S1-99"], [],
                     "S1-04", ["S1-04", ["F01"], "inference"]):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "M01: no such place"):
                revision._edited(ticket, edit(path))

    def test_a_stale_ticket_a_used_worker_and_an_unknown_decision_are_refused(self):
        ticket = revision.issue(self.case, ["OR-1"])
        self.frame.write_text(FRAME + "\n")
        with self.assertRaisesRegex(ValueError, "stale"):
            revision.submit(self.case, ticket, answer(), "w1")
        self.frame.write_text(FRAME)
        revision.submit(self.case, ticket, answer(), "w1")
        with self.assertRaisesRegex(ValueError, "fresh worker"):
            revision.submit(self.case, revision.issue(self.case, ["OR-1"]),
                            answer("It asks for no name of a borrower.", "It asks for none."), "w1")
        with self.assertRaisesRegex(ValueError, "OR-7"):
            revision.issue(self.case, ["OR-7"])

    def test_nothing_to_revise_is_refused(self):
        self.clashes.side_effect = lambda case, state: []
        with self.assertRaisesRegex(ValueError, "nothing to revise"):
            revision.issue(self.case, [])


class Rules(Case):
    """State 2 of a case that keeps its rules in documents of its own."""

    def setUp(self):
        super().setUp()
        self.rules = self.case / "02_rules_loans.md"
        self.rules.write_text((state_forms.EXAMPLES / "state2.md").read_text())
        self.commit()
        self.old = next(line for line in self.rules.read_text().splitlines()
                        if len(line) > 40 and line[0].isalpha() and self.rules.read_text().count(line) == 1)

    def edits(self, document="02_rules_loans.md", old=None, new="It says something else here."):
        return {"edits": [{"document": document, "old": old or self.old, "new": new}], "cards": None, "report": "r"}

    def test_exact_edits_reach_the_rules_only(self):
        ticket = revision.issue(self.case, ["OR-1"], state=2)
        self.assertEqual((set(ticket["documents"]), set(ticket["context"])),
                         ({"02_rules_loans.md"}, {"00_product.md", "01_models.md"}))
        with self.assertRaisesRegex(ValueError, "not a document of the ticket"):
            revision.submit(self.case, ticket, self.edits("00_product.md", "It holds no name of a borrower."), "w1")
        revision.submit(self.case, ticket, self.edits(), "w1")
        self.assertIn("It says something else here.", self.rules.read_text())
        self.assertEqual(self.frame.read_text(), FRAME)
        self.assertTrue((self.case / revision.RECEIPT2).exists())
        self.assertFalse((self.case / revision.RECEIPT).exists())

    def test_a_revision_that_breaks_the_form_restores_the_rules(self):
        before = self.rules.read_text()
        failed = type("Report", (), {"findings": [type("F", (), {"severity": "error", "code": "x", "message": "y"})]})
        with patch.object(revision.design_lint, "lint_project", return_value=failed), \
                self.assertRaisesRegex(ValueError, "State 2: x: y"):
            revision.submit(self.case, revision.issue(self.case, ["OR-1"], state=2), self.edits(), "w1")
        self.assertEqual(self.rules.read_text(), before)

    def test_a_delegated_state_2_is_refused(self):
        with patch.object(revision.state2_delegation, "required", return_value=True), \
                self.assertRaisesRegex(ValueError, "state2_delegation.py"):
            revision.issue(self.case, ["OR-1"], state=2)

    def test_the_host_gives_the_rules_a_decision_and_accepts_what_was_read(self):
        session = scenario.Session(self.root / "session", self.case)
        (self.root / "session" / "revision-01").mkdir()  # left by a run that failed
        with patch.object(scenario, "next_action", return_value={
                "step": "state2_round", "action": "questions.ask", "state": 2, "graph_action": "questions.ask",
                "codes": {}}):
            stop = scenario.run(self.case, session, decisions=["OR-1"], consents=[],
                                worker=Worker(json.dumps(self.edits())), asker=None, at=2)
        self.assertEqual((stop["stopped"], stop["state"]), ("read_revision", 2))
        self.assertEqual(session.data["pending"]["folder"], "revision-02")
        scenario.accept(self.case, session)
        self.assertIn("It says something else here.", self.rules.read_text())


class Later(Case):
    """States 3 to 5, on the examples of the written form."""

    def setUp(self):
        super().setUp()
        for state, name in ((2, "02_rules.md"), (3, "30_modules.md"), (4, "40_flows.md"), (5, "50_public_apis.md")):
            (self.case / name).write_text((state_forms.EXAMPLES / f"state{state}.md").read_text())
        (self.case / "30_trace.json").write_text(json.dumps({"schema_version": "x", "decisions": {}}))
        self.commit()
        self.ready = patch.object(revision.state_gate, "check", return_value={"ready": True, "findings": []}).start()

    def edits(self, document, old, new):
        return {"edits": [{"document": document, "old": old, "new": new}], "cards": None, "report": "r"}

    def test_a_ticket_holds_the_state_with_its_plans_and_the_two_states_below(self):
        ticket = revision.issue(self.case, ["OR-1"], state=3)
        self.assertEqual((ticket["operation"], set(ticket["documents"]), set(ticket["context"])),
                         ("state3.revise", {"30_modules.md", "30_trace.json"}, {"01_models.md", "02_rules.md"}))
        self.assertIn("State 3 documents", ticket["instruction"])
        self.assertEqual(set(revision.issue(self.case, ["OR-1"], state=5)["context"]), {"30_modules.md", "40_flows.md"})

    def test_the_trace_is_revised_with_the_modules_and_a_failed_gate_restores_both(self):
        trace = self.case / "30_trace.json"
        before = trace.read_text()
        change = self.edits("30_trace.json", '"schema_version": "x"', '"schema_version": "y"')
        self.ready.return_value = {"ready": False, "findings": [{"message": "no owner"}]}
        with self.assertRaisesRegex(ValueError, "State 3: no owner"):
            revision.submit(self.case, revision.issue(self.case, ["OR-1"], state=3), change, "w1")
        self.assertEqual(trace.read_text(), before)
        self.assertFalse((self.case / "state3_revisions.json").exists())
        self.ready.return_value = {"ready": True, "findings": []}
        revision.submit(self.case, revision.issue(self.case, ["OR-1"], state=3), change, "w1")
        self.assertIn('"y"', trace.read_text())
        self.assertTrue((self.case / "state3_revisions.json").exists())

    def open_at(self, step):
        patch.object(scenario, "next_action", return_value={
            "step": step, "action": "questions.ask", "state": int(step[5]) if step else None,
            "graph_action": "questions.ask", "codes": {}}).start()

    def test_a_decision_waits_until_the_states_below_are_closed(self):
        session = scenario.Session(self.root / "session", self.case)
        worker = Worker(json.dumps({"edits": [], "cards": [], "report": "it agrees"}))
        give = {"decisions": ["OR-1"], "consents": [], "worker": worker, "asker": None}
        self.open_at("state2_round")
        with self.assertRaisesRegex(scenario.ScenarioError, "State 2 is open"):
            scenario.run(self.case, session, at=3, through=6, **give)
        with self.assertRaisesRegex(scenario.ScenarioError, "--through 6"):
            scenario.run(self.case, session, at=3, **give)
        self.assertEqual(worker.asked, [])
        self.open_at("state3_round")
        stop = scenario.run(self.case, session, at=3, through=6, **give)
        self.assertEqual((stop["stopped"], stop["report"]), ("unchanged", "it agrees"))
        self.assertIsNone(session.data["pending"])

    def test_a_round_of_a_later_state_is_confirmed_by_the_design_graph(self):
        session = scenario.Session(self.root / "session", self.case)
        self.open_at("state4_round")
        with patch.object(scenario.authoring_advance, "_confirmed", return_value={"engine": "kernel"}) as confirmed, \
                patch("questions_workbench.service.ask_round", return_value={"round": "round-01", "closed": True}) as ask:
            stop = scenario.run(self.case, session, decisions=[], consents=["round:4"], worker=None, asker=None, through=6)
        self.assertEqual(stop["stopped"], "commit")
        self.assertEqual((confirmed.call_args.kwargs["graph"], ask.call_args.args[1]), ("design", 4))

    def test_the_closures_are_a_ticket_and_the_notes_are_none(self):
        (self.case / "60_contracts.md").write_text("# Contracts\n")
        for name in ("60_contracts.json", "60_model_closure.json", "60_data_closure.json", "70_pages_closure.json"):
            (self.case / name).write_text('{"field": 1}')
        ticket = revision.issue(self.case, ["OR-1"], state=6)
        self.assertEqual((set(ticket["documents"]), set(ticket["context"])),
                         ({"60_contracts.md", "60_contracts.json", "60_model_closure.json", "70_pages_closure.json"}, {"50_public_apis.md"}))
        revision.submit(self.case, ticket, self.edits("60_model_closure.json", "1", "2"), "w1")
        self.assertTrue((self.case / "state6_revisions.json").exists())
        self.assertNotIn(7, revision.LATER)
        self.assertFalse(set(graphs.NOTES_ORDER) & set(graphs.DESIGN_ORDER))

    def test_the_gate_reads_the_form_the_trace_and_the_plan(self):
        patch.stopall()
        gate = revision.state_gate
        self.assertEqual([f["code"] for f in gate.check(self.case, 3)["findings"]], ["STATE-UNREADABLE"])
        (self.case / "30_trace.json").unlink()
        self.assertEqual([f["code"] for f in gate.check(self.case, 3)["findings"]], ["STATE-TRACE"])
        (self.case / "40_flow_plan.json").write_text("{")
        self.assertEqual([f["code"] for f in gate.check(self.case, 4)["findings"]], ["STATE-UNREADABLE"])
        self.assertEqual([f["severity"] for f in gate.check(self.case, 6)["findings"]], ["info"])  # nothing closed yet
        (self.case / "50_public_apis.md").unlink()
        self.assertEqual([(f["code"], f["severity"]) for f in gate.check(self.case, 5)["findings"]],
                         [("STATE-MISSING", "info")])


class Scenario(Case):
    def setUp(self):
        super().setUp()
        self.session = scenario.Session(self.root / "session", self.case)
        self.asked = []
        self.here("state0_round", "questions.ask")
        patch("questions_workbench.service.ask_round", side_effect=self.round).start()
        patch.object(scenario.authoring_advance, "_confirmed", return_value={"engine": "direct"}).start()

    def round(self, case, state, provider, factory_root=None):
        self.asked.append(state)
        return {"round": "round-02", "closed": True, "owner_questions": []}

    def here(self, step, action):
        patch.object(scenario, "next_action", return_value={
            "step": step, "action": action, "state": int(step[5]) if step else None, "graph_action": action,
            "codes": {}}).start()

    def run_it(self, reply="", **options):
        self.worker = Worker(reply)
        return scenario.run(self.case, self.session, decisions=options.pop("decisions", []),
                            consents=options.pop("consents", []), worker=self.worker, asker=None, **options)

    def test_a_round_needs_a_consent_and_one_consent_pays_for_one(self):
        self.assertEqual(self.run_it()["stopped"], "consent")
        self.assertEqual(self.run_it(consents=["round:1"])["stopped"], "consent")
        self.assertEqual(self.asked, [])
        self.assertEqual(self.run_it(consents=["round:0"])["stopped"], "commit")
        self.assertEqual(self.asked, [0])
        again = scenario.Session(self.root / "session", self.case)
        self.assertEqual(again.data["consents"], ["round:1"])
        self.assertEqual(self.run_it()["stopped"], "consent")

    def test_a_failed_round_has_spent_its_consent(self):
        with patch("questions_workbench.service.ask_round", side_effect=RuntimeError("cut off")):
            with self.assertRaises(RuntimeError):
                self.run_it(consents=["round:0"])
        self.assertEqual(self.run_it()["stopped"], "consent")

    def test_a_round_reads_only_committed_text(self):
        self.frame.write_text(FRAME + "\nx\n")
        self.assertEqual(self.run_it(consents=["round:0"])["stopped"], "commit")
        self.assertEqual(self.asked, [])

    def test_a_revision_waits_to_be_read_and_is_submitted_unchanged(self):
        self.here("state0_round", "delegate.repair")
        stop = self.run_it(json.dumps(answer()))
        self.assertEqual(stop["stopped"], "read_revision")
        self.assertIn("+ It asks for no name", Path(stop["preview"]).read_text())
        self.assertEqual(self.frame.read_text(), FRAME)
        self.assertEqual(self.run_it()["stopped"], "read_revision")
        self.assertEqual(self.worker.asked, [])  # a waiting revision is not written twice
        scenario.accept(self.case, self.session)
        self.assertIn("asks for no name", self.frame.read_text())
        self.assertIsNone(self.session.data["pending"])
        with self.assertRaises(scenario.ScenarioError):
            scenario.accept(self.case, self.session)

    def test_a_rejected_revision_leaves_the_case_alone(self):
        self.here("state0_round", "delegate.repair")
        self.run_it(json.dumps(answer()))
        scenario.reject(self.session, "too wide")
        self.assertEqual(self.frame.read_text(), FRAME)
        self.assertEqual(self.session.data["log"][-1]["why"], "too wide")

    def test_an_owner_decision_starts_at_state_0(self):
        self.here("state2_round", "questions.ask")
        self.run_it(json.dumps(answer()), decisions=["OR-1"])
        self.assertEqual(list(self.worker.asked[0]["decisions"]), ["OR-1"])
        self.assertEqual(self.session.data["pending"]["state"], 0)

    def test_the_owner_s_steps_stop_and_ask_nothing(self):
        for action, who in (("owner.answer", "owner"), ("research.run", "owner"), ("decision.route", "owner"),
                            ("dispose", "orchestrator"), ("repair_tool_run", "orchestrator")):
            self.here("state2_owner", action)
            stop = self.run_it(consents=[])
            self.assertEqual((stop["stopped"], stop["who"]), (action, who))
            self.assertEqual((self.asked, self.worker.asked), ([], []))

    def test_the_session_stays_outside_the_case(self):
        with self.assertRaises(scenario.ScenarioError):
            scenario.Session(self.case / "session", self.case)


class Order(Case):
    def test_an_earlier_state_is_closed_before_a_later_one_is_asked(self):
        order = graphs.REPAIR_ORDER
        self.assertEqual(sorted(order, key=lambda step: step[:6]), list(order))
        ready = {"ready": True, "outcome": "reported", "errors": 0, "codes": {}}
        results = {name: dict(ready) for name in order}
        for name in ("state2_round", "state1_round", "state0_round"):
            results[name] = {**ready, "ready": False}
            decision = graphs.GRAPHS["repair"].decide(results, snapshot="s", tools="t")
            self.assertEqual((decision["step"], decision["action"]), (name, "questions.ask"))

    def test_the_design_route_begins_with_the_repair_route(self):
        order = graphs.DESIGN_ORDER
        self.assertEqual(order[:len(graphs.REPAIR_ORDER)], graphs.REPAIR_ORDER)
        self.assertEqual(sorted(order, key=lambda step: step[:6]), list(order))
        ready = {"ready": True, "outcome": "reported", "errors": 0, "codes": {}}
        results = {name: dict(ready) for name in order}
        for name, action in (("state5_round", "questions.ask"), ("state3_form", "author_state"),
                             ("state2_round", "questions.ask")):
            results[name] = {**ready, "ready": False}
            decision = graphs.GRAPHS["design"].decide(results, snapshot="s", tools="t")
            self.assertEqual((decision["step"], decision["action"]), (name, action))

    def test_a_contradiction_is_revised_while_it_stands_and_asked_once_it_is_gone(self):
        found = {"step": "state0_round", "action": "dispose_topics", "codes": {}}
        with patch.object(graphs, "first_open", return_value=found), \
                patch("questions_workbench.service.status", return_value={}):
            self.assertEqual(scenario.next_action(self.case)["action"], "delegate.repair")
            self.frame.write_text(FRAME.replace("holds no name", "asks for no name"))
            self.assertEqual(scenario.next_action(self.case)["action"], "questions.ask")
        with patch.object(graphs, "first_open", return_value=found), \
                patch("questions_workbench.service.status", return_value={"awaiting_disposition": {"x": ["T2"]}}):
            self.assertEqual(scenario.next_action(self.case)["action"], "dispose")

    def test_the_example_frame_passes_its_own_gates(self):
        self.assertTrue(design_state0.check(self.case)["ready"], design_state0.check(self.case)["findings"])
        self.assertFalse([f for f in design_lint.lint_project(self.case, state=1).findings if f.severity == "error"])


if __name__ == "__main__":
    unittest.main()
