"""Lint L2–L8 of the Data Closure contract (§6), without a model.

L1 — every address resolves and is legal — is the Factory's resolver
(`notes_workbench.factory_addresses`). The rules here check that a note
followed §15: a literal with a home is named by its address (L2), every
data signal is covered (L3), an addressed enumeration is not restated (L4),
prose repeated across modules has not diverged (L5), and a member of an
addressed enumeration is named by its NAME, its value at most beside it (L6,
SPEC_STANDARD §15.3.1; owner decision 2026-11-09). A note that gives a kind
of a parameter typed `object` its own branch names, in the same clause, the
type that kind is known by, and that type reaches the module (L7, owner
decision 2026-12-15). A note that ties an optional parameter to a named member
of the enumeration another parameter takes asks whether the callable has two
inputs in one signature (L8, owner decision 2026-12-27).

The lint gives no verdict "data / not data". A signal it cannot cover is a
reason for a structure request (contract §5), never for an explanation in
the note; a false signal is fixed by narrowing the detector in `tools/`
(decision Q16), never by an exception for a module.

Not a gate yet: the contract becomes one with the writing environment.
"""

from __future__ import annotations

import ast
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from notes_authoring import binding
from notes_authoring.index import SpecIndex
from notes_authoring import judge
from notes_authoring.judge import note_sha
from notes_authoring.signals import Signal, addressed_models, detect, member_order, member_spellings

REPORT_SCHEMA = "spec_workbench_notes_lint.v1"
SHARED_SPAN_WORDS = 10  # M-D1
ORDER_CLAIM_RE = re.compile(r"(?:in this order of|declared order of)\s*=\s*models\.(?P<name>[A-Za-z_][A-Za-z0-9_]*)")
# A note that gives each member of an addressed enumeration its own rule claims
# the whole enumeration: "each member of = models.X as follows". An order claim
# ("in this order of", M-E3) may check a subset; "the declared order of" walks
# the order. Neither claims every member.
COVERAGE_CLAIM_RE = re.compile(
    r"(?:each|every) member of\s*=\s*models\.(?P<name>[A-Za-z_][A-Za-z0-9_]*)")
_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+")


# The signals whose form only raises the question (notes_authoring.judge): a
# number, a list, quoted text, members of an enumeration, a literal equal to a
# home. Every other blocking finding is certain.
SUSPECT_SIGNALS = frozenset({"number", "list", "quoted", "enum_members"})
CLAUSE_RE = re.compile(r";|\.\s+(?=[A-Z])")


def _finding(rule: str, code: str, severity: str, note: dict[str, Any], module: str | None,
             message: str, **evidence: Any) -> dict[str, Any]:
    suspect = rule in ("L2", "L8") or code == "addressed_enum_correspondence" or (
        rule == "L3" and evidence.get("signal") in SUSPECT_SIGNALS)
    return {
        "rule": rule, "code": code, "severity": severity,
        "path": note.get("path"), "line": note.get("line"), "scope": note.get("scope"),
        "module": module, "message": message,
        "certainty": "suspect" if suspect else "certain",
        "note_sha": note_sha(note.get("scope"), note.get("text", "")),
        **evidence,
    }


def _covered(signal: Signal, text: str, index: SpecIndex) -> bool:
    addressed = addressed_models(text)
    if signal.kind == "quoted":
        value = signal.text.strip()
        return index.is_name(value) or any(value in index.enums.get(name, ()) for name in addressed)
    if signal.kind == "list":
        if index.fields_of_one_model(signal.items) is not None:
            return True  # field names of a declared model: shape or sort keys (M-O1)
        return any(set(signal.items) <= set(index.enums.get(name, ())) for name in addressed)
    if signal.kind == "enum_members":
        return signal.enum in addressed
    return False  # number, path, arrow, table, design_reference


