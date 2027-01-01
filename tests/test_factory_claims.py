"""Gaps the Factory proved (tools/factory_claims.py) and the graph that holds them open."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

import factory_claims as claims
from kernel_workbench import graphs

BOUND = {"snapshot": "s", "tools": "t"}


def _row(passed: int, failed: int, unmeasured: int = 0) -> dict:
    return {"passed": passed, "failed": failed, "unmeasured": unmeasured, "errors": ["FAILED tests/test_x.py::test_tax"]}


def _claim(number: int, verdict: str, before: dict, after: dict) -> dict:
    return {"id": f"C{number:02d}", "scope": "total", "spec_line": "total: [BEHAVIOR] MUST return the price",
            "question_for": "owner", "owner_answer": "private words",
            "reports": [{"model": "codex:a", "missing": "what is the tax rate?", "chosen": "private code", "alternatives": ""}],
            "checks": [{"fact": "total: [BEHAVIOR] MUST add 21% tax", "source": "A07 rule 2", "verdict": verdict,
                        "factory_commit": "c0ffee", "before": {"codex:a": before}, "after": {"codex:a": after}}]}


RECORD = {"schema_version": claims.FACTORY_SCHEMA, "project": "shop", "module": "orders", "local_spec_sha256": "ab" * 32,
          "claims": [_claim(1, "proven", _row(0, 2), _row(3, 0)), _claim(2, "not_proven", _row(0, 1), _row(0, 1))]}
KEY = "orders-abababab-C01"


@pytest.fixture
def case(tmp_path: Path) -> Path:
    root = tmp_path / "shop"
    root.mkdir()
    (root / "02_rules.md").write_text("# State 2 — Rules\n\n1. The total is the price.\n", encoding="utf-8")
    (root / "80_notes.md").write_text("# State 7 — Notes\n\ntotal: [BEHAVIOR] MUST return the price\n", encoding="utf-8")
    return root


def _send(case: Path, record: dict = RECORD) -> dict:
    path = case.parent / "claims.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    return claims.take(case, path)


def _step(case: Path) -> tuple[str, str]:
    graph = graphs.GRAPHS["claims"]
    served = {name: graph.served(case, name, factory_root=None, **BOUND) for name in graph.nodes}
    assert served == {name: graph.direct(case, name, factory_root=None, **BOUND) for name in graph.nodes}
    decided = graph.decide(served, **BOUND)
    return decided["step"], decided["action"]


def test_the_graph_leads_a_claim_to_its_state_and_opens_it_again(case):
    assert _step(case) == ("", "none")
    _send(case)
    assert _step(case) == ("claims_placed", "place_claim")
    claims.place(case, KEY, 2, "what a customer pays is a rule")
    assert _step(case) == ("claims_corrected", "correct_claim")
    rules = case / "02_rules.md"
    before = rules.read_text(encoding="utf-8")
    rules.write_text(before + "2. The total adds **21%**\n   tax.\n", encoding="utf-8")
    claims.correct(case, KEY, "The total adds 21% tax.")
    assert _step(case) == ("", "none")
    rules.write_text(before, encoding="utf-8")
    assert _step(case) == ("claims_corrected", "correct_claim")
    assert claims.status(case)["findings"][0]["code"] == "CLAIM-LOST"


def test_the_graph_stands_beside_the_main_route():
    assert not any("claims_placed" in other.nodes for name, other in graphs.GRAPHS.items() if name != "claims")


def test_only_proven_claims_enter_and_nothing_private_with_them(case):
    assert _send(case) == {"taken": [KEY], "left_unproven": ["C02"]}
    text = (case / claims.FILE).read_text(encoding="utf-8")
    assert "private" not in text and "test_tax" not in text
    assert claims.load(case)["claims"][KEY]["models"] == {"codex:a": {"before": "0/2", "after": "3/3"}}
    claims.place(case, KEY, 7, "a note")
    assert _send(case)["taken"] == []  # taken again, it keeps its place
    assert claims.load(case)["claims"][KEY]["placed"]["state"] == 7


@pytest.mark.parametrize("before,after", [(_row(1, 1), _row(1, 0)), (_row(0, 1), _row(1, 1)), (_row(0, 1), _row(1, 0, 1))])
def test_the_word_proven_is_held_to_its_counts(case, before, after):
    record = {**RECORD, "claims": [_claim(1, "proven", before, after)]}
    assert _send(case, record) == {"taken": [], "left_unproven": ["C01"]}
    assert not (case / claims.FILE).exists()


def test_a_correction_needs_a_changed_text_that_carries_the_passage(case):
    _send(case)
    with pytest.raises(claims.ClaimsError, match="place the claim"):
        claims.correct(case, KEY, "x")
    claims.place(case, KEY, 2, "a rule")
    with pytest.raises(claims.ClaimsError, match="not changed"):
        claims.correct(case, KEY, "The total is the price.")
    (case / "02_rules.md").write_text("# State 2 — Rules\n\n1. The total is the price with tax.\n", encoding="utf-8")
    with pytest.raises(claims.ClaimsError, match="does not carry"):
        claims.correct(case, KEY, "total: [BEHAVIOR] MUST return the price")  # of another state


def test_a_declined_claim_is_closed_with_its_reason(case):
    _send(case)
    with pytest.raises(claims.ClaimsError):
        claims.decline(case, KEY, " ")
    claims.decline(case, KEY, "the function goes away")
    assert claims.status(case)["ready"]


def test_a_broken_record_is_a_finding_and_a_foreign_file_is_refused(case, capsys):
    broken = copy.deepcopy(RECORD)
    del broken["claims"][0]["checks"][0]["before"]
    for record in ({"schema_version": "other"}, broken, []):
        with pytest.raises(claims.ClaimsError):
            _send(case, record)
    (case / claims.FILE).write_text("{", encoding="utf-8")
    assert _step(case) == ("claims_placed", "place_claim")
    assert claims.main(["take", str(case), "--claims", str(case / "absent.json")]) == 2
