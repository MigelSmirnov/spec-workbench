"""A correspondence written as prose (SPEC_STANDARD §2, NOTE_GATE.md
"A correspondence is data").

A note that goes through the members of one closed key set and gives each
member its own pick from a closed vocabulary holds a table. The key set is
the members of one enumeration (``for the X member of = models.E``) or the
variants of one discriminated union (``for a ProjectListAnswer``); the pick is
a member of another enumeration or a declared model. The generator reads such
a table as prose, and each candidate rebuilds it its own way: registry
``_render_owner_page`` gave every answer variant its controls in one note, and
the form each action carries was guessed differently in every run.

Behaviour chosen per member (``as decimal digits for the INTEGER member``)
picks no closed value and stays prose; so does a member chosen by a condition
(``the START_FAILED member ... when any step fails``), where the member is the
outcome, not the key. Two implementations that agree with such a note answer
the same; two that read a table from prose need not.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

MIN_KEYS = 3
MIN_PICKING_KEYS = 2

_MEMBER = r"the (?P<member>[A-Z][A-Z0-9_]*) member(?: \(value [^)]*\))? of = models\.(?P<enum>[A-Za-z_][A-Za-z0-9_]*)"
ANY_MEMBER_RE = re.compile(r"\b" + _MEMBER)
KEY_MEMBER_RE = re.compile(r"\b(?:for|as) (?:each |every )?" + _MEMBER)
KEY_VARIANT_RE = re.compile(r"\bfor (?:a|an|each|every) (?P<variant>[A-Z][A-Za-z0-9_]*)\b")
WORD_RE = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")


def load_models(project: Path) -> dict[str, dict[str, Any]]:
    """Declared models of a case: the model closures, then the assembled spec."""
    models: dict[str, dict[str, Any]] = {}
    sources = sorted(project.glob("60_model_closure*.json")) + [project / "global_spec.json"]
    for path in sources:
        if not path.is_file():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        declared = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(declared, dict):
            continue
        for name, entry in declared.items():
            if isinstance(entry, dict):
                models.setdefault(str(name), entry)
    return models


def _union_of(models: dict[str, dict[str, Any]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for name, entry in sorted(models.items()):
        if entry.get("kind") != "discriminated_union":
            continue
        for variant in entry.get("variants") or []:
            if isinstance(variant, str):
                result.setdefault(variant, name)
    return result


def _keys(text: str, union_of: dict[str, str]) -> list[tuple[int, int, str, str]]:
    """(start, end, family, key) of every key mention, in text order."""
    keys: list[tuple[int, int, str, str]] = []
    for match in KEY_MEMBER_RE.finditer(text):
        keys.append((match.start(), match.end(), "models." + match.group("enum"), match.group("member")))
    for match in KEY_VARIANT_RE.finditer(text):
        variant = match.group("variant")
        if variant in union_of:
            keys.append((match.start(), match.end(), "models." + union_of[variant], variant))
    return sorted(keys)


def _picks(segment: str, family: str, family_members: set[str], models: dict[str, Any]) -> set[str]:
    """Closed values a key's segment picks: members of another enumeration,
    declared models that are not keys of the same family."""
    key_enum = family.split(".", 1)[1]
    picks = {
        f"{match.group('enum')}.{match.group('member')}"
        for match in ANY_MEMBER_RE.finditer(segment)
        if match.group("enum") != key_enum
    }
    segment_without_members = ANY_MEMBER_RE.sub(" ", segment)
    picks |= {
        word for word in WORD_RE.findall(segment_without_members)
        if word in models and word not in family_members and word != key_enum
    }
    return picks


def note_correspondences(text: str, models: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """The tables one note's prose holds: per key family, the keys and the
    keys whose segment picks a closed value."""
    union_of = _union_of(models)
    keys = _keys(text, union_of)
    by_family: dict[str, list[int]] = defaultdict(list)
    for index, (_start, _end, family, _key) in enumerate(keys):
        by_family[family].append(index)
    tables: list[dict[str, Any]] = []
    for family, indexes in sorted(by_family.items()):
        members = {keys[index][3] for index in indexes}
        if len(members) < MIN_KEYS:
            continue
        picking: dict[str, set[str]] = defaultdict(set)
        for position, index in enumerate(indexes):
            start, end, _family, key = keys[index]
            # the key's segment runs to the next key of the same family; a
            # pick written before its key ("the customer for the CUSTOMER
            # member") falls in the previous key's segment, which counts the
            # same pick for a neighbour and keeps the count honest
            following = indexes[position + 1] if position + 1 < len(indexes) else None
            stop = keys[following][0] if following is not None else len(text)
            for pick in _picks(text[end:stop], family, members, models):
                picking[key].add(pick)
        if len(picking) < MIN_PICKING_KEYS:
            continue
        tables.append({
            "family": family,
            "keys": sorted(members),
            "picking_keys": sorted(picking),
            "picks": sorted(set().union(*picking.values())),
        })
    return tables


def findings(notes: list[dict[str, Any]], models: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for note in notes:
        for table in note_correspondences(note["text"], models):
            family = table["family"]
            keys = table["keys"]
            shown = ", ".join(table["picks"][:6]) + (", ..." if len(table["picks"]) > 6 else "")
            finding: dict[str, Any] = {
                "severity": "block",
                "code": "correspondence_in_prose",
                "message": (
                    f"Note gives {len(keys)} keys of = {family} each its own closed value "
                    f"({len(table['picking_keys'])} pick one: {shown}). That is a table "
                    "written as prose: every generator rebuilds it its own way."
                ),
                "line": note["line"],
                "scope": note["scope"],
                "keys": keys,
                "picks": table["picks"],
            }
            finding["hint"] = (
                "not decided — decide in data: place the correspondence as a record "
                f"table of the data provider, one row per key of = {family} and a "
                "column for each value it picks, complete over the keys, filled "
                "through the table form (SPEC_STANDARD §6.10, §15.2). The note then "
                "says one thing: 'the row of the imported <TABLE> constant whose "
                "<key field> is ...'. Behaviour chosen per member, and a member "
                "chosen by a condition, stay prose. SPEC_STANDARD §2; NOTE_GATE.md "
                "'A correspondence is data'."
            )
            result.append(finding)
    return result