def _l2_l3(note: dict[str, Any], module: str | None, index: SpecIndex) -> list[dict[str, Any]]:
    text = note["text"]
    addressed = addressed_models(text)
    out = []
    for signal in detect(text, index.enums, index.names(), index.field_names(), index.member_names):
        if signal.kind in ("number", "quoted"):
            value = signal.text.strip()
            own_member = any(value in index.enums.get(name, ()) for name in addressed)
            homes = [] if index.is_name(value) or own_member else index.homes(value, reaching_code=True)
            if homes:
                out.append(_finding(
                    "L2", "literal_with_home", "block", note, module,
                    f"{value!r} equals the declared value of {', '.join(homes)}: if the note means that "
                    "value, name its home; if the match is chance, the literal is data without a home (L3).",
                    signal=signal.kind, value=value, homes=homes,
                ))
                continue
        if signal.kind == "enum_members" and signal.enum in addressed:
            # F4 (each member with a runtime condition: an algorithm) and F6/F7
            # (member -> value or category: a table, Q9-b/c) read alike; the
            # judge tells them apart. L4 takes the bare restatement (F3).
            names = index.member_names.get(signal.enum)
            members = index.enums.get(signal.enum, ())
            if not (len(member_order(text, members, names)) == len(members)
                    and _restated_without_conditions(text, list(members), names)):
                out.append(_finding(
                    "L3", "addressed_enum_correspondence", "block", note, module,
                    f"{len(signal.items)} members of = models.{signal.enum} are each given something: an "
                    "algorithm over runtime conditions (F4) is prose; a member -> value or category "
                    "correspondence (F6, F7) is a data-room table (Q9-b/c).",
                    signal=signal.kind, value=signal.text, items=list(signal.items), enum=signal.enum,
                    edit=f"python tools/design_data_room.py <case> create <NAME> --row-model <Model> "
                         f"--key <field of type {signal.enum}> --total  # if a correspondence",
                ))
            continue
        if not _covered(signal, text, index):
            extra = {}
            if signal.kind in ("number", "quoted"):
                # a release value with no home becomes a data-provider constant (SPEC_STANDARD 15.2)
                extra["edit"] = ("python tools/design_data_room.py <case> set_constant <UPPER_SNAKE_NAME>  "
                                 "# if the value is the same in every deployment; then name it in the note: "
                                 "the imported <UPPER_SNAKE_NAME> constant")
            elif signal.kind == "mapping":
                extra["home_kind"] = "table"  # pairs `key for value`: a correspondence by its form (§15.2)
            out.append(_finding(
                "L3", "uncovered_data_signal", "block", note, module,
                f"{signal.kind} {signal.text!r} is not covered by an address, a declared name or an "
                "addressed enumeration.",
                signal=signal.kind, value=signal.text, items=list(signal.items), enum=signal.enum, **extra,
            ))
    return out


# Between two members of a restated list (F3) stand only separators: `open, then
# business_confidential, then personal_data`. A condition between them —
# `timeout when the deadline passed; resource_exhausted when …` — is the
# algorithm form F4, which research Q9 §2.2 classes as prose.
_PURE_GAP_RE = re.compile(r"[\s,;:()\-–—]*(?:(?:then|and|or)[\s,;:()\-–—]*)*")


def _restated_without_conditions(text: str, members: list[str], names: dict[str, str] | None = None) -> bool:
    positions = []
    for member in members:
        spelled = "|".join(re.escape(s) for s in member_spellings(member, names))
        m = re.search(rf"(?<![\w.])(?:{spelled})(?![\w])", text)
        if m is None:
            return False
        positions.append((m.start(), m.end()))
    positions.sort()
    return all(_PURE_GAP_RE.fullmatch(text[a_end:b_start])
               for (_, a_end), (b_start, _) in zip(positions, positions[1:]))


