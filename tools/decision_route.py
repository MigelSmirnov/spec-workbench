"""Independent State 2 ownership gate. Reading status never invokes a model."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import design_index
import decision_review
from questions_workbench import ownership
from questions_workbench.provider import ClaudeCliProvider

REPORT = "decision-route-state2.json"


def latest(paths):
    numbered = [(int(p.stem.split("-")[-1]), p) for p in paths if p.stem.split("-")[-1].isdigit()]
    return max(numbered)[1] if numbered else None


def inputs(case, *, originals=None):
    items = {}

    def add(key, question, context=""):
        statement = ownership.without_hints(question, keep=True)
        if not statement or key in items:
            raise ValueError(f"missing or duplicate decision: {key}")
        if originals is not None:
            originals[key] = {"title": question}
            if context:
                originals[key]["owner_reason"] = context
        items[key] = {"statement": statement, "surrounding_text": ownership.without_hints(context)[:700]}

    for q in design_index.list_items(case, state=2, kind="open_question"):
        src = q["source"]
        lines = (case / src["path"]).read_text(encoding="utf-8").splitlines()
        add(q["key"], "\n".join(lines[src["start_line"] - 1:src["end_line"]]))
    report = latest(case.glob("research/state2/research-*.json"))
    if report:
        data = json.loads(report.read_text(encoding="utf-8"))
        for n, q in enumerate(data["owner_questions"], 1):
            add(f"{report.stem}:{n}", q["situation"], q["owner_reason"])
    folder = latest(case.glob("questions/state2/round-*"))
    if folder and (folder / "summary.json").exists():
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        for n, topic in enumerate(summary.get("topics", []), 1):
            add(f"{folder.name}:{n}", topic["topic"])
    return items


def owner_questions(case, routes):
    """Keep the original scope visible even if review narrowed the question."""
    indexed = {q["key"]: q for q in design_index.list_items(case, state=2, kind="open_question")}
    originals = {}
    inputs(case, originals=originals)
    if originals.keys() != routes.keys():
        raise ValueError("decision inputs changed; check routing again")
    result = []
    for key, route in routes.items():
        if route["destination"] != "current":
            continue
        row = dict(indexed[key]) if key in indexed else {"key": key, **originals[key]}
        if "review" in route:
            row["remaining"] = route["review"]["remaining"]
        result.append(row)
    return result


def prepare(case):
    items = inputs(case)
    prompt = ownership.FILTER.read_text(encoding="utf-8").strip().replace(
        " (an estimate service called PresuPro)", "")
    keys = {f"S-{n:03}": key for n, key in enumerate(items, 1)}
    batch = [dict(statement_id=i, **items[key]) for i, key in keys.items()]
    digest = hashlib.sha256(json.dumps([prompt, keys, batch], sort_keys=True).encode()).hexdigest()
    return prompt, keys, batch, digest


def destination(row):
    owner = row["owning_state"]
    if row["confidence"] == "low" or owner in ownership.UNDECIDED:
        return "clarify"
    if owner == "outside_method":
        return "outside"
    return "check_previous" if owner < 2 else "defer" if owner > 2 else "current"


def classified(case):
    _, keys, _, digest = prepare(case)
    if not keys:
        return "ready", {}
    try:
        record = json.loads((case / REPORT).read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("keys") != keys or record["digest"] != digest or record["provider"] != "claude-cli:haiku":
            return "decision.route", {}
        rows = ownership.parse(json.dumps(record["answers"]), keys, detailed=True)
        routed = {key: dict(rows[i], destination=destination(rows[i])) for i, key in keys.items()}
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return "decision.route", {}
    if any(v["destination"] in ("check_previous", "clarify") for v in routed.values()):
        return "decision.review", routed
    return "ready", routed


def review_packet(case):
    operation, routes = classified(case)
    if operation != "decision.review":
        raise ValueError("no disputed decisions with valid classification")
    prompt, keys, batch, _ = prepare(case)
    originals = {}
    inputs(case, originals=originals)
    for item in batch:
        original = originals[keys[item["statement_id"]]]
        item.update(statement=original["title"], surrounding_text=original.get("owner_reason", ""))
    return decision_review.packet(case, prompt, batch, routes)


def status(case):
    operation, routes = classified(case)
    if operation == "decision.review":
        return decision_review.apply(case, review_packet(case), routes)
    return operation, routes


def review(case, provider):
    if status(case)[0] != "decision.review":
        raise ValueError("no pending review")
    decision_review.run(case, provider, lambda: review_packet(case))
    return status(case)


def run(case, provider):
    prompt, keys, batch, digest = prepare(case)
    if not batch:
        raise ValueError("no State 2 questions to route")
    answers, usage = [], []
    with decision_review.preserve_failure("route", digest) as responses:
        for start in range(0, len(batch), 70):
            group = batch[start:start + 70]
            raw, info = provider.complete(prompt, ownership.batch_text(group))
            responses.append({"raw": raw, "usage": info})
            usage.append(info)
            answers.extend(ownership.parse(raw, [i["statement_id"] for i in group], detailed=True).values())
        if prepare(case)[3] != digest:
            raise ValueError("decision inputs changed during classification")
        with NamedTemporaryFile("w", dir=case, delete=False, encoding="utf-8") as tmp:
            json.dump(dict(provider=provider.name, digest=digest, usage=usage, keys=keys, answers=answers),
                      tmp, ensure_ascii=False, indent=2)
        Path(tmp.name).replace(case / REPORT)
    return status(case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--owner", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    try:
        if args.review:
            result = review_packet(args.case)[1]["questions"] if args.preview else review(
                args.case, ClaudeCliProvider("haiku"))
        elif args.owner:
            operation, routes = status(args.case)
            if operation != "ready":
                raise ValueError(operation)
            result = owner_questions(args.case, routes)
        elif args.status:
            result = status(args.case)
        else:
            if not args.preview and status(args.case)[0] != "decision.route":
                raise ValueError("no pending classification. Inspect --status instead of rerolling")
            result = prepare(args.case)[2] if args.preview else run(args.case, ClaudeCliProvider("haiku"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, KeyError, ValueError, TypeError, RuntimeError) as error:
        parser.error(str(error))
