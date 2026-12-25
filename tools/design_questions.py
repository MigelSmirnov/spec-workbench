#!/usr/bin/env python3
"""Ask the generator's own model where the design texts would force it to guess.

    python tools/design_questions.py ask examples/<case> --state 1
    python tools/design_questions.py status examples/<case> --state 1

    python tools/design_questions.py ask examples/<case> --state 1 --since <git-ref>
    python tools/design_questions.py ask examples/<case> --state 1 --provider codex
    python tools/design_questions.py dispose examples/<case> --state 1 --topic T3 \
        (--fixed <commit> | --carried <later state|generation|factory_checks|deploy> --what <text>
         | --accepted <reason>) [--round round-07] [--unit A5]
    python tools/design_questions.py carried examples/<case> [--to factory_checks]
    python tools/design_questions.py rejudge examples/<case> --state 7 --unit <module>
    python tools/design_questions.py guide --factory-return --json
    python tools/design_questions.py shadow examples/<case> [--round round-07]

`ask` runs one round (several independent reviews, grouped into topics; topics
raised by two reviews are judged) and keeps it under
examples/<case>/questions/state<N>/. It reviews only the units that need a
round: never reviewed, or changed since their latest review (one round per
change). `--since` reopens a state closed at that git ref: the judge sees the
change and may set aside topics about passages the change did not touch.

`ask --probe OUT` asks State 7 over every generated module (or each
`--module`) on its current prompt, closed or not, and keeps the round in OUT,
outside the case: no round, closure or disposition is recorded and no
precedent is offered. It measures a change of the round's own instruction and
logs the input size of every request. For States 0-5 it asks every unit of the
state (or each `--unit`), whole, and `--reading route` gives the reviews the
direct links inline and the earlier states as files to search with an index,
instead of the selection every round of a case reads: two probes of the same
units compare the two readings.

`dispose` records the author's disposition of a judged topic beside its round.
`rejudge` checks the kept judge answers of one unchanged State 7 module's
latest round again under the current judge rules (judge.RULES_VERSION and the
standard sections) and keeps the result as a new round that asks no model; the
earlier round stays as written. `status` names the modules it applies to.
`status` exits 0 when the state is closed — every unit's latest round on its
current text raised no open contradiction and every other judged topic of it
has a disposition (units closed by two clear rounds before 2026-11-08 stay
closed) — and its transition holds (skills/spec-authoring/TRANSITION_PROTOCOL.md:
what the state owns, checks and receives), and 1 otherwise; a closed round
never hides a blocking deterministic result. `carried` lists what the
dispositions carried to later layers.

`shadow` reads a kept State 1 round a second time, with a filter by owning state
and a judge of State 1 alone, through the Claude CLI login, and keeps the answer
as shadow-<n>.json beside the round. It changes nothing of the round.

State 7 is asked module by module on the prompts the Factory builds for the
generated modules (`--factory-root`, default SPEC_WORKBENCH_FACTORY_ROOT or the
sibling code_factory), from the case's assembled global_spec.json.
The method is skills/spec-authoring/QUESTIONS.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from questions_workbench import service, shadow
from questions_workbench.provider import ClaudeCliProvider, CodexCliProvider, OpenAIProvider


def _human_round(summary: dict) -> str:
    lines = [
        f"State {summary['state']} {summary['round']}: reviews={summary['reviews']} "
        f"points={summary['points']} topics={len(summary['topics'])} "
        f"repeated={summary['repeated_topics']} blocking={summary.get('blocking_topics', '-')} "
        f"deferred={summary.get('deferred_topics', 0)} "
        f"clear={str(summary.get('clear', not summary['repeated_topics'])).lower()} "
        f"closed={str(summary['closed']).lower()} "
        f"transition_ready={str(summary.get('transition_ready', True)).lower()}"
    ]
    if "scope" in summary:
        lines.append(f"  units: reviewed={len(summary['scope'])} blocked={summary['blocked_units'] or '-'} "
                     f"set_aside={summary['set_aside']} open_after={summary['open_units'] or '-'}")
    if summary.get("awaiting_disposition") or summary.get("contradiction_units"):
        lines.append(f"  awaiting disposition: {', '.join(summary.get('awaiting_disposition') or []) or '-'}; "
                     f"open contradiction in: {', '.join(summary.get('contradiction_units') or []) or '-'} "
                     "(dispose of the topics; a contradiction closes by a change and one round on it)")
    for topic in summary["topics"]:
        verdict = ""
        if "judgement" in topic:
            j = topic["judgement"]
            verdict = f" <{j['kind']}{'' if j['verified'] else ', UNVERIFIED: ' + j.get('failure', '')}{', BLOCKING' if j['blocking'] else ''}{', DEFERRED to ' + j['deferred_to'] if j.get('deferred_to') else ''}>"
        where = f" ({', '.join(topic['units'])})" if topic.get("units") else ""
        lines.append(f"  [{len(topic['runs'])}/{summary['reviews']}] {topic['topic']}{where}{verdict}")
        j = topic.get("judgement") or {}
        if j.get("owner_question"):
            lines.append(f"    ask owner: {j['owner_question']}; options={j.get('options', [])}; consequences={j.get('consequences', [])}")
        elif j.get("requirement_missing"):
            lines.append(f"    unresolved: {j['requirement_missing']}")
        if j.get("requirement"):
            lines.append(f"    preserve: {j['requirement']}; options={j.get('options', [])}; consequences={j.get('consequences', [])}")
    lines.extend(f"  author: {line}" for line in summary.get("author_guidance") or [])
    return "\n".join(lines)


def _provider(args: argparse.Namespace):
    factory = CodexCliProvider if args.provider == "codex" else OpenAIProvider
    return factory(args.model, args.reasoning)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    guide = sub.add_parser("guide", help="instructions for processing a round or a return from Factory")
    guide.add_argument("--state", type=int, choices=range(9))
    guide.add_argument("--factory-return", action="store_true")
    guide.add_argument("--json", action="store_true")
    evidence = sub.add_parser("probe-evidence", help="compare a saved State 7 probe with earlier module answers")
    evidence.add_argument("case", type=Path)
    evidence.add_argument("probe", type=Path)
    evidence.add_argument("module")
    ask = sub.add_parser("ask")
    ask.add_argument("case", type=Path)
    ask.add_argument("--state", type=int, required=True)
    ask.add_argument("--runs", type=int, default=service.DEFAULT_RUNS)
    ask.add_argument("--provider", choices=("openai", "codex"), default="codex",
                     help="codex, the standard provider, asks through the Codex CLI login; its rounds are recorded under that provider")
    ask.add_argument("--model")
    ask.add_argument("--reasoning")
    ask.add_argument("--since", help="git ref at which a reopened state was closed")
    ask.add_argument("--factory-root", type=Path, help="the Factory that builds the State 7 prompts")
    ask.add_argument("--probe", metavar="OUT", type=Path,
                     help="ask every generated module of State 7 (or --module), or every unit of States 0-5 (or "
                          "--unit), on its current text, closed or not, and keep the round in OUT outside the "
                          "case; it records no round and closes nothing")
    ask.add_argument("--module", action="append", help="with --probe: a module to ask (repeatable; default: all)")
    ask.add_argument("--unit", action="append",
                     help="with --probe of States 0-5: a unit to ask, as status names it (repeatable; default: all)")
    ask.add_argument("--reading", choices=("selection", "route"), default="selection",
                     help="with --probe of States 0-5: how the earlier states reach the reviews — the selection a "
                          "round of a case reads, or the route (direct links inline, the earlier states as files)")
    ask.add_argument("--json", action="store_true")
    checks = sub.add_parser("judge-checks", help="judge each bound check once, kept by digest (witness_judgement)")
    checks.add_argument("case", type=Path)
    checks.add_argument("--provider", choices=("openai", "codex"), default="codex")
    checks.add_argument("--model")
    checks.add_argument("--reasoning")
    checks.add_argument("--json", action="store_true")
    dispose = sub.add_parser("dispose", help="record the author's disposition of a judged topic")
    dispose.add_argument("case", type=Path)
    dispose.add_argument("--state", type=int, required=True)
    dispose.add_argument("--topic", required=True, help="the topic's id in the round (T3, or module:T1 in State 7)")
    dispose.add_argument("--round", dest="round_name", help="the round, e.g. round-07 (default: the latest)")
    dispose.add_argument("--unit", help="dispose of the topic for this unit only (default: every unit it concerns)")
    kind = dispose.add_mutually_exclusive_group(required=True)
    kind.add_argument("--fixed", metavar="COMMIT", help="the commit of the change that answers it")
    kind.add_argument("--carried", metavar="LAYER",
                      help="the receiving layer: a later state number, generation, factory_checks or deploy")
    kind.add_argument("--accepted", metavar="REASON", help="the author's reason to accept it as it stands")
    dispose.add_argument("--what", help="with --carried: what the receiving layer must decide")
    dispose.add_argument("--keeps", action="append", help="with --carried: accepted guarantee quoted verbatim; repeatable; the judge's verified requirement is preserved automatically")
    dispose.add_argument("--json", action="store_true")
    again = sub.add_parser("rejudge", help="check one unchanged module's kept verdicts under the current judge rules")
    again.add_argument("case", type=Path)
    again.add_argument("--state", type=int, required=True)
    again.add_argument("--unit", required=True, help="the unit (State 7: the module) whose latest round to check")
    again.add_argument("--factory-root", type=Path, help="the Factory that builds the State 7 prompts")
    again.add_argument("--json", action="store_true")
    beside = sub.add_parser("shadow", help="read a kept State 1 round again beside it, without effect on it")
    beside.add_argument("case", type=Path)
    beside.add_argument("--round", dest="round_name", help="the round, e.g. round-07 (default: the latest)")
    beside.add_argument("--filter-model", default="haiku")
    beside.add_argument("--judge-model", default="sonnet")
    beside.add_argument("--json", action="store_true")
    listing = sub.add_parser("carried", help="list what the authors' dispositions carried to later layers")
    listing.add_argument("case", type=Path)
    listing.add_argument("--to", help="a state number, generation, factory_checks or deploy")
    listing.add_argument("--json", action="store_true")
    stat = sub.add_parser("status")
    stat.add_argument("case", type=Path)
    stat.add_argument("--state", type=int, required=True)
    stat.add_argument("--factory-root", type=Path, help="the Factory that builds the State 7 prompts")
    stat.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "probe-evidence":
            from questions_workbench.probe_evidence import report
            try:
                result = report(args.case, args.probe, args.module)
            except OSError as exc:
                parser.error(str(exc))
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == "guide":
            guidance = service.author_guidance(args.state, factory_return=args.factory_return)
            print(json.dumps({"state": args.state, "factory_return": args.factory_return,
                              "author_guidance": guidance}, ensure_ascii=False, indent=2) if args.json
                  else "\n".join(guidance))
            return 0
        if args.command == "judge-checks":
            import design_decision_witness
            import witness_judgement

            materials = design_decision_witness.binding_material(args.case)
            done = witness_judgement.judge(args.case, _provider(args), materials)
            rows = witness_judgement.verdicts(args.case, materials)
            if args.json:
                print(json.dumps({"judged": len(done), "verdicts": rows}, ensure_ascii=False, indent=2))
            else:
                print(f"judged {len(done)} check(s) now; {len(rows)} binding(s):")
                for row in rows:
                    print(f"  {row['decision']} {row['witness']} [{row['outcome']}] "
                          f"{row.get('reason') or row.get('why') or ''}"[:200])
            return 0 if all(r["outcome"] == "asserts" for r in rows) else 1
        if args.command == "dispose":
            disposition = "fixed" if args.fixed else "carried" if args.carried else "accepted"
            entry = service.dispose(args.case, args.state, args.topic, disposition, round_name=args.round_name,
                                    unit=args.unit, ref=args.fixed, to=args.carried, what=args.what,
                                    reason=args.accepted, keeps=args.keeps)
            print(json.dumps(entry, ensure_ascii=False, indent=2) if args.json
                  else f"{entry['topic']}: {entry['disposition']}"
                       + (f" for {entry['unit']}" if entry.get("unit") else ""))
            return 0
        if args.command == "rejudge":
            summary = service.rejudge(args.case, args.state, args.unit, args.factory_root)
            if args.json:
                print(json.dumps(summary, ensure_ascii=False, indent=2))
            else:
                print(f"State {summary['state']} {summary['round']}: {args.unit} re-judged from "
                      f"{summary['rejudge']['of']} under judge rules v{summary['judge_rules']['version']}")
                for topic in summary["topics"]:
                    j, was = topic.get("judgement") or {}, (topic.get("rejudged") or {}).get("judgement") or {}
                    print(f"  {topic.get('id')}: {was.get('kind')}{' BLOCKING' if was.get('blocking') else ''}"
                          f" -> {j.get('kind')}{' BLOCKING' if j.get('blocking') else ''}")
                print(f"  {args.unit}: {'open' if args.unit in summary['open_units'] else 'closed'}; "
                      f"state closed={str(summary['closed']).lower()}")
                for line in summary.get("author_guidance") or []:
                    print(f"  author: {line}")
            return 0 if args.unit not in summary["open_units"] else 1
        if args.command == "shadow":
            report = shadow.run(args.case, ClaudeCliProvider(args.filter_model), ClaudeCliProvider(args.judge_model),
                                args.round_name)
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else shadow.human(report))
            return 0
        if args.command == "carried":
            to = None if args.to is None else (int(args.to.removeprefix("state")) if args.to.removeprefix("state").isdigit()
                                               else args.to)
            rows = service.carried_items(args.case, to)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                for row in rows:
                    print(f"State {row['state']} {row['round']} {row['topic']}"
                          + (f" ({row['unit']})" if row.get("unit") else "")
                          + f" -> {row['to']}: {row['what']}")
                    if row.get("keeps"):
                        print(f"  preserve: {'; '.join(row['keeps'])}")
            return 0
        if args.command == "ask" and args.probe is not None:
            summary = service.probe_round(args.case, args.state, _provider(args), args.probe, args.runs,
                                          args.factory_root, (args.module or []) + (args.unit or []) or None,
                                          args.reading)
            if args.json:
                print(json.dumps(summary, ensure_ascii=False, indent=2))
            elif "modules" in summary:
                for module, row in summary["modules"].items():
                    print(f"{module}: topics={row['topics']} blocking={row['blocking']} kinds={row['kinds']} "
                          f"prompt_chars={row['prompt_chars']}")
                print(f"probe kept in {args.probe}: diagnostic findings marked blocking={summary['blocking_topics']}")
                print(summary["author_guidance"])
            else:
                read = summary["reviews_read"]
                for unit, row in summary["per_unit"].items():
                    print(f"{unit}: topics={row['topics']} blocking={row['blocking']} kinds={row['kinds']}")
                print(f"probe kept in {args.probe}: reading={summary['reading']} "
                      f"review_text_chars={read['text_characters']} "
                      f"received_chars={read.get('received_characters')} "
                      f"whole={len(read.get('whole') or [])} blocking={summary['blocking_topics']}")
            return 0
        if args.command == "ask" and (args.module or args.unit or args.reading != "selection"):
            parser.error("--module, --unit and --reading need --probe")
        if args.command == "ask":
            summary = service.ask_round(args.case, args.state, _provider(args), args.runs, args.since,
                                        args.factory_root)
            print(json.dumps(summary, ensure_ascii=False, indent=2) if args.json else _human_round(summary))
            return 0 if summary["closed"] and summary["transition_ready"] else 1
        result = service.status(args.case, args.state, args.factory_root, with_transition=True)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"State {result['state']} questions: closed={str(result['closed']).lower()} "
                  f"ready={str(result['ready']).lower()} "
                  f"round={result['round']} provider={result.get('provider')} — {result['reason']}")
            for finding in result["transition"]["findings"][:20]:
                print(f"  transition [{finding.get('outcome', 'gate')}] {finding.get('code')}: "
                      f"{str(finding.get('message', ''))[:160]}")
            for key, row in (result.get("unit_status") or {}).items():
                parts = [f"needs a round: {row['needs_round']}"] if row.get("needs_round") else []
                if row.get("contradictions") or row.get("unverified"):
                    parts.append("contradiction " + ", ".join(row.get("contradictions", []) + row.get("unverified", [])))
                if row.get("awaiting"):
                    parts.append(f"awaiting disposition {', '.join(row['awaiting'])} ({row.get('round')})")
                if row.get("carried"):
                    parts.append("carried " + ", ".join(f"{c['topic']} -> {c['to']}" for c in row["carried"]))
                print(f"  {'closed' if row['closed'] else 'open  '} {key}: {'; '.join(parts)}")
            for row in result.get("carried_in") or []:
                print(f"  received from State {row['state']} {row['round']} {row['topic']}: {row['what']}")
            if result.get("closed_at") and result.get("needs_round"):
                print(f"  reopened since {result['closed_at']}: ask --since {result['closed_at']}")
            for line in result.get("author_guidance") or []:
                print(f"  author: {line}")
            for row in result.get("owner_questions") or []:
                print(f"  ask owner ({row['round']} {row['topic']}): {row['question']}; "
                      f"options={row['options']}; consequences={row['consequences']}")
        return 0 if result["ready"] else 1
    except (service.QuestionRoundError, ValueError, RuntimeError) as exc:
        print(f"design_questions: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