def _l4(note: dict[str, Any], module: str | None, index: SpecIndex) -> list[dict[str, Any]]:
    text = note["text"]
    out = []
    for name in sorted(addressed_models(text)):
        members = index.enums.get(name)
        if not members or len(members) < 2:
            continue
        names = index.member_names.get(name)
        present = member_order(text, members, names)
        if len(present) == len(members) and _restated_without_conditions(text, present, names):
            out.append(_finding(
                "L4", "addressed_enumeration_restated", "block", note, module,
                f"every member of = models.{name} is restated next to its address with no condition "
                "between them (M-E2, form F3).",
                enum=name, members=present,
            ))
    for claim in COVERAGE_CLAIM_RE.finditer(text):
        # Owner 2026-12-08: a rule per member stays prose (SPEC_STANDARD §6.10:
        # a member's function is no data, a table of checks would be a language
        # inside the language); what a total table would give — a new member
        # cannot go without its rule — this check gives the prose.
        name = claim.group("name")
        members = index.enums.get(name)
        if not members:
            continue
        present = member_order(text[claim.end():], members, index.member_names.get(name))
        missing = [member for member in members if member not in present]
        if present and missing:
            out.append(_finding(
                "L4", "claimed_members_incomplete", "block", note, module,
                f"the note gives each member of = models.{name} its rule and names no rule for "
                f"{', '.join(missing)}: give each its rule (by its member name, §15.3.1) or drop the claim.",
                enum=name, missing=missing,
            ))
    for claim in ORDER_CLAIM_RE.finditer(text):
        name = claim.group("name")
        members = index.enums.get(name)
        if not members:
            continue
        present = member_order(text[claim.end():], members, index.member_names.get(name))
        declared = [member for member in members if member in present]
        if present != declared:
            out.append(_finding(
                "L4", "claimed_order_differs", "block", note, module,
                f"the note claims the declared order of = models.{name} and lists its members in "
                "another order (M-E3).",
                enum=name, listed=present, declared=declared,
            ))
    return out


def _l6(note: dict[str, Any], module: str | None, index: SpecIndex) -> list[dict[str, Any]]:
    """A member of an addressed enumeration named by its value alone (§15.3.1).

    Only a value that is no identifier (``expense.create``) is read: it is the
    name of no member, and the generator is given names. A value that is an
    identifier (``pending``) is also an alias the emitter writes, and as a word
    it cannot be told from prose. The value beside the member's NAME is a
    complement and passes."""
    text = note["text"]
    out = []
    for name in sorted(addressed_models(text)):
        for value, member in index.member_names.get(name, {}).items():
            if value.isidentifier():
                continue
            if not re.search(rf"(?<![\w.]){re.escape(value)}(?!\w)(?!\.\w)", text):
                continue
            if re.search(rf"(?<![\w.]){re.escape(member)}(?!\w)", text):
                continue
            out.append(_finding(
                "L6", "enum_member_by_value", "block", note, module,
                f"{value!r} names a member of = models.{name} by its value; name it {member} "
                f"(the {member} member of = models.{name}); the value may only stand beside the name.",
                enum=name, value=value, member=member,
            ))
    return out


