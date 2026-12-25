"""A second reading of a kept State 1 round, beside it and without effect on it.

The round of State 1 asks its judge at once whose question a topic is, whether the
texts answer it and whether it blocks. The shadow separates the two: a filter says
which state owns each reviewer's question, and a judge of State 1 alone says what is
left and who has to answer it, the author or the owner. It reads what the round kept
(its reviews, its topics, the texts at their digests) and writes `shadow-<n>.json` in
the round's directory. No code of a round reads that file: it blocks nothing, closes
nothing and disposes of nothing (owner decision 2026-12-25).

The two instructions are the files of `shadow_state1/`, as they were tried on the five
State 1 rounds of PresuPro (branch experiment/haiku-stage-classifier).
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

from . import judge, prompts, service
from .provider import Provider

STATE = 1
SCHEMA = "spec_workbench_round_shadow.v1"
INSTRUCTIONS = Path(__file__).resolve().parent / "shadow_state1"
BATCH = 70
ATTEMPTS = 3
SHOWN_CHARACTERS = 160
CONTEXT_CHARACTERS = 700
UNDECIDED = ("ambiguous", "insufficient_context")
OWNERS = (*range(8), "outside_method", *UNDECIDED)
KINDS = ("not_ours", "contradiction", "answered", "missing")
ANSWERS = ("author", "owner")


def without_hints(text: str, keep: bool = False) -> str:
    """The text without what tells its state: decision ids, file names and the
    sentences that name a state. With `keep`, a text that is all such sentences stays."""
    text = re.sub(r"\s+", " ", str(text)).strip()
    text = re.sub(r"\s*\((?:[^()]*\b(?:R0|OR|INV|OQ)-\d+[^()]*)\)", "", text)
    text = re.sub(r"\b0\d_\w+\.(?:md|json):?", "", text)
    sentences = re.split(r"(?<=[.?!;])\s+", text)
    kept = [s for s in sentences if not re.search(r"\bStates? \d|этап", s)]
    text = " ".join(kept if kept or not keep else sentences)
    text = re.sub(r"\b(?:R0|OR|OQ)-\d+\b", "an accepted decision", text)
    return re.sub(r"\bStates? \d( action| actions)?", r"the accepted document\1", text)


def _answer(provider: Provider, instruction: str, text: str, read: Callable[[str], Any]) -> tuple[Any, dict[str, Any]]:
    """One answer that `read` accepts; a malformed one is asked again. When none is
    usable the error shows how each began and names a file outside the case that
    holds them whole: an answer that could not be read is the only evidence of why."""
    reasons, answers = [], []
    for _ in range(ATTEMPTS):
        answer, usage = provider.complete(instruction, text)
        try:
            return read(answer), usage
        except (ValueError, KeyError, TypeError) as exc:
            answers.append(str(answer))
            began = re.sub(r"\s+", " ", answers[-1]).strip()[:SHOWN_CHARACTERS]
            reasons.append(f"{exc}; the answer began: {began!r}" if began else f"{exc}; the answer was empty")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", prefix="design-questions-shadow-unread-", suffix=".json",
                                     delete=False) as kept:
        json.dump({"provider": provider.name, "answers": answers}, kept, ensure_ascii=False, indent=1)
    raise service.QuestionRoundError(f"{provider.name}: no usable answer in {ATTEMPTS} attempts ({' | '.join(reasons)}); "
                                     f"the answers are kept whole in {kept.name}")


def _rows(rows: Any, key: str, expected: list[str]) -> dict[str, dict[str, Any]]:
    found = {str(row[key]): row for row in rows}
    if len(found) != len(rows) or set(found) != set(expected):
        raise ValueError(f"answers {sorted(set(expected) ^ set(found))[:5]} are missing, repeated or not asked")
    return found


def _owners(answer: str, expected: list[str]) -> dict[str, Any]:
    owners = {}
    for key, row in _rows(json.loads(answer[answer.index("["): answer.rindex("]") + 1]), "statement_id", expected).items():
        owner = row["owning_state"]
        owner = int(owner) if isinstance(owner, str) and owner.isdigit() else owner
        if owner not in OWNERS or isinstance(owner, bool):
            raise ValueError(f"{key}: no such owner: {owner!r}")
        owners[key] = owner
    return owners


def _verdicts(answer: str, expected: list[str]) -> dict[str, dict[str, Any]]:
    verdicts = _rows(service._json_object(answer)["judgements"], "id", expected)
    for key, row in verdicts.items():
        if row.get("kind") not in KINDS:
            raise ValueError(f"{key}: no such kind: {row.get('kind')!r}")
        if row["kind"] == "missing" and row.get("answers") not in ANSWERS:
            raise ValueError(f"{key}: a missing answer names neither the author nor the owner")
    return verdicts


def _holds(away: bool, verdict: dict[str, Any]) -> str:
    """What the topic would ask, were the shadow the round: an owner's decision or a
    contradiction would hold the state, the author's repairs would be a list."""
    if away:
        return "filtered"
    if verdict["kind"] == "missing":
        return str(verdict["answers"])
    return "contradiction" if verdict["kind"] == "contradiction" else "nothing"


def _round_directory(case: Path, name: str | None) -> Path:
    kept = sorted(service.rounds_dir(case, STATE).glob("round-*/summary.json"), key=service._round_number)
    found = [path.parent for path in kept if name in (None, path.parent.name)]
    if not found:
        raise service.QuestionRoundError(f"State {STATE} of {case} keeps no {name or 'round'}")
    return found[-1]


