"""Which State 2 questions are pending, which state owns each, and which are the owner's.

Reading never invokes a model. A classification is kept for each question by
its own digest: a question added, answered or changed leaves the others classified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import decision_answer
import decision_review
import design_index
from questions_workbench import ownership
from questions_workbench.provider import ClaudeCliProvider

REPORT = "decision-route-state2.json"
SCHEMA = "spec_workbench_decision_route.v1"
PROVIDER = "claude-cli:haiku"
DISPUTED = ("check_previous", "clarify")


def latest(paths) -> Path | None:
    numbered = [(int(p.stem.split("-")[-1]), p) for p in paths if p.stem.split("-")[-1].isdigit()]
    return max(numbered)[1] if numbered else None


def questions(case: Path) -> dict[str, dict[str, Any]]:
    """The indexed open questions, the owner questions of the latest research and those of the latest round.

    A round's other topics are the author's: their dispositions close them. A disposed topic is closed here too.
    """
    items: dict[str, dict[str, Any]] = {}

    def add(key: str, question: str, reason: str = "", shown: dict[str, Any] | None = None) -> None:
        if not str(question).strip() or key in items:
            raise ValueError(f"missing or duplicate decision: {key}")
        items[key] = {"question": str(question).strip(), "owner_reason": str(reason or "").strip(),
                      "for_owner": {name: (shown or {})[name] for name in ("recommendation", "why", "options", "consequences")
                                    if (shown or {}).get(name)}}

    try:
        for q in design_index.list_items(case, state=2, kind="open_question"):
            src = q["source"]
            lines = (case / src["path"]).read_text(encoding="utf-8").splitlines()
            add(q["key"], "\n".join(lines[src["start_line"] - 1:src["end_line"]]))
        report = latest(case.glob("research/state2/research-*.json"))
        if report:
            for n, q in enumerate(json.loads(report.read_text(encoding="utf-8"))["owner_questions"], 1):
                add(f"{report.stem}:{n}", q["situation"], q.get("owner_reason", ""), q)
        folder = latest(case.glob("questions/state2/round-*"))
        if folder and (folder / "summary.json").is_file():
            path = folder / "dispositions.json"
            entries = json.loads(path.read_text(encoding="utf-8"))["dispositions"] if path.is_file() else []
            disposed = {entry["topic"] for entry in entries}
            for q in json.loads((folder / "summary.json").read_text(encoding="utf-8")).get("owner_questions") or []:
                if q["topic"] not in disposed:
                    add(f"{folder.name}:{q['topic']}", q["question"], shown=q)
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"the State 2 questions cannot be read: {error!r}") from error
    return items


def _prompt() -> str:
    return ownership.FILTER.read_text(encoding="utf-8").strip().replace(" (an estimate service called PresuPro)", "")


def _asked(item: dict[str, Any]) -> dict[str, str]:
    statement = ownership.without_hints(item["question"], keep=True)
    if not statement:
        raise ValueError("a question without a statement cannot be classified")
    return {"statement": statement, "surrounding_text": ownership.without_hints(item["owner_reason"])[:700]}


def _digest(prompt: str, asked: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps([prompt, asked], sort_keys=True).encode()).hexdigest()


def destination(row: dict[str, Any]) -> str:
    owner = row["owning_state"]
    if row["confidence"] == "low" or owner in ownership.UNDECIDED:
        return "clarify"
    if owner == "outside_method":
        return "outside"
    return "check_previous" if owner < 2 else "defer" if owner > 2 else "current"


def _rows(case: Path) -> dict[str, Any]:
    try:
        record = json.loads((case / REPORT).read_text(encoding="utf-8"))
        if record["schema_version"] != SCHEMA or record["provider"] != PROVIDER:
            return {}
        return dict(record["rows"])
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return {}


def classified(case: Path) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """The route of every question that has one, and the questions still to classify."""
    items, prompt = questions(case), _prompt()
    closed = decision_answer.answered(case, {key: item["question"] for key, item in items.items()})
    kept, routes, unrouted = _rows(case), {}, []
    for key, item in items.items():
        if key in closed:
            routes[key] = {"destination": "answered", "decisions": closed[key], "question": item["question"]}
            continue
        try:
            if kept[key]["digest"] != _digest(prompt, _asked(item)):
                raise ValueError("the question changed")
            row = ownership.parse(json.dumps([dict(kept[key]["answer"], statement_id=key)]), [key], detailed=True)[key]
        except (KeyError, TypeError, ValueError):
            unrouted.append(key)
            continue
        routes[key] = dict(row, destination=destination(row), question=item["question"])
    return routes, unrouted


def disputed(case: Path) -> dict[str, dict[str, str]]:
    """Classified questions whose owner is an earlier state or unclear, with the author's hints kept for the judge."""
    items = questions(case)
    return {key: {"statement": items[key]["question"], "surrounding_text": items[key]["owner_reason"]}
            for key, row in classified(case)[0].items() if row["destination"] in DISPUTED}