# L7 (owner decision 2026-12-15, cabinet-kernel decisions 93 and 94). A
# parameter typed ``object`` admits any value; a note that gives one kind of it
# its own branch must say how that kind is known, or the generator guesses: by
# a list of the types it happens to import, by an attribute, by the error a
# missing attribute raises. Each kind below is known only by a type, so its
# clause names one, and the type reaches the module: a type of the module's
# own contracts, a symbol of ``imports.module_internal`` or a name bound by the
# module's line of ``imports.stdlib_by_module`` / ``imports.third_party_by_module``
# (SPEC_STANDARD §7, §12). Builtin kinds (text, bytes, a tuple, a list, a bool,
# an int, a float, None) are their own types and need nothing.
TYPED_KINDS: dict[str, re.Pattern[str]] = {
    "model": re.compile(r"\b(?:a|an|any|every|each)\s+(?:\w+\s+)?model\b(?!\s*\.)", re.IGNORECASE),
    "enumeration member": re.compile(r"\b(?:an?|any|every|each)\s+(?:enumeration|enum)\s+member\b", re.IGNORECASE),
    "mapping": re.compile(r"\b(?:a|any|every|each)\s+(?:mapping|dictionary)\b", re.IGNORECASE),
}
# The same kinds read loosely: a clause that names the kind in any form beside
# a reachable type gives it its reading ("a value of the imported Mapping").
KIND_WORDS: dict[str, re.Pattern[str]] = {
    "model": re.compile(r"\bmodels?\b", re.IGNORECASE),
    "enumeration member": re.compile(r"\benum(?:eration)?s?\b", re.IGNORECASE),
    "mapping": re.compile(r"\b(?:mappings?|dictionar(?:y|ies))\b", re.IGNORECASE),
}
_OBJECT_PARAM_RE = re.compile(r"(?:^|[(,])\s*(?P<name>[A-Za-z_]\w*)\s*:\s*(?P<ann>[^,()]*\bobject\b[^,()]*)")
_IMPORT_RE = re.compile(r"^\s*from\s+[\w.]+\s+import\s+(?P<names>.+)$|^\s*import\s+(?P<mods>.+)$")
_TYPE_WORD_RE = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")
# An exception a clause raises is what the kind is refused with, never what it
# is known by.
_EXCEPTION_RE = re.compile(r"(?:Error|Exception)$")
# Capitalised words of prose that name no type.
_NOT_TYPES = frozenset({"MUST", "SHOULD", "MAY", "NOT", "JSON", "UTF", "None", "True", "False"})


def _object_params(signature: Any) -> list[str]:
    if not isinstance(signature, str):
        return []
    head = signature.split("->", 1)[0]
    return [m.group("name") for m in _OBJECT_PARAM_RE.finditer(head) if m.group("name") != "self"]


def _bound_names(statements: Any) -> set[str]:
    names: set[str] = set()
    for statement in statements if isinstance(statements, list) else []:
        match = _IMPORT_RE.match(statement) if isinstance(statement, str) else None
        if not match:
            continue
        for part in (match.group("names") or match.group("mods") or "").split(","):
            words = part.strip().strip("()").split()
            if words:
                names.add(words[-1].split(".")[-1])
    return names


def module_type_reach(spec: dict[str, Any], module: str) -> set[str]:
    """Every type name the code of ``module`` may name: its contracts' types,
    its declared internal imports and the names its module-scoped import
    lines bind."""
    imports = spec.get("imports") if isinstance(spec.get("imports"), dict) else {}
    reach: set[str] = set()
    for key in ("stdlib_by_module", "third_party_by_module"):
        table = imports.get(key)
        reach |= _bound_names(table.get(module) if isinstance(table, dict) else None)
    internal = imports.get("module_internal")
    for symbols in (internal.get(module) or {}).values() if isinstance(internal, dict) else []:
        reach |= {s for s in symbols if isinstance(s, str)}
    functions = spec.get("module_functions", {}).get(module, [])
    contracts = spec.get("contracts", {})
    for name in functions if isinstance(functions, list) else []:
        if isinstance(name, str) and name[:1].isupper():
            reach.add(name)
        signature = contracts.get(name)
        if isinstance(signature, str):
            reach |= set(_TYPE_WORD_RE.findall(signature))
    return reach


