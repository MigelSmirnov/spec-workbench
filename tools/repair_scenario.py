#!/usr/bin/env python3
"""Lead a repair of States 0 to 2, or a change through States 0 to 6, and stop where a person decides.

    python tools/repair_scenario.py status examples/<case>
    python tools/repair_scenario.py run examples/<case> --session DIR [--decision OR-96] [--consent round:0]
    python tools/repair_scenario.py accept examples/<case> --session DIR

The `repair` graph (kernel_workbench/graphs.py), or with ``--through 6`` the
`design` graph that goes on through States 3 to 6, names the first open step;
this host performs it when it is an isolated revision or a question round the
owner agreed to, and otherwise stops and says who acts and with which command.
One `--consent` pays for one round. A revision is never submitted unread: `run`
stops at its preview, `accept` submits it unchanged. Nothing is committed,
disposed, or answered here. The session directory lives outside the case.
Guide: skills/spec-authoring/REPAIR_SCENARIO.md.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

import authoring_advance
import state01_revision
import state2_delegation
from kernel_workbench import graphs

SCHEMA = "spec_workbench_repair_scenario.v1"
CONSENT = re.compile(r"round:[0-5]")
GRAPHS = {2: "repair", 6: "design"}  # by the last state the scenario leads through
WORKER_MODEL = "claude-opus-5-6"
STOPS = {
    "read_revision": "orchestrator", "unchanged": "orchestrator", "commit": "orchestrator", "dispose": "orchestrator", "repair_tool_run": "orchestrator",
    "write_state": "orchestrator", "repair_research_sources": "orchestrator", "consent": "owner", "owner.answer": "owner",
    "decision.hold": "owner", "decision.route": "owner", "decision.review": "owner", "research.run": "owner", "sources.check": "owner",
}


class ScenarioError(ValueError):
    pass


def _state(step: str) -> int:
    return int(step[len("state")])


def next_action(case: Path, through: int = 2) -> dict[str, Any]:
    """The first open step of the graph and what this scenario does about it."""
    decision = graphs.first_open(case, graphs.GRAPHS[GRAPHS[through]].nodes)
    step, action = decision["step"], decision["action"]
    if not step:
        return {"step": "", "action": "none", "state": None}
    state, does = _state(step), action
    if action == "dispose_topics":
        from questions_workbench import service

        status = service.status(case, state)
        # a contradiction is revised while its passages stand; once they are gone only a round can say so
        if state01_revision.contradictions(case, state):
            does = "delegate.repair"
        elif status.get("awaiting_disposition"):
            does = "dispose"
        else:
            does = "questions.ask"
    elif action in ("author_product_frame", "author_state", "settle_sources"):
        does = "write_state"
    elif action in ("delegate.author", "delegate.verify"):
        does = "write_state"
    return {"step": step, "action": does, "state": state, "graph_action": action, "codes": decision["codes"]}


class Session:
    def __init__(self, directory: Path, case: Path):
        directory, self.case = directory.resolve(), case.resolve()
        if directory.is_relative_to(self.case):
            raise ScenarioError("the session directory holds tickets and consents; keep it outside the case")
        directory.mkdir(parents=True, exist_ok=True)
        self.directory, self.file = directory, directory / "session.json"
        self.data = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {
            "schema_version": SCHEMA, "case": str(self.case), "consents": [], "pending": None, "log": []}
        if self.data.get("schema_version") != SCHEMA or self.data.get("case") != str(self.case):
            raise ScenarioError(f"{self.file} belongs to another case or version")

    def save(self) -> None:
        self.file.write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def log(self, **entry: Any) -> None:
        self.data["log"].append(entry)
        self.save()


def owed_later(case: Path, state: int) -> int:
    """The latest state whose text the open round of ``state`` waits for; 0 when it waits for anything of its own.

    A standard violation takes no disposition: it closes once the offending text is repaired in the state that
    owns it. When that state comes later, waiting for this one to close first would never end.
    """
    from questions_workbench import service

    status = service.status(case, state)
    if not status.get("round") or status.get("changed_units") or status.get("awaiting_disposition"):
        return 0
    summary = json.loads((case / "questions" / f"state{state}" / status["round"] / "summary.json").read_text(encoding="utf-8"))
    blocking = [t["judgement"] for t in summary.get("topics", []) if (t.get("judgement") or {}).get("blocking")]
    owners = [str(item.get("decision_owner") or "") for item in blocking if item.get("kind") == "standard_violation"]
    if not owners or len(owners) != len(blocking) or any(not o.isdigit() or int(o) <= state for o in owners):
        return 0
    return max(map(int, owners))


def _dirty(case: Path) -> bool:
    proc = subprocess.run(["git", "-C", str(case), "status", "--porcelain", "--", "."], capture_output=True, text=True)
    if proc.returncode:
        raise ScenarioError(f"git status failed: {proc.stderr.strip()}")
    return bool(proc.stdout.strip())


def _stop(kind: str, here: dict[str, Any], text: str, **extra: Any) -> dict[str, Any]:
    return {"stopped": kind, "who": STOPS[kind], "step": here["step"], "state": here["state"], "next": text, **extra}


def _revise(case: Path, session: Session, here: dict[str, Any], decisions: list[str], worker: Any,
            topics: bool = False) -> dict[str, Any]:
    if _dirty(case):
        return _stop("commit", here, "Commit what the case holds, so that the revision has a base.")
    state = here["state"]
    whole = state == 2 and state2_delegation.required(case)
    ticket = state01_revision.issue(case, decisions, topics=topics, state=state if state >= 2 else 0) if not whole else state2_delegation.issue(case, repair=True)
    identity = str(uuid.uuid4())
    # a run that failed leaves its folder behind; it is kept, never written over
    taken = [int(p.name[9:]) for p in session.directory.glob("revision-*") if p.name[9:].isdigit()]
    folder = session.directory / f"revision-{max(taken, default=0) + 1:02}"
    folder.mkdir()
    (folder / "ticket.json").write_text(json.dumps(ticket, ensure_ascii=False, indent=1), encoding="utf-8")
    text, usage = worker.complete("Carry out the task given in the user's message.",
                                  json.dumps(ticket, ensure_ascii=False))
    (folder / "answer").write_text(text, encoding="utf-8")  # kept as returned, before anything reads it
    answered = None if whole else json.loads(text)
    if state > 2 and isinstance(answered, dict) and not answered.get("edits"):
        # a later state may already agree with a decision taken below it; that is read too, not taken as done
        session.log(did="unchanged", step=here["step"], worker=f"{worker.name}/{identity}", usage=usage)
        return _stop("unchanged", here, "The worker found nothing to change. Read its report; when it holds, go on "
                     "without --decision, else run again.", report=str(answered.get("report")))
    if answered is not None:
        shown = state01_revision.preview(ticket, answered)
    else:
        shown = "".join(difflib.unified_diff(ticket["draft"].splitlines(True), text.splitlines(True),
                                             "current", "revision", n=0))
    (folder / "preview.txt").write_text(shown, encoding="utf-8")
    session.data["pending"] = {"folder": folder.name, "state": state, "whole": whole, "worker": f"{worker.name}/{identity}"}
    session.log(did="revision", step=here["step"], worker=session.data["pending"]["worker"], usage=usage)
    return _pending_stop(session, here)


def _pending_stop(session: Session, here: dict[str, Any]) -> dict[str, Any]:
    folder = session.directory / session.data["pending"]["folder"]
    return _stop("read_revision", here, "Read the preview against the owner's decisions, then `accept` it unchanged or "
                 "`reject` it and run again.", preview=str(folder / "preview.txt"))


def accept(case: Path, session: Session) -> dict[str, Any]:
    pending = session.data["pending"]
    if not pending:
        raise ScenarioError("no revision waits to be read")
    folder = session.directory / pending["folder"]
    ticket = json.loads((folder / "ticket.json").read_text(encoding="utf-8"))
    text = (folder / "answer").read_text(encoding="utf-8")
    if pending.get("whole", pending["state"] == 2):
        row = state2_delegation.submit(case, ticket, text, pending["worker"])
        state2_delegation.verify(case)
    else:
        row = state01_revision.submit(case, ticket, json.loads(text), pending["worker"])
    session.data["pending"] = None
    session.log(did="accepted", folder=pending["folder"], revision=row["revision"])
    return {"accepted": row, "next": "Commit the revision, then run again."}


def reject(session: Session, why: str) -> dict[str, Any]:
    if not session.data["pending"]:
        raise ScenarioError("no revision waits to be read")
    folder = session.data["pending"]["folder"]
    session.data["pending"] = None
    session.log(did="rejected", folder=folder, why=why)
    return {"rejected": folder, "next": "Write what was missing as a decision, or run again for a fresh worker."}


def run(case: Path, session: Session, *, decisions: list[str], consents: list[str], worker: Any, asker: Any,
        engine: str = "auto", factory_root: Path | None = None, revise: bool = False, at: int = 0,
        through: int = 2) -> dict[str, Any]:
    if any(not CONSENT.fullmatch(item) for item in consents):
        raise ScenarioError("a consent reads round:N, N from 0 to 5, and pays for one round of State N")
    session.data["consents"] += consents
    session.save()
    here = next_action(case, through)
    action, state = here["action"], here["state"]
    if session.data["pending"]:
        return _pending_stop(session, here)
    if action == "none" and not decisions:
        return {"stopped": "done", "who": "owner", "next": f"States 0 to {through} are closed; show the owner what changed."}
    if decisions:
        # a decision enters at the earliest state, then at the rules it changes; a delegated State 2 takes it
        # from its own inputs
        if at == 2 and state2_delegation.required(case):
            raise ScenarioError("a delegated State 2 takes the decisions from its own inputs")
        if at > through:
            raise ScenarioError(f"State {at} is led with --through 6")
        if at > 2 and here["step"] and state < at and not (here["step"].endswith("_round") and at <= owed_later(case, state)):
            raise ScenarioError(f"State {state} is open at {here['step']}; close it before State {at} takes the decision in")
        begun: dict[str, Any] = {**here, "step": here["step"] or "state0_frame", "state": at}
        return _revise(case, session, begun, decisions, worker, topics=revise)
    if action == "delegate.repair" or (action == "dispose" and revise):
        return _revise(case, session, here, [], worker, topics=revise)
    if action != "questions.ask" and "SOURCE-UNPLACED" in here["codes"]:
        return _stop("write_state", here, "A decision taken under the owner's delegation is not placed: run python "
                     "tools/source_ledger.py place CASE, read what it leaves to later states, commit, then run again.",
                     codes=here["codes"])
    if action != "questions.ask":
        hint = {"dispose": f"python tools/design_questions.py status CASE --state {state}; then dispose each topic: "
                           "--fixed, --carried or --accepted. For topics the text itself must answer, run with "
                           "--revise first.",
                "write_state": "Write or restore the state: python tools/authoring.py local PROJECT next",
                }.get(action, "python tools/authoring.py local PROJECT next names the command of this step")
        return _stop(action if action in STOPS else "repair_tool_run", here, hint, codes=here["codes"])
    if _dirty(case):
        return _stop("commit", here, "Commit the text the round will read.")
    paid = f"round:{state}"
    if paid not in session.data["consents"]:
        return _stop("consent", here, f"Ask the owner for one paid question round of State {state}, then run with "
                                      f"--consent {paid}.")
    bound = authoring_advance._confirmed(case, here["graph_action"], engine, factory_root, graph=GRAPHS[through])
    # spent before the call: a round that fails half way was paid for too
    session.data["consents"].remove(paid)
    session.log(did="consent_spent", consent=paid, confirmed=bound)
    from questions_workbench import service

    done = service.ask_round(case, state, asker, factory_root=factory_root)
    session.log(did="round", state=state, round=done["round"], closed=done["closed"])
    after = next_action(case, through)
    return _stop("commit", after, f"Commit {done['round']} of State {state} as written, then run again.",
                 round=done["round"], closed=done["closed"], owner_questions=done.get("owner_questions"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "run", "accept", "reject"):
        command = commands.add_parser(name)
        command.add_argument("case", type=Path)
        if name in ("status", "run"):
            command.add_argument("--through", type=int, choices=sorted(GRAPHS), default=2,
                                 help="the last state led through: 2, or 6 for the modules, flows, operations and closures")
        if name != "status":
            command.add_argument("--session", type=Path, required=True)
        if name == "reject":
            command.add_argument("--why", required=True)
        if name == "run":
            command.add_argument("--decision", action="append", default=[], help="an owner decision a state must take in")
            command.add_argument("--state", type=int, choices=(0, 2, 3, 4, 5, 6), default=0,
                                 help="where --decision enters: States 0-1, the rules of State 2, or one of States 3 to 6")
            command.add_argument("--consent", action="append", default=[], help="round:N, one paid round the owner agreed to")
            command.add_argument("--revise", action="store_true",
                                 help="give the topics that wait for a disposition to a revision")
            command.add_argument("--worker-model", default=WORKER_MODEL)
            command.add_argument("--provider", choices=authoring_advance.PROVIDERS, default="codex")
            command.add_argument("--engine", choices=authoring_advance.ENGINES, default="auto")
            command.add_argument("--factory-root", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            result = next_action(args.case, args.through)
        else:
            session = Session(args.session, args.case)
            if args.command == "accept":
                result = accept(args.case, session)
            elif args.command == "reject":
                result = reject(session, args.why)
            else:
                from questions_workbench.provider import ClaudeCliProvider

                result = run(args.case, session, decisions=args.decision, consents=args.consent,
                             worker=ClaudeCliProvider(args.worker_model),
                             asker=authoring_advance.model_provider(args.provider), engine=args.engine,
                             factory_root=args.factory_root, revise=args.revise, at=args.state,
                             through=args.through)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
