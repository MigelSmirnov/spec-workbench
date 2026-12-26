#!/usr/bin/env python3
"""Judge the notes lint's suspicions (notes_authoring/judge.py).

    python tools/design_notes_judge.py judge examples/<case> [--provider codex] [--jobs 4]
    python tools/design_notes_judge.py eval examples/<case> --expected triage.json
    python tools/design_notes_judge.py confirm examples/<case> [--scope S] [--digest D]

`judge` asks the model about every suspect of the case's notes that has no
judgement of its note's current text and writes the answers to
`<case>/notes_authoring/judgements.json` (commit it on the case branch with
the notes). `eval` asks about the suspects a labelled triage names and
compares, writing nothing. `confirm` is the owner's: without --digest it
shows the not_data judgements awaiting confirmation and their digest; with
it, it records them. A judgement of `not_data` clears nothing until then.
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from notes_authoring import judge  # noqa: E402
from notes_authoring.index import SpecIndex  # noqa: E402
from notes_authoring.lint import lint_project  # noqa: E402
from notes_authoring.signals import addressed_models  # noqa: E402


def _provider(args: argparse.Namespace):
    from questions_workbench.provider import CodexCliProvider, OpenAIProvider

    factory = CodexCliProvider if args.provider == "codex" else OpenAIProvider
    return factory(args.model, args.reasoning)


def _notes(project: Path) -> dict[str, str]:
    from notes_workbench import language

    return {judge.note_sha(n["scope"], n["text"]): n["text"] for n in language.authored_notes(project)}


def _context(finding: dict[str, Any], text: str, index: SpecIndex) -> str:
    lines = []
    for name in sorted(addressed_models(text) | ({finding["enum"]} if finding.get("enum") else set())):
        members = index.enums.get(name)
        if members:
            names = index.member_names.get(name, {})
            lines.append(f"models.{name} members: " + ", ".join(f"{m} ({names.get(m, m)})" for m in members))
    if finding.get("homes"):
        lines.append("the literal equals: " + ", ".join(finding["homes"]))
    return "\n".join(lines)


def _ask(project: Path, findings: list[dict[str, Any]], provider: Any, jobs: int) -> list[tuple[dict, dict]]:
    from spec_projection_workbench import projected_spec

    index = SpecIndex.build(projected_spec(project))
    texts = _notes(project)
    instruction = judge.INSTRUCTION + judge.rules()

    def one(finding: dict[str, Any]) -> tuple[dict, dict]:
        text = texts.get(finding["note_sha"], "")
        try:
            return finding, judge.judge_one(provider, instruction, finding, text, _context(finding, text, index))
        except Exception as exc:  # one failed answer is reported, not judged
            return finding, {"error": f"{type(exc).__name__}: {exc}"}

    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        return list(pool.map(one, findings))


def judge_pending(project: Path, provider: Any, *, jobs: int = 4, limit: int = 0) -> dict[str, Any]:
    """Judge every suspicion that has no judgement on its note's current text; each answer is kept as it comes."""
    judgements = judge.load(project)
    todo = judge.pending(lint_project(project, judged=False), judgements)[: limit or None]
    failed = 0
    for finding, verdict in _ask(project, todo, provider, jobs):
        if "error" in verdict:
            failed += 1
            print(f"  {finding['scope']} {finding['signal']} {finding.get('value')!r}: {verdict['error']}", file=sys.stderr)
            continue
        judgements[judge.finding_key(finding)] = verdict
        judge.write(project, judgements)  # each answer kept as it comes
    settled = judge.apply(lint_project(project, judged=False), judgements)["summary"]
    return {"judged": len(todo) - failed, "failed": failed, "blocks": settled["blocks"],
            "suspects_unjudged": settled["suspects_unjudged"], "not_data_unconfirmed": settled["not_data_unconfirmed"]}


def cmd_judge(args: argparse.Namespace) -> int:
    project = Path(args.project)
    todo = judge.pending(lint_project(project, judged=False), judge.load(project))[: args.limit or None]
    print(f"{len(todo)} suspects to judge", file=sys.stderr)
    if args.dry_run or not todo:
        return 0
    result = judge_pending(project, _provider(args), jobs=args.jobs, limit=args.limit)
    print(json.dumps(result, indent=2))
    return 1 if result["failed"] else 0


