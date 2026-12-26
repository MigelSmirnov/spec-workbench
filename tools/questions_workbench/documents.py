"""Which design texts a question round reads, and what it asks about them."""
from __future__ import annotations

from typing import Any

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEQUENCE = ROOT / "skills" / "spec-authoring" / "authoring_sequence.json"
STATE_HEADING = re.compile(r"^#\s+State\s+(\d+)\b", re.IGNORECASE)
# State 7 is asked module by module, on the prompts the Factory builds (units.py).
MODULE_STATE = 7
SPEC_FILE = "global_spec.json"
FACTORY_ROOT_ENV = "SPEC_WORKBENCH_FACTORY_ROOT"
# The canonical State 7 source (notes_workbench.propagation.DEFAULT_SOURCE).
NOTES_SOURCE = "80_notes.md"


class QuestionScopeError(ValueError):
    pass


def text_state(text: str) -> int | None:
    """The state a design text belongs to, read from its first heading."""
    for line in text.splitlines():
        if line.startswith("#"):
            match = STATE_HEADING.match(line)
            return int(match.group(1)) if match else None
    return None


def document_state(path: Path) -> int | None:
    """The state a design document belongs to, read from its first heading."""
    return text_state(path.read_text(encoding="utf-8"))


def unnamed_state_document(case: Path, state: int) -> Path | None:
    """A document the case holds for ``state`` whose first heading does not name it.

    A state is found by its document's first heading (``# State N — …``); a
    document without one is invisible to the rounds, and every check that
    asks only the states it finds - the chain's question gate, admission
    FA019 - passed that state over without a word. registry's 80_notes.md
    began with ``## random_values`` from 2026-11-16 to 2026-11-26: State 7 was
    never asked while its notes went through ten Route B runs, and its first
    round found 117 blocking topics, 84 of them in the first accepted spec.
    Today the one document known by its name is State 7's notes source.
    """
    if state != MODULE_STATE:
        return None
    path = case / NOTES_SOURCE
    if path.is_file() and document_state(path) != MODULE_STATE:
        return path
    return None


def unnamed_state_reason(path: Path, state: int) -> str:
    return (f"{path.name} holds State {state} but its first heading does not name it "
            f"('# State {state} — <title>'), so no question round can see it and State {state} "
            "would pass unasked; give it that heading")


def design_documents(case: Path, state: int) -> list[tuple[int, Path]]:
    """Top-level documents of states 0..state, in state order."""
    found = []
    for path in sorted(case.glob("*.md")):
        found_state = document_state(path)
        if found_state is not None and found_state <= state:
            found.append((found_state, path))
    return sorted(found, key=lambda item: (item[0], item[1].name))


def later_documents(case: Path, state: int) -> list[tuple[int, Path]]:
    """Top-level documents of the states after `state`, in state order."""
    found = []
    for path in sorted(case.glob("*.md")):
        found_state = document_state(path)
        if found_state is not None and found_state > state:
            found.append((found_state, path))
    return sorted(found, key=lambda item: (item[0], item[1].name))


def question_scope(state: int, sequence_path: Path = SEQUENCE) -> str:
    """The stop rule of a state: which questions belong to it."""
    sequence = json.loads(sequence_path.read_text(encoding="utf-8"))
    for phase in sequence["phases"]:
        if phase.get("semantic_state") == state and phase.get("question_scope"):
            return str(phase["question_scope"])
    raise QuestionScopeError(f"no phase of State {state} declares a question_scope")


def question_states(sequence_path: Path = SEQUENCE) -> list[int]:
    """The states that declare a question_scope, in order."""
    sequence = json.loads(sequence_path.read_text(encoding="utf-8"))
    return sorted({int(p["semantic_state"]) for p in sequence["phases"]
                   if p.get("question_scope") and p.get("semantic_state") is not None})