def _l7(notes: list[dict[str, Any]], module: str, spec: dict[str, Any]) -> list[dict[str, Any]]:
    """A kind of an ``object`` parameter given its own branch without the
    type it is known by, or with a type the module cannot name.

    The notes of one callable are read together: a kind one note knows by a
    reachable type (the behaviour) may be named bare by another (the refusal
    of what is none of those kinds). Each untyped kind is reported once, on
    the first note that names it."""
    contracts = spec.get("contracts", {})
    reach: set[str] | None = None
    by_scope: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for note in notes:
        if _object_params(contracts.get(note.get("scope"))):
            by_scope[note["scope"]].append(note)
    out = []
    for scope, scope_notes in by_scope.items():
        if reach is None:
            reach = module_type_reach(spec, module)
        params = _object_params(contracts.get(scope))
        typed: set[str] = set()
        first: dict[str, tuple[dict[str, Any], str, list[str]]] = {}
        for note in scope_notes:
            for clause in CLAUSE_RE.split(note["text"]):
                named = {n for n in _TYPE_WORD_RE.findall(clause) if not _EXCEPTION_RE.search(n)}
                for kind, pattern in TYPED_KINDS.items():
                    if named & reach and KIND_WORDS[kind].search(clause):
                        typed.add(kind)
                    elif pattern.search(clause) and kind not in first:
                        outside = sorted(n for n in named - reach if n not in _NOT_TYPES)
                        first[kind] = (note, clause.strip(), outside)
        for kind, (note, clause, outside) in sorted(first.items()):
            if kind in typed:
                continue
            out.append(_finding(
                "L7", "kind_without_type", "block", note, module,
                f"the notes of {scope} give {kind!r} of the object-typed {', '.join(params)} its own branch "
                + (f"but name no type the module reaches ({', '.join(outside)}: not imported by {module}); "
                   if outside else "but name no type it is known by; ")
                + "name the type in the clause that gives the kind its reading and declare its import "
                "for the module (imports.module_internal, stdlib_by_module or third_party_by_module; "
                "SPEC_STANDARD §7, §12).",
                kind=kind, parameters=params, clause=clause[:240],
            ))
    return out