def reviewed(case: Path) -> tuple[dict[str, dict[str, Any]], list[str], list[str]]:
    """Routes with the judge's verdicts applied, the questions to judge, and those the judge left unsettled."""
    routes, unrouted = classified(case)
    asked = disputed(case)
    verdicts = decision_review.verdicts(case, _prompt(), asked) if asked else {}
    for key, verdict in verdicts.items():
        routes[key] = dict(routes[key], review=verdict, destination=verdict["verdict"],
                           initial_state=routes[key]["owning_state"], owning_state=verdict["state"])
    held = [key for key, verdict in verdicts.items() if verdict["verdict"] in ("unresolved", "previous_missing")]
    return routes, [key for key in asked if key not in verdicts], held


def status(case: Path) -> tuple[str, dict[str, dict[str, Any]]]:
    """The first open question step, or ``ready`` when no question of State 2 is pending."""
    unrouted = classified(case)[1]
    routes, unjudged, held = reviewed(case)
    operation = "decision.route" if unrouted else "decision.review" if unjudged else "decision.hold" if held else \
        "owner.answer" if any(row["destination"] == "current" for row in routes.values()) else "ready"
    return operation, routes


def owner_questions(case: Path) -> list[dict[str, Any]]:
    """What only the owner can settle, the original wording beside what a review left of it."""
    items, result = questions(case), []
    for key, route in reviewed(case)[0].items():
        if route["destination"] == "current":
            result.append({"key": key, "question": items[key]["question"], **items[key]["for_owner"],
                           **({"owner_reason": items[key]["owner_reason"]} if items[key]["owner_reason"] else {}),
                           **({"remaining": route["review"]["remaining"]} if "review" in route else {})})
    return result


def prepare(case: Path) -> tuple[str, dict[str, str], list[dict[str, str]]]:
    """The classifier's prompt, the question behind each statement id, and the statements."""
    items = questions(case)
    keys = {f"S-{n:03}": key for n, key in enumerate(classified(case)[1], 1)}
    return _prompt(), keys, [dict(statement_id=i, **_asked(items[key])) for i, key in keys.items()]


def run(case: Path, provider: Any) -> tuple[str, dict[str, dict[str, Any]]]:
    prompt, keys, batch = prepare(case)
    if not batch:
        raise ValueError("no State 2 question waits for a classification")
    digests = {keys[item["statement_id"]]: _digest(prompt, {k: v for k, v in item.items() if k != "statement_id"})
               for item in batch}
    with decision_review.preserve_failure("route") as responses:
        rows = {}
        for start in range(0, len(batch), 70):
            group = batch[start:start + 70]
            expected = [item["statement_id"] for item in group]
            answer = decision_review.ask(provider, prompt, ownership.batch_text(group), responses,
                                         lambda raw: ownership.parse(raw, expected, detailed=True))
            for i, row in answer.items():
                rows[keys[i]] = {"digest": digests[keys[i]],
                                 "answer": {k: v for k, v in row.items() if k != "statement_id"}}
        if prepare(case)[1:] != (keys, batch):
            raise ValueError("decision inputs changed during classification")
        live = questions(case)
        decision_review.write(case / REPORT, SCHEMA, provider.name,
                              {**{k: v for k, v in _rows(case).items() if k in live}, **rows},
                              [item["usage"] for item in responses])
    return status(case)


def review(case: Path, provider: Any) -> tuple[str, dict[str, dict[str, Any]]]:
    if not reviewed(case)[1]:
        raise ValueError("no question waits for a review")

    def pending() -> dict[str, dict[str, str]]:
        waiting = reviewed(case)[1]
        return {key: item for key, item in disputed(case).items() if key in waiting}

    decision_review.run(case, provider, _prompt(), pending, set(questions(case)))
    return status(case)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--owner", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.review and args.preview:
            waiting = reviewed(args.case)[1]
            result: Any = {key: item for key, item in disputed(args.case).items() if key in waiting}
        elif args.review:
            result = review(args.case, ClaudeCliProvider("haiku"))
        elif args.owner:
            result = owner_questions(args.case)
        elif args.status:
            result = status(args.case)
        elif args.preview:
            result = prepare(args.case)[2]
        else:
            result = run(args.case, ClaudeCliProvider("haiku"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, TypeError, RuntimeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