def gap_needs_requirement(state: int, sequence_path: Path = SEQUENCE) -> bool:
    """Whether this phase judges choices by their owner and required result."""
    return any(p.get("semantic_state") == state and p.get("gap_needs_requirement")
               for p in json.loads(sequence_path.read_text(encoding="utf-8"))["phases"])


def factory_root() -> Path | None:
    """The Factory checkout SPEC_WORKBENCH_FACTORY_ROOT names, or the sibling
    `code_factory`; None when there is none."""
    override = os.environ.get(FACTORY_ROOT_ENV)
    if override:
        return Path(override)
    for candidate in (ROOT.parent / "code_factory", ROOT.parent.parent / "code_factory"):
        if (candidate / "tools" / "generate_agent.py").is_file():
            return candidate
    return None


STANDARD_PATH = "skills/spec-authoring/SPEC_STANDARD.md"


def standard_sections(state: int, sequence_path: Path = SEQUENCE, repo: Path | None = None) -> list[dict[str, str]]:
    """The SPEC_STANDARD sections the phase asked at `state` lists in its `docs`,
    each verbatim with its subsections, cut by the extractor `spec_standard`
    uses (notes_authoring.standard.section). A reviewer and the judge of the
    state's round are given exactly these: the rules the state is written by,
    never the whole standard and never a paraphrase — less only the rules a
    later state owns (`later_rules`, _without_later_rules)."""
    from notes_authoring import standard

    sequence = json.loads(sequence_path.read_text(encoding="utf-8"))
    found: list[dict[str, str]] = []
    for phase in sequence["phases"]:
        if phase.get("semantic_state") != state or not phase.get("question_scope"):
            continue
        for doc in phase.get("docs") or []:
            if doc.get("path") != STANDARD_PATH or not doc.get("section"):
                continue
            cut = standard.section(str(doc["section"]), repo or ROOT)
            found.append({"section": cut["section"] or "", "title": cut["title"], "why": str(doc.get("why") or ""),
                          "text": _without_later_rules(cut["text"], doc.get("later_rules") or [], cut["title"])})
    return found


def _without_later_rules(text: str, later: list[dict[str, Any]], title: str) -> str:
    """The section without the rules a later state owns. A phase may read a
    section whose other rules govern a later layer — State 1 reads §5 for model
    kinds and identity, while "every field with its type" is the State 6 model
    closure, which State 1's purpose leaves to it (cabinet-kernel State 1
    round-76: eight models judged for missing types). Each such rule is named
    verbatim in the phase's `later_rules` with the state that owns it and what
    it is about; its bullet is cut and one line says, without quoting it, where
    it is asked — a quoted rule would stay quotable by a reviewer. A rule that
    is a clause inside a line, not a bullet (`in_line`: §5's kind table says
    "`fields` обязательны" in a cell, round-80), is cut from that line, the
    rest of the line kept. A named rule the section does not hold is refused,
    so a reworded standard cannot drop the cut silently."""
    if not later:
        return text
    lines = text.splitlines()
    owners: list[str] = []
    for entry in later:
        rule, state = str(entry["rule"]), entry["state"]
        if entry.get("in_line"):
            hits = [i for i, line in enumerate(lines) if rule in line]
            if len(hits) != 1 or lines[hits[0]].count(rule) != 1:
                raise ValueError(f"later rule {rule!r} is {'not' if not hits else 'more than once'} in a line of {title!r}")
            lines[hits[0]] = lines[hits[0]].replace(rule, "")
        else:
            hits = [i for i, line in enumerate(lines) if line.strip() == f"- {rule}"]
            if len(hits) != 1:
                raise ValueError(f"later rule {rule!r} is {'not' if not hits else 'more than once'} a bullet of {title!r}")
            lines.pop(hits[0])
        owners.append(f"{entry['about']} (State {state})")
    lines.append("")
    lines.append("Rules of this section a later state owns are left out here and asked there: " + "; ".join(owners) + ".")
    return "\n".join(lines)