# L8 (owner decision 2026-12-27, Registry read_import_mapping). A signature that
# takes an enumeration and optional inputs admits every combination of them. When
# the notes say which member needs which input, the closed list of the accepted
# inputs is a form, and a form lives in `models` (SPEC_STANDARD §15.2, check 0):
# one model per kind of input under a discriminated_union (§5). Left in the
# notes, the generator meets a None the types allow and guesses what it means.
# The signature alone does not tell: most optional parameters beside an
# enumeration do not depend on it. The sign is a clause that names a member of
# the parameter's own enumeration beside the optional parameter, and it only
# raises the question: the judge answers it.
def _enum_and_optional(signature: Any, enums: dict[str, tuple[str, ...]]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """(parameter -> its enumeration, optional parameter -> its types) of a contract."""
    if not isinstance(signature, str):
        return {}, {}
    try:
        arguments = ast.parse(f"def _contract{signature.strip()}: ...").body[0].args
    except SyntaxError:
        return {}, {}
    selectors: dict[str, str] = {}
    optional: dict[str, list[str]] = {}
    for argument in (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs):
        if argument.annotation is None:
            continue
        parts = [part.strip() for part in ast.unparse(argument.annotation).split("|")]
        kinds = [part for part in parts if part != "None"]
        if len(kinds) == 1 and kinds[0] in enums:
            selectors[argument.arg] = kinds[0]
        elif "None" in parts:
            optional[argument.arg] = kinds
    return selectors, optional


def _l8(notes: list[dict[str, Any]], module: str, spec: dict[str, Any], index: SpecIndex) -> list[dict[str, Any]]:
    """An optional parameter whose use the notes tie to a member of an enumeration
    parameter. One question per callable and enumeration, on the first note that
    ties one, with every clause that does: the notes of a callable are read together."""
    contracts = spec.get("contracts", {})
    surfaces: dict[Any, tuple[dict[str, str], dict[str, list[str]]]] = {}
    interfaces = {name for name, model in (spec.get("models") or {}).items()
                  if isinstance(model, dict) and model.get("kind") == "interface"}
    tied: dict[tuple[str, str], dict[str, Any]] = {}
    for note in notes:
        scope = note.get("scope")
        if scope not in surfaces:
            surfaces[scope] = _enum_and_optional(contracts.get(scope), index.enums)
        selectors, optional = surfaces[scope]
        if not selectors or not optional:
            continue
        for clause in CLAUSE_RE.split(note["text"]):
            for enum in sorted(set(selectors.values()) & addressed_models(clause)):
                members = [name for name in index.member_names.get(enum, {}).values()
                           if re.search(rf"(?<![\w.]){re.escape(name)}\s+member of\s*=\s*models\.{enum}\b", clause)]
                names = [name for name in optional if re.search(rf"(?<![\w.]){re.escape(name)}(?!\w)", clause)]
                if not members or not names:
                    continue
                row = tied.setdefault((scope, enum), {"note": note, "names": set(), "members": set(), "clauses": []})
                row["names"].update(names)
                row["members"].update(members)
                row["clauses"].append(clause.strip())
    out = []
    for (scope, enum), row in tied.items():
        inputs = [name for name in surfaces[scope][1] if name in row["names"]]
        members = [name for name in index.member_names[enum].values() if name in row["members"]]
        clauses = list(dict.fromkeys(row["clauses"]))
        ports = [name for name in inputs if interfaces & set(surfaces[scope][1][name])]
        out.append(_finding(
            "L8", "input_depends_on_member", "block", row["note"], module,
            f"the notes of {scope} tie the optional {', '.join(inputs)} to the {', '.join(members)} member of "
            f"= models.{enum}, while its signature admits every combination. If a member needs an input the others "
            "do not, the accepted inputs are a form (SPEC_STANDARD §15.2, check 0): one model per kind of input under "
            "a discriminated_union (§5), made in State 6. Clauses: " + " | ".join(clauses),
            signal="input_by_member", value=", ".join(inputs), items=inputs, enum=enum, members=members,
            clauses=clauses, **({"ports": ports} if ports else {}),
            evidence_sha=hashlib.sha256("\n".join(clauses).encode("utf-8")).hexdigest(),
            edit="structure request, value_kind input_form, route state6  # if a member needs an input of its own",
        ))
    return out


def _sentences(text: str) -> list[str]:
    return re.split(r"(?<=[.;])\s+", text)


def _words(text: str) -> str:
    return " ".join(w.lower() for w in _WORD_RE.findall(text))


def _sentence_with(text: str, gram: tuple[str, ...]) -> str | None:
    words = " ".join(gram)
    return next((sentence for sentence in _sentences(text) if words in _words(sentence)), None)


def _l5(by_module: dict[str, list[dict[str, Any]]], index: SpecIndex) -> list[dict[str, Any]]:
    """M-D1: a ≥10-word span shared by notes of different modules (report,
    on both notes). M-D2: in a sentence the copies share, a list differs from
    its counterpart — the list at the same position of the other copy (block,
    on both notes)."""
    grams: dict[tuple[str, ...], list[tuple[str, dict[str, Any]]]] = defaultdict(list)
    for module, notes in by_module.items():
        for note in notes:
            words = [w.lower() for w in _WORD_RE.findall(note["text"])]
            seen = set()
            for i in range(len(words) - SHARED_SPAN_WORDS + 1):
                gram = tuple(words[i:i + SHARED_SPAN_WORDS])
                if gram not in seen:
                    seen.add(gram)
                    grams[gram].append((module, note))
    pairs: dict[tuple[int, int], dict[str, Any]] = {}
    for gram, holders in grams.items():
        for i, (module_a, note_a) in enumerate(holders):
            for module_b, note_b in holders[i + 1:]:
                if module_a == module_b:
                    continue
                key = tuple(sorted((id(note_a), id(note_b))))
                pair = pairs.setdefault(key, {"a": (module_a, note_a), "b": (module_b, note_b), "grams": []})
                pair["grams"].append(gram)
    names = index.names()
    out = []
    for pair in pairs.values():
        (module_a, note_a), (module_b, note_b) = pair["a"], pair["b"]
        sides = (((module_a, note_a), (module_b, note_b)), ((module_b, note_b), (module_a, note_a)))
        for (module, note), (other_module, other_note) in sides:
            other = f"{other_note.get('path')}:{other_note.get('line')} ({other_module})"
            out.append(_finding(
                "L5", "shared_prose", "report", note, module,
                f"shares a {SHARED_SPAN_WORDS}-word span with {other}; name the other module's function "
                "instead of restating its rule (M-D4).",
                span=" ".join(pair["grams"][0]), other=other,
            ))
        compared = set()
        diverged: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
        for gram in pair["grams"]:
            sentence_a, sentence_b = _sentence_with(note_a["text"], gram), _sentence_with(note_b["text"], gram)
            if sentence_a is None or sentence_b is None or (sentence_a, sentence_b) in compared:
                continue
            compared.add((sentence_a, sentence_b))
            lists_a = [s.items for s in detect(sentence_a, names=names) if s.kind == "list"]
            lists_b = [s.items for s in detect(sentence_b, names=names) if s.kind == "list"]
            for items_a, items_b in zip(lists_a, lists_b):
                common = set(items_a) & set(items_b)
                if items_a != items_b and len(common) * 2 >= len(set(items_a) | set(items_b)):
                    diverged.append((items_a, items_b))
        for items_a, items_b in diverged:
            for (module, note), (other_module, other_note), mine, theirs in (
                ((module_a, note_a), (module_b, note_b), items_a, items_b),
                ((module_b, note_b), (module_a, note_a), items_b, items_a),
            ):
                other = f"{other_note.get('path')}:{other_note.get('line')} ({other_module})"
                out.append(_finding(
                    "L5", "diverged_copies", "block", note, module,
                    f"a list of this note and its copy in {other} share a span and differ (M-D2).",
                    items=list(mine), other_items=list(theirs), other=other,
                ))
    return out


def lint(notes: list[dict[str, Any]], spec: dict[str, Any]) -> dict[str, Any]:
    """Lint ``notes`` (records with ``path``, ``line``, ``scope``, ``class``,
    ``text``) against the declared surface of ``spec``."""
    index = SpecIndex.build(spec)
    by_module, unbound = binding.bind(notes, spec)
    findings: list[dict[str, Any]] = []
    for note in unbound:
        findings.append(_finding("M6", "note_unbound", "block", note, None,
                                 f"scope {note['scope']!r} belongs to no module (DC-F2)."))
    for module, module_notes in sorted(by_module.items()):
        for note in module_notes:
            findings.extend(_l2_l3(note, module, index))
            findings.extend(_l4(note, module, index))
            findings.extend(_l6(note, module, index))
        findings.extend(_l7(module_notes, module, spec))
        findings.extend(_l8(module_notes, module, spec, index))
    findings.extend(_l5(by_module, index))
    modules: dict[str, dict[str, int]] = {}
    for module, module_notes in by_module.items():
        own = [f for f in findings if f["module"] == module]
        modules[module] = {
            "notes": len(module_notes),
            "blocks": sum(f["severity"] == "block" for f in own),
            "reports": sum(f["severity"] == "report" for f in own),
        }
    by_rule: dict[str, int] = defaultdict(int)
    for f in findings:
        by_rule[f"{f['rule']}:{f['code']}"] += 1
    return {
        "schema_version": REPORT_SCHEMA,
        "summary": {
            "notes": len(notes),
            "modules": len(by_module),
            "blocks": sum(f["severity"] == "block" for f in findings),
            "reports": sum(f["severity"] == "report" for f in findings),
            "by_rule": dict(sorted(by_rule.items())),
        },
        "modules": dict(sorted(modules.items())),
        "findings": findings,
    }


def lint_project(project: Path, *, judged: bool = True) -> dict[str, Any]:
    """Lint every `80_notes*.md` of a case (decision Q12) against the
    in-memory projection of its authored sources (decision Q1); with
    ``judged`` each suspect settled by its judgement (notes_authoring.judge)."""
    from notes_workbench import language
    from spec_projection_workbench import projected_spec

    report = lint(language.authored_notes(project), projected_spec(project))
    return judge.apply(report, judge.load(project)) if judged else report
