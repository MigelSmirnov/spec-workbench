#!/usr/bin/env python3
"""Gaps in the specification that the Factory proved, until each is corrected in the state that owns it.

The Factory (``tools/spec_claims.py`` there, docs/SPEC_CLAIMS.md) asks several models what they were not told and proves
a gap by generating again with the missing fact. ``take`` brings the proven ones into the case. The fact that proved a
gap is a note of State 7; the decision behind it may belong to an earlier state, so each claim is placed before anything
is corrected:

    python tools/factory_claims.py take    CASE --claims <factory>/projects/P/specs/claims/M.json
    python tools/factory_claims.py place   CASE ID --state N --why "..."
    python tools/factory_claims.py correct CASE ID --quote "the passage that now says it"
    python tools/factory_claims.py decline CASE ID --reason "..."
    python tools/factory_claims.py status  CASE [--step claims_placed|claims_corrected]

A correction holds while its passage stands: when the text loses it, the claim opens again. Whether the corrected
specification is enough is shown by the Factory's next generation, not here.

This repository is public and the Factory is not: of a claim only the question, the line, the fact, its source and the
counts are kept. The models' code and errors and the owner's recorded answer stay in the Factory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from questions_workbench.documents import design_documents
from source_check import plain

FILE = "factory_claims.json"
SCHEMA = "spec_workbench_factory_claims.v1"
STATUS_SCHEMA = "spec_workbench_factory_claims_status.v1"
FACTORY_SCHEMA = "factory_spec_claims.v1"
STEPS = ("claims_placed", "claims_corrected")
STATES = range(0, 8)


class ClaimsError(ValueError):
    pass


def load(case: Path) -> dict[str, Any]:
    path = case / FILE
    if not path.is_file():
        return {"schema_version": SCHEMA, "claims": {}}
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ClaimsError(f"{FILE} is not JSON: {error}") from error
    if not isinstance(record, dict) or record.get("schema_version") != SCHEMA or not isinstance(record.get("claims"), dict):
        raise ClaimsError(f"{FILE} must carry schema_version {SCHEMA} and claims")
    return record


def _write(case: Path, record: dict[str, Any]) -> None:
    (case / FILE).write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _texts(case: Path, state: int) -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path, own in
                     ((path, own) for own, path in design_documents(case, max(STATES))) if own == state)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _proof(claim: dict[str, Any]) -> dict[str, Any] | None:
    """The check that proves a claim, held to its own counts and not to the word `proven`."""
    for check in claim["checks"]:
        before, after = check["before"], check["after"]
        if (check["verdict"] == "proven" and before and before.keys() == after.keys()
                and all(row["failed"] and not row["passed"] for row in before.values())
                and all(row["passed"] and not row["failed"] and not row["unmeasured"] for row in after.values())):
            return check
    return None


def take(case: Path, source: Path) -> dict[str, Any]:
    """Bring the proven claims of one module. What is already placed or corrected here stays as it is."""
    record = load(case)
    try:
        given = json.loads(source.read_text(encoding="utf-8"))
        if given["schema_version"] != FACTORY_SCHEMA:
            raise ClaimsError(f"{source} is not {FACTORY_SCHEMA}")
        taken, unproven = [], []
        for claim in given["claims"]:
            key = f"{given['module']}-{given['local_spec_sha256'][:8]}-{claim['id']}"
            if (check := _proof(claim)) is None:
                unproven.append(claim["id"])
            elif key not in record["claims"]:
                record["claims"][key] = {
                    "project": given["project"], "module": given["module"], "scope": claim["scope"],
                    "missing": claim["reports"][0]["missing"], "spec_line": claim["spec_line"],
                    "fact": check["fact"], "source": check["source"],
                    "models": {model: {"before": f"{check['before'][model]['passed']}/{_judged(check['before'][model])}",
                                       "after": f"{row['passed']}/{_judged(row)}"} for model, row in check["after"].items()},
                    "factory_commit": check["factory_commit"]}
                taken.append(key)
    except (KeyError, TypeError, IndexError, AttributeError, ValueError) as error:
        if isinstance(error, ClaimsError):
            raise
        raise ClaimsError(f"{source} is not a record of claims: {error!r}") from error
    if taken:
        _write(case, record)
    return {"taken": taken, "left_unproven": unproven}


def _judged(row: dict[str, int]) -> int:
    return row["passed"] + row["failed"]


def _claim(record: dict[str, Any], key: str) -> dict[str, Any]:
    if key not in record["claims"]:
        raise ClaimsError(f"no claim {key}; claims: {', '.join(record['claims']) or 'none'}")
    return record["claims"][key]


def place(case: Path, key: str, state: int, why: str) -> dict[str, Any]:
    """Name the earliest state that owns the missing fact."""
    record = load(case)
    claim = _claim(record, key)
    if state not in STATES or not why.strip():
        raise ClaimsError("name a state from 0 to 7 and why the fact is its own")
    claim["placed"] = {"state": state, "why": why.strip(), "texts_sha256": _digest(_texts(case, state))}
    claim.pop("corrected", None)
    claim.pop("declined", None)
    _write(case, record)
    return claim["placed"]


def correct(case: Path, key: str, quote: str) -> dict[str, Any]:
    """Close a claim by the passage of its state that now says what was missing."""
    record = load(case)
    claim = _claim(record, key)
    if (placed := claim.get("placed")) is None:
        raise ClaimsError(f"{key}: place the claim first")
    text, passage = _texts(case, placed["state"]), plain(quote)
    if _digest(text) == placed["texts_sha256"]:
        raise ClaimsError(f"{key}: State {placed['state']} has not changed since the claim was placed")
    if not passage or passage not in plain(text):
        raise ClaimsError(f"{key}: State {placed['state']} does not carry this passage")
    claim["corrected"] = {"quote": passage}
    _write(case, record)
    return claim["corrected"]


def decline(case: Path, key: str, reason: str) -> dict[str, Any]:
    record = load(case)
    claim = _claim(record, key)
    if not reason.strip():
        raise ClaimsError("say why the specification stays as it is")
    claim["declined"] = reason.strip()
    _write(case, record)
    return {"declined": claim["declined"]}


def status(case: Path, step: str | None = None) -> dict[str, Any]:
    """What is open, of one step or of both. A case the Factory sent nothing to is ready."""
    findings: list[dict[str, Any]] = []
    try:
        for key, claim in load(case)["claims"].items():
            if claim.get("declined"):
                continue
            said = f"{key} {claim['scope']}: {claim['missing']} Proven by: {claim['fact']}"
            if "placed" not in claim:
                findings.append({"step": "claims_placed", "code": "CLAIM-UNPLACED", "key": key,
                                 "message": f"{said} (no state owns it yet)"})
                continue
            state = claim["placed"]["state"]
            if "corrected" not in claim:
                code, message = "CLAIM-OPEN", f"State {state} owes: {said}"
            elif claim["corrected"]["quote"] not in plain(_texts(case, state)):
                code, message = "CLAIM-LOST", f"State {state} lost the passage that answered: {said}"
            else:
                continue
            findings.append({"step": "claims_corrected", "code": code, "key": key, "state": state, "message": message})
    except (ClaimsError, KeyError, TypeError) as error:
        findings = [{"step": name, "code": "CLAIMS-INVALID", "message": f"{FILE}: {error}"} for name in STEPS]
    findings = [{**finding, "severity": "block"} for finding in findings if step in (None, finding["step"])]
    return {"schema_version": STATUS_SCHEMA, "project_root": case.resolve().name, "step": step,
            "ready": not findings, "findings": findings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("take", "place", "correct", "decline", "status"):
        command = commands.add_parser(name)
        command.add_argument("case", type=Path)
        if name == "take":
            command.add_argument("--claims", type=Path, required=True)
        elif name == "status":
            command.add_argument("--step", choices=STEPS)
        else:
            command.add_argument("key")
        if name == "place":
            command.add_argument("--state", type=int, required=True)
            command.add_argument("--why", required=True)
        if name == "correct":
            command.add_argument("--quote", required=True)
        if name == "decline":
            command.add_argument("--reason", required=True)
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.case.is_dir():
        parser.error(f"{args.case} is not a case directory")
    if args.command == "status":
        report = status(args.case, args.step)
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else
              "\n".join(["ready" if report["ready"] else "open", *(f"  {item['message']}" for item in report["findings"])]))
        return 0 if report["ready"] else 1
    try:
        payload = {"take": lambda: take(args.case, args.claims),
                   "place": lambda: place(args.case, args.key, args.state, args.why),
                   "correct": lambda: correct(args.case, args.key, args.quote),
                   "decline": lambda: decline(args.case, args.key, args.reason)}[args.command]()
    except (ClaimsError, OSError) as error:
        print(f"factory_claims: {error}", file=sys.stderr)
        return 2
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
