"""One judgement per check, kept by digest (owner review of #156, 2026-11-08)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import witness_judgement as wj  # noqa: E402

CHECK = "def test_once():\n    assert ledger.record('a') is REFUSED  # INV-001\n"


RUN = {"cwd": "../..", "command": ["python", "verification/once.py", "--full"], "effective_cwd": "."}


def material(decision="A01", item="- INV-001: refused. [witness: verification:once]", text=CHECK,
             statements=("INV-001: an entry is counted once",), status="available", reason=None,
             declaration=RUN):
    return {"decision": decision, "witness": "verification:once", "item": item, "invariants": ["INV-001"],
            "statements": list(statements), "status": status, "reason": reason, "declaration": declaration,
            "files": [{"path": "verification/once.py", "sha256": wj._sha(text), "text": text}]}


class Provider:
    name = "fake"

    def __init__(self, answer):
        self.answer = answer
        self.calls: list[str] = []

    def complete(self, instruction, text):
        self.calls.append(text)
        return json.dumps(self.answer), {}


def asserts(quote="assert ledger.record('a') is REFUSED  # INV-001", ids=("I1",), outcome="asserts"):
    return {"verdicts": [{"id": i, "outcome": outcome, "quotes": [quote], "why": "refuses a second record"}
                         for i in ids]}


def test_a_judgement_is_kept_by_digest_and_read_back_per_binding(tmp_path):
    materials = [material()]
    provider = Provider(asserts())
    assert wj.verdicts(tmp_path, materials)[0]["outcome"] == "not_checked"   # nothing judged yet
    wj.judge(tmp_path, provider, materials)
    rows = wj.verdicts(tmp_path, materials)
    assert rows[0]["outcome"] == "asserts" and rows[0]["quotes"]
    digest = wj.group(materials)["verification:once"]["digest"]
    assert (tmp_path / "questions" / "checks" / "verification_once" / f"{digest}.json").is_file()
    wj.judge(tmp_path, provider, materials)
    assert len(provider.calls) == 1                                             # current: not judged again


def test_quotes_not_found_in_the_check_leave_the_binding_not_checked(tmp_path):
    materials = [material()]
    wj.judge(tmp_path, Provider(asserts(quote="assert something_else()")), materials)
    row = wj.verdicts(tmp_path, materials)[0]
    assert row["outcome"] == "not_checked" and "not found in the check" in row["reason"]
    wj.judge(tmp_path, Provider({"verdicts": []}), [material(item="- INV-001: other [witness: verification:once]")])
    assert wj.verdicts(tmp_path, [material(item="- INV-001: other [witness: verification:once]")])[0][
        "outcome"] == "not_checked"


def test_does_not_needs_no_quote_and_partial_needs_one(tmp_path):
    materials = [material()]
    wj.judge(tmp_path, Provider({"verdicts": [{"id": "I1", "outcome": "does_not", "quotes": [], "why": "x"}]}),
             materials)
    assert wj.verdicts(tmp_path, materials)[0]["outcome"] == "does_not"
    other = [material(item="- INV-001: again [witness: verification:once]")]
    wj.judge(tmp_path, Provider({"verdicts": [{"id": "I1", "outcome": "partial", "quotes": []}]}), other)
    assert wj.verdicts(tmp_path, other)[0]["outcome"] == "not_checked"


def test_a_check_over_the_input_limit_is_not_judged_and_not_cut(tmp_path, monkeypatch):
    monkeypatch.setattr(wj, "INPUT_LIMIT", 100)
    provider = Provider(asserts())
    record = wj.judge(tmp_path, provider, [material(text=CHECK * 10)])[0]
    assert provider.calls == [] and record["status"] == "not_checked" and "exceed" in record["reason"]
    assert wj.verdicts(tmp_path, [material(text=CHECK * 10)])[0]["outcome"] == "not_checked"


def test_unreadable_material_is_not_judged(tmp_path):
    provider = Provider(asserts())
    unreadable = [material(status="not_checked", reason="the command names no readable file")]
    wj.judge(tmp_path, provider, unreadable)
    assert provider.calls == []
    assert wj.verdicts(tmp_path, unreadable)[0]["reason"] == "the command names no readable file"


def test_the_digest_follows_files_items_and_stated_invariants_only():
    base = wj.group([material()])["verification:once"]["digest"]
    assert wj.group([material(text=CHECK + "# changed\n")])["verification:once"]["digest"] != base
    assert wj.group([material(item="- INV-001: refused twice. [witness: verification:once]")])[
        "verification:once"]["digest"] != base
    assert wj.group([material(statements=("INV-001: an entry is counted once, even on retry",))])[
        "verification:once"]["digest"] != base
    assert wj.group([material(), material(decision="A02")])["verification:once"]["digest"] != base
    assert wj.group([dict(material(), reason="ignored")])["verification:once"]["digest"] == base


def test_every_item_bound_to_a_check_is_judged_in_one_request(tmp_path):
    materials = [material(), material(decision="A07", item="- INV-001: kept. [witness: verification:once]")]
    provider = Provider(asserts(ids=("I1", "I2")))
    wj.judge(tmp_path, provider, materials)
    assert len(provider.calls) == 1 and "I1: A01" in provider.calls[0] and "I2: A07" in provider.calls[0]
    assert "invariant: INV-001: an entry is counted once" in provider.calls[0]
    assert [r["outcome"] for r in wj.verdicts(tmp_path, materials)] == ["asserts", "asserts"]


def test_a_changed_run_of_the_same_files_is_judged_again_and_shown(tmp_path):
    # review r4505323285: --full -> a subset; files and items unchanged
    provider = Provider(asserts())
    wj.judge(tmp_path, provider, [material()])
    assert '"--full"' in provider.calls[0] and '"effective_cwd": "."' in provider.calls[0]
    subset = {**RUN, "command": ["pytest", "verification/once.py", "-k", "subset"]}
    assert wj.verdicts(tmp_path, [material(declaration=subset)])[0]["outcome"] == "not_checked"
    wj.judge(tmp_path, provider, [material(declaration=subset)])
    assert len(provider.calls) == 2 and '"-k"' in provider.calls[1] and '"subset"' in provider.calls[1]
    assert "arguments that select a subset leave the rest unasserted" in provider.calls[1]


def test_an_unverified_answer_is_asked_again_and_verified_items_are_reused(tmp_path):
    # review r4505323288: a bad quote must not become a permanent judgement
    materials = [material(), material(decision="A07", item="- INV-001: kept. [witness: verification:once]")]
    good = "assert ledger.record('a') is REFUSED  # INV-001"
    first = Provider({"verdicts": [{"id": "I1", "outcome": "asserts", "quotes": [good], "why": "ok"},
                                   {"id": "I2", "outcome": "asserts", "quotes": ["not in the file"], "why": "?"}]})
    wj.judge(tmp_path, first, materials)
    assert [r["outcome"] for r in wj.verdicts(tmp_path, materials)] == ["asserts", "not_checked"]
    second = Provider(asserts(ids=("I1",)))
    wj.judge(tmp_path, second, materials)
    assert len(second.calls) == 1
    assert "I1: A07" in second.calls[0] and "A01" not in second.calls[0]     # only the unverified item
    assert [r["outcome"] for r in wj.verdicts(tmp_path, materials)] == ["asserts", "asserts"]
    digest = wj.group(materials)["verification:once"]["digest"]
    kept = tmp_path / "questions" / "checks" / "verification_once"
    assert (kept / f"{digest}.attempt-1.json").is_file()                     # the earlier attempt is kept
    third = Provider(asserts())
    wj.judge(tmp_path, third, materials)
    assert third.calls == []                                                 # all verified: reused


def _checks(count):
    return [{**material(), "witness": f"verification:check_{n}"} for n in range(count)]


def test_checks_are_judged_at_once_and_returned_in_order(tmp_path):
    import threading

    together = threading.Barrier(wj.WORKERS, timeout=10)  # breaks unless WORKERS requests are open at once

    class Waiting(Provider):
        def complete(self, instruction, text):
            together.wait()
            return super().complete(instruction, text)

    materials = _checks(wj.WORKERS)
    done = wj.judge(tmp_path, Waiting(asserts()), materials)
    assert [r["witness"] for r in done] == [m["witness"] for m in materials]
    assert {r["outcome"] for r in wj.verdicts(tmp_path, materials)} == {"asserts"}


def test_a_failed_request_keeps_the_other_judgements_and_is_named(tmp_path):
    class Failing(Provider):
        def complete(self, instruction, text):
            if "BOUND TO verification:check_1 " in text:
                raise RuntimeError("no answer")
            return super().complete(instruction, text)

    materials = _checks(4)
    with pytest.raises(RuntimeError, match="1 of 4 checks were not judged.*check_1: no answer"):
        wj.judge(tmp_path, Failing(asserts()), materials)
    assert [r["outcome"] for r in wj.verdicts(tmp_path, materials)] == ["asserts", "not_checked", "asserts", "asserts"]
    again = Provider(asserts())
    wj.judge(tmp_path, again, materials)
    assert len(again.calls) == 1                                                # only the one left


def test_the_judge_is_told_whether_the_selected_test_is_defined(tmp_path):
    text = "import x\n\n\nclass TestLedger:\n    def test_in(self):\n        assert 1\n\n\n" + CHECK
    def told(selector):
        run = {**RUN, "command": ["pytest", f"verification/once.py::{selector}"]}
        return wj.judge_input(wj.group([material(text=text, declaration=run)])["verification:once"])
    assert "- test_once is defined in verification/once.py at line 9" in told("test_once[a::b]")
    assert "- TestLedger::test_in is defined in verification/once.py at line 5" in told("TestLedger::test_in")
    assert "- test_gone is not defined at that place in verification/once.py" in told("test_gone")
    assert "Read from the code" not in wj.judge_input(wj.group([material()])["verification:once"])
    assert "says is not defined: it asserts nothing" in " ".join(wj.INSTRUCTION.split())
