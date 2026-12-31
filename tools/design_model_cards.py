"""Author State 1 models through the decision map. Markdown is a projection."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import design_index
import state_forms

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "skills/spec-authoring/decision_map.json"
INDEX = ROOT / "PROJECT_INDEX.json"
CARDS = "01_model_cards.json"
OUTPUT = "01_models.md"
SCHEMA = "spec_workbench_model_cards.v2"
ID = re.compile(r"M[0-9]{2,}")
TOOL = "tools/design_model_cards.py"


def required(case: Path) -> bool:
    # The policy lives in the tool checkout, outside the writable case.
    if (case / CARDS).exists() or (case / CARDS).is_symlink():
        return True
    return any(p.get("state1_format") == "cards" and case.resolve().parts[-2:] == Path(p["path"]).parts
               for p in json.loads(INDEX.read_text(encoding="utf-8"))["projects"])


def questions() -> dict[str, str]:
    items = json.loads(MAP.read_text(encoding="utf-8"))["states"]["1"]["items"]
    return {item["id"]: item["question"] for item in items}


def instructions(case: Path, display: str) -> dict:
    import shlex
    path = shlex.quote(display)
    migrate = (case / OUTPUT).exists() and not (case / CARDS).exists()
    start = "migrate " + path if migrate else "create " + path + " M01"
    return {
        "instruction": (
            f"State 1: use python {TOOL} {start} > draft.json for "
            + ("all existing models" if migrate else "a new ID (replace M01 with an unused ID)")
            + f", or python {TOOL} revise {path} M01 > draft.json for an existing ID. "
            "Match each S1-03 fact to a decision or inference in S1-04. S1-18 is identity only. Use the current requirements for facts and lifecycle. "
            f"Run python {TOOL} submit {path} draft.json. Never edit generated Markdown."
        ),
        "questions": questions(),
        "source": CARDS,
        "generated": OUTPUT,
    }


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or value.strip().lower() in {
        "todo", "tbd", "...", "?", "-", "n/a", "placeholder"
    }:
        raise ValueError(f"{label}: supply an answer or explain why it does not apply")
    if any(line.lstrip().startswith(("#", "```", "~~~")) for line in value.splitlines()):
        raise ValueError(f"{label}: headings and fences belong to the renderer")
    return value.strip()


def _facts(mid, facts, grounds):
    if not isinstance(facts, dict) or not facts or not isinstance(grounds, dict) or facts.keys() != grounds.keys():
        raise ValueError(f"{mid}: S1-03 facts and S1-04 grounds need matching nonempty keys")
    lines = []
    for key, fact in facts.items():
        if not re.fullmatch(r"F[0-9]+", key):
            raise ValueError(f"{mid}: expected fact ID such as F01")
        basis = grounds[key]
        if not isinstance(basis, dict) or set(basis) not in ({"decision"}, {"inference"}):
            raise ValueError(f"{mid} {key}: cite one decision or explain the inference")
        kind, reason = next(iter(basis.items()))
        reason = _text(reason, f"{mid} {key} {kind}")
        if kind == "decision" and not re.search(r"\b[A-Z][A-Z0-9]*-\d+\b|§\s*\d+", reason):
            raise ValueError(f"{mid} {key}: cite a decision ID or brief section")
        if reason.lower().rstrip(".") == "none":
            raise ValueError(f"{mid} {key}: missing basis")
        lines.append(f"- {key}: {_text(fact, key)} ({kind}: {reason})")
    return "\n".join(lines)


def _identity_question(mid, item, identity):
    if item == {"status": "resolved"} and identity != "UNRESOLVED":
        return "None."
    if (isinstance(item, dict) and set(item) == {"status", "impact", "question"}
            and item["status"] == "blocked" and item["impact"] in ("classification", "source", "continuity")):
        return f"BLOCK: {item['impact']} — {_text(item['question'], mid)}"
    raise ValueError(f"{mid}: S1-18 needs resolved or an identity BLOCK with impact and question")


def _blank(prompts):
    return {**dict.fromkeys(prompts, ""), "S1-03": {"F01": ""},
            "S1-04": {"F01": {"decision": ""}}, "S1-18": {"status": ""}}


def _model(card: dict, prompts: dict[str, str]) -> str:
    if not isinstance(card, dict) or set(card) != {"id", "name", "answers"}:
        raise ValueError("each card needs exactly id, name and answers")
    mid = card["id"]
    if not isinstance(mid, str) or not ID.fullmatch(mid):
        raise ValueError("use a model ID such as M01")
    name = _text(card["name"], mid)
    if len(name.splitlines()) != 1:
        raise ValueError(f"{mid}: name must be one line")
    answers = card["answers"]
    if not isinstance(answers, dict) or set(answers) != set(prompts):
        raise ValueError(f"{mid}: answer every decision-map item S1-01 through S1-18 exactly once")
    a = {int(k[3:]): _text(v, f"{mid} {k}") for k, v in answers.items()
         if k not in ("S1-03", "S1-04", "S1-18")}
    a[3] = _facts(mid, answers["S1-03"], answers["S1-04"])
    a[18] = _identity_question(mid, answers["S1-18"], a[9])
    if any(isinstance(answers[k], str) and answers[k].strip() == question for k, question in prompts.items()):
        raise ValueError(f"{mid}: answer the prompts instead of copying them")
    if any(a[i].casefold().rstrip(".") == "none" for i in (1, 2, 7, 8, 12, 16)):
        raise ValueError(f"{mid}: missing substantive answers")
    if a[9] not in ("entity", "value", "UNRESOLVED"):
        raise ValueError(f"{mid} S1-09: expected entity, value or UNRESOLVED")
    if a[9] == "UNRESOLVED" and not a[18].startswith("BLOCK:"):
        raise ValueError(f"{mid}: unresolved identity needs a BLOCK: question")
    if a[9] == "entity" and a[10].lower().rstrip(".") == "none":
        raise ValueError(f"{mid}: give the source of entity identity")
    evidence = f"- Substitution: {a[7]}\n- Continuity: {a[8]}"
    if a[9] != "value":
        evidence += f"\n- Identified by: {a[10]}"
    else:
        evidence += f"\n- Identity applicability: {a[10]}"
    meaning = "\n\n".join(a[i] for i in (1, 2, 3, 14, 15, 17))
    evidence += "\n\nAuthor checks (not product rules):\n" + "\n".join(
        f"- S1-{i:02} {label}: {a[i]}" for i, label in
        ((5, "Separation"), (6, "Structure"), (11, "Projection")))
    sections = [("Meaning", meaning), ("Identity", a[9]), ("Identity evidence", evidence),
                ("Source of truth", a[12]), ("Lifecycle candidate", a[13]),
                ("Persistence candidate", a[16]), ("Open questions", a[18])]
    return f"## Model {mid} — {name}\n\n" + "\n\n".join(f"### {h}\n\n{v}" for h, v in sections)


def render(data: dict) -> bytes:
    if not isinstance(data, dict) or set(data) != {"schema", "models"} or data["schema"] != SCHEMA:
        raise ValueError("invalid State 1 card document")
    cards = data["models"]
    if not isinstance(cards, list) or not cards:
        raise ValueError("at least one model card is required")
    prompts = questions()
    bodies = [_model(card, prompts) for card in cards]
    if len({card["id"] for card in cards}) != len(cards):
        raise ValueError("duplicate model ID")
    return ("# State 1 — Domain models\n\n" + "\n\n".join(bodies) + "\n").encode()


def _paths(case):
    paths = (case / CARDS, case / OUTPUT)
    if not case.is_dir() or any(p.is_symlink() or (p.exists() and not p.is_file()) for p in paths):
        raise ValueError("expected a case directory and regular State 1 files")
    return paths


def _others(case, index):
    extra = {p.name for p in state_forms.documents(case, 1) if p.name != OUTPUT}
    extra.update(i["source"]["path"] for i in index["items"]
                 if i["state"] == 1 and i["kind"] == "model" and i["source"]["path"] != OUTPUT)
    if extra:
        raise ValueError("additional State 1 sources: " + ", ".join(sorted(extra)))


def verify(case: Path, index=None) -> None:
    cards, output = _paths(case)
    if not cards.exists():
        raise ValueError(f"missing {CARDS}; use {TOOL} migrate for existing models or create for a new model")
    data = _read(cards)
    expected = render(data)
    if not output.exists() or output.read_bytes() != expected:
        raise ValueError(f"{OUTPUT} differs from cards; review the diff before using {TOOL} render")
    index = index if index is not None else design_index.build_index(case)
    _others(case, index)
    ids = [i["explicit_id"] for i in index["items"] if i["state"] == 1 and i["kind"] == "model"]
    if ids != [c["id"] for c in data["models"]]:
        raise ValueError("indexed models differ from cards")


def _version(case):
    return [hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for p in _paths(case)]


def _legacy(case):
    index = design_index.build_index(case)
    _others(case, index)
    ids = [i["explicit_id"] for i in index["items"] if i["state"] == 1 and i["kind"] == "model"]
    if not ids or len(ids) != len(set(ids)) or not all(ids):
        raise ValueError("migration needs uniquely identified existing models")
    return ids


def draft(case, operation, mid=None):
    cards, output = _paths(case)
    version = _version(case)
    prompts = questions()
    if cards.exists():
        verify(case)
        current = _read(cards)["models"]
    else:
        current = []
    if operation == "migrate":
        if current or not output.exists():
            raise ValueError("migrate only an existing Markdown-only case")
        ids = _legacy(case)
    else:
        if output.exists() and not current:
            raise ValueError("migrate the complete existing document first")
        if not mid or not ID.fullmatch(mid):
            raise ValueError("expected a model ID such as M01")
        ids = [mid]
    models = []
    for key in ids:
        found = next((c for c in current if c["id"] == key), None)
        if bool(found) != (operation == "revise"):
            raise ValueError(f"{key}: use revise for an existing model and create for a new one")
        models.append(found or {"id": key, "name": "", "answers": _blank(prompts)})
    return {"operation": operation, "base": version, "questions": prompts, "models": models}


def submit(case, form):
    from design_editor import _atomic_replace
    if not isinstance(form, dict) or set(form) != {"operation", "base", "questions", "models"}:
        raise ValueError("expected a complete draft")
    if form["base"] != _version(case) or form["questions"] != questions():
        raise ValueError("stale draft; reopen it against the current files and decision map")
    op = form["operation"]
    if op not in ("create", "revise", "migrate"):
        raise ValueError("unknown card operation")
    models = form["models"]
    render({"schema": SCHEMA, "models": models})
    original = draft(case, op, models[0]["id"])
    if [m["id"] for m in models] != [m["id"] for m in original["models"]]:
        raise ValueError("submit exactly the requested models in order")
    cards, output = _paths(case)
    current = _read(cards)["models"] if cards.exists() else []
    if op == "revise":
        models = [models[0] if m["id"] == models[0]["id"] else m for m in current]
    else:
        models = current + models
    data = {"schema": SCHEMA, "models": models}
    body = render(data)
    _others(case, design_index.build_index(case))
    if form["base"] != _version(case):
        raise ValueError("stale draft")
    old = {p: p.read_bytes() if p.exists() else None for p in (cards, output)}
    try:
        _atomic_replace(cards, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode(), 0o644)
        _atomic_replace(output, body, 0o644)
        verify(case)
    except Exception:
        for path, before in old.items():
            if path.exists() and path.read_bytes() == before:
                continue
            if before is None:
                path.unlink(missing_ok=True)
            else:
                _atomic_replace(path, before, 0o644)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="op", required=True)
    for name in ("create", "revise", "migrate", "submit", "verify", "render"):
        cmd = commands.add_parser(name)
        cmd.add_argument("case", type=Path)
        if name in ("create", "revise"):
            cmd.add_argument("id")
        if name == "submit":
            cmd.add_argument("form", type=Path)
    args = parser.parse_args(argv)
    try:
        case = args.case.resolve()
        if args.op in ("create", "revise", "migrate"):
            print(json.dumps(draft(case, args.op, getattr(args, "id", None)), ensure_ascii=False, indent=2))
        elif args.op == "verify":
            verify(case)
        else:
            import fcntl
            import os
            from design_editor import _atomic_replace
            fd = os.open(case, os.O_RDONLY | os.O_DIRECTORY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                if args.op == "submit":
                    submit(case, _read(args.form))
                else:
                    cards, output = _paths(case)
                    _atomic_replace(output, render(_read(cards)), 0o644)
                    verify(case)
            finally:
                os.close(fd)
    except (OSError, ValueError) as exc:
        print(f"State 1: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
