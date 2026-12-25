"""The shadow of a State 1 round: read beside the round, without effect on it."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
from pathlib import Path

import pytest

import design_questions
from questions_workbench import service, shadow
from questions_workbench.provider import ClaudeCliProvider

PRODUCT = "# State 0 — Product\n\nAn applied price keeps its edition.\n"
MODELS = "# State 1 — Domain models\n\n## Model M01 — Price\n\n### Meaning\n\nA price of a line.\n"


class Recorded:
    """Answers in turn; keeps what it was asked."""

    def __init__(self, *answers: object):
        self.name, self.answers, self.asked = "recorded", list(answers), []

    def complete(self, instruction: str, text: str) -> tuple[str, dict]:
        self.asked.append((instruction, text))
        answer = self.answers.pop(0)
        return (answer(text) if callable(answer) else str(answer)), {"models": ["m"]}


def _case(tmp_path: Path) -> Path:
    case = tmp_path / "case"
    directory = case / "questions/state1/round-01"
    directory.mkdir(parents=True)
    texts = {"00_product.md": PRODUCT, "01_models.md": MODELS}
    for name, body in texts.items():
        (case / name).write_text(body, encoding="utf-8")
    questions = ["Who may change a price? This belongs to State 2.", "May the agent change it (R0-23)?",
                 "What is the identity of a price?", "Is the edition kept?"]
    points = [{"subject": "01_models.md: M01", "text": "A price of a line.", "question": q,
               "options": ["one", "two"]} for q in questions]
    for index, chosen in enumerate((points[:2], points[2:]), 1):
        (directory / f"review-{index}.json").write_text(json.dumps({"open_points": chosen}), encoding="utf-8")

    def topic(key: str, members: list[str], kind: str, blocking: bool) -> dict:
        return {"id": key, "topic": key, "members": members, "judgement": {"kind": kind, "blocking": blocking}}

    (directory / "summary.json").write_text(json.dumps({
        "state": 1, "round": "round-01", "provider": "codex-cli:x", "reviews": 2,
        "documents": {n: hashlib.sha256(b.encode()).hexdigest() for n, b in texts.items()},
        "topics": [topic("T1", ["r1.00", "r1.01"], "consequential_gap", True),
                   topic("T2", ["r2.00"], "answered", False), topic("T3", ["r2.01"], "consequential_gap", True)],
    }), encoding="utf-8")
    return case


def _owners(*owners: object):
    def answer(text: str) -> str:
        items = [json.loads(line) for line in text.splitlines()[1:] if line]
        return json.dumps([{"statement_id": i["statement_id"], "owning_state": o} for i, o in zip(items, owners)])
    return answer


def _judge(*rows: dict) -> str:
    return json.dumps({"judgements": [{"id": f"T{n}", **row} for n, row in enumerate(rows, 1)]})


VERDICTS = _judge({"kind": "missing", "answers": "owner"}, {"kind": "missing", "answers": "author"},
                  {"kind": "contradiction", "quotes": ["An applied price keeps its edition.", "not in the texts"]})


def _files(case: Path) -> dict[str, bytes]:
    return {str(p.relative_to(case)): p.read_bytes() for p in case.rglob("*") if p.is_file()}


def test_the_shadow_writes_one_file_and_leaves_the_round_as_it_was(tmp_path: Path) -> None:
    case = _case(tmp_path)
    before, status = _files(case), service.unit_summaries(case, 1)
    report = shadow.run(case, Recorded(_owners(2, "2", 1, 1)), Recorded(VERDICTS))
    after = _files(case)
    assert set(after) - set(before) == {os.path.join("questions", "state1", "round-01", "shadow-1.json")}
    assert {name: after[name] for name in before} == before
    assert service.unit_summaries(case, 1) == status
    assert [row["would"] for row in report["topics"]] == ["filtered", "author", "contradiction"]
    assert (report["counts"]["round_blocking"], report["counts"]["would_hold"]) == (2, 1)
    assert [row["judge"]["quotes_found"] for row in report["topics"]] == [True, True, False]
    again = shadow.run(case, Recorded(_owners(2, 2, 1, 1)), Recorded(VERDICTS))
    assert again["file"].endswith("shadow-2.json")


@pytest.mark.parametrize("owners", [(2, 1), (2, "ambiguous"), (2, "insufficient_context")])
def test_a_topic_leaves_only_when_every_question_of_it_does(tmp_path: Path, owners: tuple) -> None:
    report = shadow.run(_case(tmp_path), Recorded(_owners(*owners, 1, 1)), Recorded(VERDICTS))
    assert report["topics"][0]["would"] == "owner"


def test_the_filter_is_told_neither_the_state_nor_the_reviewer_nor_the_verdict(tmp_path: Path) -> None:
    asked = Recorded(_owners(2, 2, 1, 1))
    shadow.run(_case(tmp_path), asked, Recorded(VERDICTS))
    _, text = asked.asked[0]
    assert "Who may change a price?" in text and "May the agent change it?" in text
    for hint in ("State 2", "R0-23", "r1.00", "01_models.md", "consequential_gap", "round-01"):
        assert hint not in text


def test_the_judge_reads_the_texts_and_not_what_the_round_decided(tmp_path: Path) -> None:
    judging = Recorded(VERDICTS)
    shadow.run(_case(tmp_path), Recorded(_owners(2, 2, 1, 1)), judging)
    _, text = judging.asked[0]
    assert MODELS.strip() in text and PRODUCT.strip() in text
    assert "consequential_gap" not in text and "layer choice" not in text


@pytest.mark.parametrize("bad", ["no json", "[]", _owners(9, 1, 1, 1)])
def test_a_malformed_answer_is_asked_again_and_then_nothing_is_kept_in_the_case(tmp_path: Path, bad: object) -> None:
    case = _case(tmp_path)
    assert shadow.run(case, Recorded(bad, bad, _owners(2, 2, 1, 1)), Recorded(VERDICTS))["counts"]["judged"] == 3
    before = _files(case)
    with pytest.raises(service.QuestionRoundError, match="no usable answer in 3 attempts"):
        shadow.run(case, Recorded(bad, bad, bad), Recorded(VERDICTS))
    assert _files(case) == before


def test_an_answer_that_could_not_be_read_is_shown_and_kept_outside_the_case(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    case, kept = _case(tmp_path), tmp_path / "kept"
    kept.mkdir()
    monkeypatch.setattr(shadow.tempfile, "tempdir", str(kept))
    prose = "I cannot classify these.\n" + "x" * 400
    with pytest.raises(service.QuestionRoundError) as failure:
        shadow.run(case, Recorded(prose, "", prose), Recorded(VERDICTS))
    said = str(failure.value)
    assert "the answer began: 'I cannot classify these. xxx" in said and "the answer was empty" in said
    assert "x" * 200 not in said
    (file,) = kept.iterdir()
    assert str(file) in said
    assert json.loads(file.read_text(encoding="utf-8")) == {"provider": "recorded", "answers": [prose, "", prose]}


def test_a_missing_answer_must_say_who_gives_it(tmp_path: Path) -> None:
    unsaid = _judge({"kind": "missing"}, {"kind": "answered"}, {"kind": "answered"})
    with pytest.raises(service.QuestionRoundError, match="neither the author nor the owner"):
        shadow.run(_case(tmp_path), Recorded(_owners(2, 2, 1, 1)), Recorded(unsaid, unsaid, unsaid))


def test_a_round_whose_texts_are_gone_is_not_read_on_others(tmp_path: Path) -> None:
    case = _case(tmp_path)
    (case / "01_models.md").write_text(MODELS + "\nMore.\n", encoding="utf-8")
    with pytest.raises(service.QuestionRoundError, match="no commit of the case holds the texts"):
        shadow.run(case, Recorded(), Recorded())


def test_a_case_without_a_round_says_so(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert design_questions.main(["shadow", str(tmp_path)]) == 2
    assert "keeps no round" in capsys.readouterr().err


@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in for the CLI is a script")
def test_the_claude_login_pays_and_never_a_metered_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    binary = tmp_path / "claude"
    binary.write_text(f"""#!{sys.executable}
import json, os, sys
print(json.dumps({{"result": json.dumps([sys.argv[1:], sys.stdin.read(), sorted(os.environ), os.listdir(".")]),
                   "modelUsage": {{"claude-haiku-x": {{}}}}, "usage": {{"output_tokens": 3}}}}))
""", encoding="utf-8")
    binary.chmod(binary.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("DESIGN_QUESTIONS_CLAUDE_BIN", str(binary))
    for name in ClaudeCliProvider.METERED:
        monkeypatch.setenv(name, "set")
    answer, usage = ClaudeCliProvider("haiku").complete("instruction", "text")
    arguments, text, environment, files = json.loads(answer)
    assert not set(environment) & set(ClaudeCliProvider.METERED)
    assert (text, files) == ("text", [])
    assert arguments[arguments.index("--model") + 1] == "haiku"
    assert arguments[arguments.index("--tools") + 1] == ""
    assert usage == {"models": ["claude-haiku-x"], "output_tokens": 3}


def test_a_missing_cli_is_an_error_and_not_an_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DESIGN_QUESTIONS_CLAUDE_BIN", "no-such-claude")
    with pytest.raises(RuntimeError, match="did not answer"):
        ClaudeCliProvider("haiku").complete("instruction", "text")