def cmd_confirm(args: argparse.Namespace) -> int:
    project = Path(args.project)
    judgements = judge.load(project)
    batch = judge.unconfirmed(lint_project(project, judged=False), judgements)
    if args.scope:
        batch = [(key, judged) for key, judged in batch if judged.get("scope") in set(args.scope)]
    if not batch:
        print("nothing awaits confirmation", file=sys.stderr)
        return 0
    digest = judge.batch_digest(batch)
    if not args.digest:
        texts = _notes(project)
        for key, judged in batch:
            text = texts.get(key.split(":", 1)[0], "")
            print(f"- {judged.get('scope')} {judged.get('rule')} {judged.get('signal')} {judged.get('value')!r}\n"
                  f"    judge: {judged.get('reason')}\n    note: {text[:300]}")
        print(f"\n{len(batch)} not_data judgements; to confirm them all:\n"
              f"python tools/design_notes_judge.py confirm {args.project}"
              + "".join(f" --scope {s}" for s in args.scope or []) + f" --digest {digest}")
        return 0
    count = judge.confirm(judgements, batch, args.digest)
    judge.write(project, judgements)
    print(f"{count} not_data judgements confirmed", file=sys.stderr)
    return 0


def _label(entry: dict[str, Any]) -> str:
    return "not_data" if entry["verdict"] == "lint_false_positive" else "data"


def cmd_eval(args: argparse.Namespace) -> int:
    project = Path(args.project)
    expected = json.loads(Path(args.expected).read_text(encoding="utf-8"))

    def key(item: dict[str, Any]) -> tuple:
        return (item["scope"], item["rule"], item.get("signal"), str(item.get("value")))

    # one value may stand several times in one note: match the n-th finding of
    # a key with the n-th label of that key, in the order the lint finds them
    labels_by_key: dict[tuple, list[dict[str, Any]]] = {}
    for entry in sorted(expected, key=lambda e: e.get("finding_index", 0)):
        labels_by_key.setdefault(key(entry), []).append(entry)
    seen: dict[tuple, int] = {}
    cases = []
    report = lint_project(project, judged=False)
    for f in report["findings"]:
        if f.get("certainty") != "suspect":
            continue
        n = seen.get(key(f), 0)
        seen[key(f)] = n + 1
        labels = labels_by_key.get(key(f), [])
        if n < len(labels):
            cases.append((f, labels[n]))
    cases = cases[: args.limit or None]
    labels = {id(f): _label(e) for f, e in cases}
    print(f"{len(cases)} labelled suspects", file=sys.stderr)
    confusion: dict[str, int] = {}
    misses = []
    for finding, verdict in _ask(project, [f for f, _ in cases], _provider(args), args.jobs):
        got = verdict.get("verdict", "error")
        want = labels[id(finding)]
        confusion[f"{want}->{got}"] = confusion.get(f"{want}->{got}", 0) + 1
        if got != want:
            misses.append({"scope": finding["scope"], "signal": finding["signal"], "value": finding.get("value"),
                           "expected": want, "got": got, "reason": verdict.get("reason") or verdict.get("error")})
    result = {"cases": len(cases), "confusion": confusion,
              "missed_data": confusion.get("data->not_data", 0), "misses": misses}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result["missed_data"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    confirm = sub.add_parser("confirm")
    confirm.add_argument("project")
    confirm.add_argument("--scope", action="append", help="only the judgements of this note scope")
    confirm.add_argument("--digest", help="the digest the preview printed")
    for name in ("judge", "eval"):
        p = sub.add_parser(name)
        p.add_argument("project")
        p.add_argument("--provider", choices=("openai", "codex"), default="codex")
        p.add_argument("--model")
        p.add_argument("--reasoning")
        p.add_argument("--jobs", type=int, default=4)
        p.add_argument("--limit", type=int, default=0)
        if name == "judge":
            p.add_argument("--dry-run", action="store_true")
        else:
            p.add_argument("--expected", required=True, help="labelled triage: scope, rule, signal, value, verdict")
    args = parser.parse_args(argv)
    if args.command == "confirm":
        return cmd_confirm(args)
    return cmd_judge(args) if args.command == "judge" else cmd_eval(args)


if __name__ == "__main__":
    raise SystemExit(main())
