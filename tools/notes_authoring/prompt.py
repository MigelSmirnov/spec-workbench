"""The writing agent's task for one module (tools/DATA_CLOSURE_WORKBENCH.md §3).

The task is navigation, not content. It names the module, where the rules
are and which tool answers which question, and the form of the answer. The
rules of writing are SPEC_STANDARD's own text, read with `spec_standard`; the
module, its notes, its design and its data come from the other tools while
the agent writes (decision Q4). What the gate holds against the module now is
named at the end: without it the agent does not know why it was called. Nothing here restates a rule, so nothing here
can drift from the standard.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from notes_authoring import request

RESULT_SCHEMA = "spec_workbench_notes_author_result.v1"


def held_against(findings: list[dict[str, Any]], module: str, owners: dict[str, str]) -> list[dict[str, Any]]:
    """The gate's findings the author of ``module`` answers: certain ones and those judged to be data.

    What is not judged yet is the judge's, and what was judged to be no data is the owner's."""
    def judged_away(item: dict[str, Any]) -> bool:
        judged = item.get("judgement")
        return judged is not None and not (isinstance(judged, dict) and judged.get("verdict") == "data")

    def owner(scope: str) -> str | None:
        return owners.get(scope) or owners.get(scope.split(".", 1)[0])

    return [item for item in findings if item["severity"] == "block" and not judged_away(item)
            and owner(str(item.get("scope"))) == module]


def _held(findings: list[dict[str, Any]]) -> str:
    if not findings:
        return ""
    lines = ["\n# What the gate holds against this module now\n",
             "Your answer settles each of these: by the note, or by a structure request when the thing it needs has no home.\n"]
    for item in findings:
        lines.append(f"- `{item['scope']}` ({item['code']}): {item['message']}")
        if item.get("ports"):
            lines.append(f"  {', '.join(item['ports'])}: a port, which no form can hold; ask to split the callable.")
        if isinstance(item.get("judgement"), dict):
            lines.append(f"  The judge: {item['judgement'].get('reason')}")
    return "\n".join(lines) + "\n"


def build(project: Path, module: str, spec: dict[str, Any], findings: list[dict[str, Any]] | None = None) -> str:
    """The task text for ``module``; ``spec`` is the in-memory projection, ``findings`` what ``held_against`` gave."""
    case = project.name
    version = spec.get("standard_version")
    return f"""You write the State 7 notes of module `{module}` of the Spec Workbench case `{case}`
(standard_version {version}). Notes are the generator's requirements for this module's code:
the generator receives the specification and nothing else.

# Where the rules are

The rules are SPEC_STANDARD, and only SPEC_STANDARD. This task states none. Read the
standard with `spec_standard`: call it without a section for the index and the table
of contents, then read the sections the index sends you to for notes. These are at
least §2 (notes) and §15 (data: what is data, where it lives, how a note names it).
Read any other section you need. When a sentence you are about to write is not
clearly allowed by a section you have read, read further before you write it.

# Route

1. `module_slice(project, module)`: the module's callables and signatures, the
   models those signatures name, what the design says the module does, and its
   open structure requests.
2. `module_notes(project, module)`: the module's current notes. You rewrite them; you
   do not add notes beside them. Keep every requirement they state unless the standard
   forbids how it is stated.
3. `design_provenance(project, name)`, `design_context(project, location)`: the accepted
   decisions behind a name, and the design text around a location. The generator does
   not receive these texts, so a note never points to them.
4. For data: `find_value_homes(project, value)` gives where a literal is declared,
   `resolve_data_address(project, address)` gives the Factory's verdict on one
   address, and `find_absence(project, terms)` gives where terms occur, with the
   namespace digests. When behaviour selects one enum from another, use
   `find_enum_lookup(project, source, target)` before drafting. For unpublished
   changes run `python tools/find_enum_lookup.py CASE SOURCE TARGET` on the working
   case. Choose by the accepted decision when several tables fit. An empty list
   means this projection has no matching single-key table; check the design before
   requesting one. For a match, verify its import and describe the lookup by the
   reported constant and fields (§6.10) without repeating its pairs.
5. `check_note_draft(project, note)`: run it on every note before you hand the note in.
   It runs the State 7 gate's checks of one note and a mechanical lint. It is required
   but it is not the measure. A note it passes must still meet the standard. Never
   reword a sentence only so that the check stops seeing it.

For an enum-to-enum lookup (§15.2, §6.10 v2), request the typed table even if a
string_mapping already holds the pairs. Use value_kind "mapping", identify the
existing symbol and its unsuitable type in homes_considered, and record the
search for the missing typed home with find_absence. In the case checkout the
author can run design_enum_map.py template, preview and apply (see --help).
Keep the blocked note until the source change can be projected.

The same holds for the form of an input (§15.2, check 0). When a note would have to say
which member of an enumeration parameter needs which optional input, the signature lacks
a form: request it with value_kind "input_form" and route "state6", and give as
candidate_values each kind of input with the fields it needs. An input that is a port
(a model of kind interface) cannot be a field of a model, so no form can hold it: then
ask, with the same value_kind, to split the callable into one operation for each kind
of input, and give the inputs of each.

If a requirement of this module needs a value the specification does not hold, you
write no notes for the module. You answer with structure requests instead (form
below), with the `absence` that `find_absence` gave you: one for each thing the module
lacks, all in one answer, since the answer replaces the module's earlier requests.

# Answer

One JSON object and nothing else. Either the notes, each one line
`<scope>: [NOTE_CLASS] prose`:

{{"schema_version": "{RESULT_SCHEMA}", "module": "{module}", "notes": ["<scope>: [CLASS] prose", "..."]}}

or, if a value has no home, the structure requests and no notes:

{{"schema_version": "{RESULT_SCHEMA}", "module": "{module}", "structure_requests": [{{
  "schema_version": "{request.SCHEMA}", "module": "{module}",
  "need": "<what the note must say, one sentence>",
  "value_kind": "{'|'.join(sorted(request.VALUE_KINDS))}",
  "candidate_values": ["<the value as you see it, and from which source>"],
  "sources": [{{"path": "<design file>", "line": 0, "quote": "<the words>"}}],
  "absence": {{"terms": ["..."], "namespaces": {{"models": "<sha256>", "rules": "<sha256>", "config": "<sha256>"}}}},
  "homes_considered": [{{"home": "<address>", "why_not": "..."}}],
  "route": "state6 (the home is clear, make it in State 6) | author (the value is not in the design texts) | owner (the home is ambiguous or a product decision)",
  "blocked_notes": ["<scope>: <class>"]
}}]}}
{_held(findings or [])}"""