def run(case: Path, asker: Provider, judging: Provider, round_name: str | None = None) -> dict[str, Any]:
    directory = _round_directory(case, round_name)
    summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    judged = [topic for topic in summary["topics"] if topic.get("id") and topic.get("judgement")]
    if not judged:
        raise service.QuestionRoundError(f"{directory.name} judged no topic; there is nothing to compare")
    texts = service._texts_with_digests(case, summary["documents"], None)
    if texts is None:
        raise service.QuestionRoundError(f"no commit of the case holds the texts {directory.name} was asked on")
    points = {}
    for index in range(1, summary["reviews"] + 1):
        review = json.loads((directory / f"review-{index}.json").read_text(encoding="utf-8"))
        points.update({f"r{index}.{n:02d}": point for n, point in enumerate(review["open_points"])})
    members = [member for topic in judged for member in topic["members"]]
    # numbered afresh: the id of a point says which reviewer raised it
    asked = {f"Q-{n:03d}": member for n, member in enumerate(members, 1)}
    items = [{"statement_id": key, "statement": without_hints(points[member].get("question", ""), keep=True),
              "surrounding_text": without_hints(f"{points[member].get('subject', '')}. {points[member].get('text', '')}")
              [:CONTEXT_CHARACTERS]} for key, member in asked.items()]
    batches = [items[start:start + BATCH] for start in range(0, len(items), BATCH)]
    filter_instruction, judge_instruction = ((INSTRUCTIONS / name).read_text(encoding="utf-8").strip()
                                             for name in ("filter.md", "judge.md"))
    topics = [{"id": t["id"], "topic": t["topic"], "points": [service.point_text(points[m], choices=False)
                                                                for m in t["members"]]}
              for t in judged]
    judge_text = prompts.judge_input(prompts.ask_input(texts[0]), topics, None)

    def ask_filter(batch: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
        text = "ITEMS\n" + "\n".join(json.dumps(item, ensure_ascii=False) for item in batch) + "\n"
        return _answer(asker, filter_instruction, text, lambda a: _owners(a, [i["statement_id"] for i in batch]))

    with ThreadPoolExecutor(max_workers=4) as pool:
        judging_now = pool.submit(_answer, judging, judge_instruction, judge_text,
                                  lambda a: _verdicts(a, [t["id"] for t in judged]))
        filtered = list(pool.map(ask_filter, batches))
        verdicts, judge_usage = judging_now.result()
    owners = {asked[key]: owner for answers, _ in filtered for key, owner in answers.items()}
    corpus = judge._norm("\n".join(body for _, _, body in texts[0]))
    rows = []
    for topic in judged:
        mine, verdict = {m: owners[m] for m in topic["members"]}, verdicts[topic["id"]]
        # a topic leaves only when every question of it does; a doubt keeps it
        away = all(owner != STATE and owner not in UNDECIDED for owner in mine.values())
        quotes = [str(q) for q in verdict.get("quotes") or [] if q]
        rows.append({"id": topic["id"], "topic": topic["topic"],
                     "round": {"kind": topic["judgement"]["kind"], "blocking": bool(topic["judgement"].get("blocking"))},
                     "filter": {"owners": mine, "away": away},
                     "judge": {**{k: verdict.get(k) for k in ("kind", "changes", "owner_state", "answers", "why")},
                               "quotes": quotes, "quotes_found": all(judge._norm(q) in corpus for q in quotes)},
                     "would": _holds(away, verdict)})
    digest = lambda text: hashlib.sha256(text.encode("utf-8")).hexdigest()  # noqa: E731
    report = {
        "schema_version": SCHEMA, "state": STATE, "round": directory.name, "effect": "none",
        "round_provider": summary["provider"], "documents": summary["documents"],
        "filter": {"provider": asker.name, "instruction": digest(filter_instruction), "usage": [u for _, u in filtered]},
        "judge": {"provider": judging.name, "instruction": digest(judge_instruction), "usage": judge_usage},
        "counts": {"judged": len(rows), "round_blocking": sum(r["round"]["blocking"] for r in rows),
                   "would": dict(Counter(r["would"] for r in rows)),
                   "would_hold": sum(r["would"] in ("owner", "contradiction") for r in rows)},
        "topics": rows,
    }
    taken = [int(p.stem.split("-")[1]) for p in directory.glob("shadow-*.json") if p.stem.split("-")[1].isdigit()]
    path = directory / f"shadow-{max(taken, default=0) + 1}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {**report, "file": str(path)}


def human(report: dict[str, Any]) -> str:
    counts, order = report["counts"], ("contradiction", "owner", "author", "nothing", "filtered")
    lines = [f"Shadow of State {report['state']} {report['round']} (no effect on the round): judged={counts['judged']} "
             f"round_blocking={counts['round_blocking']} would_hold={counts['would_hold']} "
             + " ".join(f"{name}={counts['would'].get(name, 0)}" for name in order)]
    for name in order:
        for row in (r for r in report["topics"] if r["would"] == name):
            round_said = row["round"]["kind"] + (", BLOCKING" if row["round"]["blocking"] else "")
            lines.append(f"  [{name}] {row['id']} {row['topic']} <round: {round_said}>"
                         + ("" if row["judge"]["quotes_found"] else " (a quote is not in the texts)"))
    lines.append(f"  kept in {report['file']}")
    return "\n".join(lines)
