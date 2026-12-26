#!/usr/bin/env python3
"""Research a state of a case before its question round: what the owner decided, what the author made up.

    python tools/design_research.py map --state 1                    # what the state must answer
    python tools/design_research.py status examples/<case> --state 1 --json
    python tools/design_research.py run examples/<case> --state 1    # asks a model once; spends quota
    python tools/design_research.py round examples/<case> --state 1 --json   # are its question rounds closed

``status`` exits 0 when the state owes no research, 1 when a declared research was never run. ``run`` writes
``research/state<N>/research-NN.json`` and ``.md`` into the case and changes nothing else. A case declares its
sources in ``research_sources.json``; one that declares none owes no research (skills/spec-authoring/RESEARCH.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from research_workbench import service

ROUND_SCHEMA = "spec_workbench_state_round.v1"


ROUND_STATES = (0, 1, 2, 3, 4, 5)  # State 7 is asked per module, on the Factory's prompts


def round_report(case: Path, state: int) -> dict[str, Any]:
    """Whether the question rounds closed the state on its current text, as a gate report.

    A round still to be asked is no finding: nothing is wrong with the text, it was not asked. A topic without a
    disposition and an open contradiction are findings: the author owes an answer.
    """
    from questions_workbench import service as question_rounds

    status = question_rounds.status(case, state)

    def finding(code: str, message: str, unit: str) -> dict[str, Any]:
        return {"code": code, "severity": "block", "message": message, "unit": unit}

    findings = [finding("ROUND-CONTRADICTION", f"The round found a contradiction in {unit}: repair the text of the "
                        "state that owns it; a contradiction takes no disposition.", unit)
                for unit in sorted(status.get("contradictions") or {})]
    findings += [finding("ROUND-TOPIC-UNDISPOSED", f"A topic of {unit} awaits its disposition: fixed, carried or "
                         "accepted (design_questions.py dispose).", unit)
                 for unit in sorted(status.get("awaiting_disposition") or {})]
    return {"schema_version": ROUND_SCHEMA, "project_root": case.resolve().name, "state": state,
            "closed": bool(status["closed"]), "round": status.get("round"), "reason": str(status.get("reason") or ""),
            "summary": {"errors": len(findings), "units": status.get("units", 0)}, "findings": findings}


def _provider(args: argparse.Namespace) -> Any:
    from questions_workbench.provider import CodexCliProvider, OpenAIProvider

    return {"codex": CodexCliProvider, "openai": OpenAIProvider}[args.provider](args.model, args.reasoning)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("map", "status", "run", "round"):
        command = commands.add_parser(name)
        if name != "map":
            command.add_argument("case", type=Path)
        command.add_argument("--state", type=int, required=True,
                             choices=ROUND_STATES if name == "round" else service.STATES)
        command.add_argument("--json", action="store_true")
        if name == "run":
            command.add_argument("--provider", choices=("codex", "openai"), default="codex")
            command.add_argument("--model")
            command.add_argument("--reasoning")
    args = parser.parse_args(argv)
    if args.command == "map":
        entry = service.load_map()["states"][str(args.state)]
        print(json.dumps(entry, ensure_ascii=False, indent=2) if args.json
              else service._map_text(service.load_map(), args.state), end="" if not args.json else "\n")
        return 0
    if not args.case.is_dir():
        print(f"{args.case} is not a case directory", file=sys.stderr)
        return 2
    try:
        if args.command == "run":
            report = service.run(args.case, args.state, _provider(args))
            print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else
                  f"{report['research']}: " + ", ".join(f"{key} {value}" for key, value in report.items()
                                                       if key not in ("state", "research")))
            return 0
        report = round_report(args.case, args.state) if args.command == "round" else \
            service.status(args.case, args.state)
    except (service.ResearchError, RuntimeError, OSError) as error:
        print(f"design_research: {error}", file=sys.stderr)
        return 2
    ready = report["closed"] if args.command == "round" else report["ready"]
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif args.command == "round":
        print(f"State {args.state} question rounds: {'closed' if ready else 'open'}: {report['reason']}")
    else:
        print(f"State {args.state} research: " + ("not declared" if not report["declared"] else
              report["research"] or "declared and never run")
              + "".join(f"\n  {item['code']}: {item['message']}" for item in report["findings"]))
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
