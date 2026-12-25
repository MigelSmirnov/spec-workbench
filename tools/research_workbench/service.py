"""Read a state of a case against the decision map and the owner's sources, before its question round.

A question round finds what a written text leaves open. It cannot tell a statement the owner decided from one the
author made up, because it does not read the owner's sources, and it finds a missing decision only after the text
exists. The research reads the state's documents with the sources the case declares (``research_sources.json``) and
the items the state must answer (``skills/spec-authoring/decision_map.json``), and reports four classes of statement
and the questions that are the owner's. It changes no document of a state and closes nothing: it is evidence for the
author, kept in ``research/state<N>/``.

Every quotation the model gives is looked up in the texts it was given. One that is not there verbatim is kept and
marked ``verified: false``: the author reads it as a guess.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from questions_workbench import documents as question_documents

SCHEMA = "spec_workbench_research.v1"
STATUS_SCHEMA = "spec_workbench_research_status.v1"
SOURCES_SCHEMA = "spec_workbench_research_sources.v1"
SOURCES_FILE = "research_sources.json"
MAP = Path(__file__).resolve().parents[2] / "skills/spec-authoring/decision_map.json"
STATES = (0, 1, 2)
AUTHORITIES = {
    "owner": "a decision of the owner; everything it states binds",
    "marked": "binds only where its note says so; the rest of it is not a decision",
    "reference": "never binds: background the owner's decisions may rest on",
}
CLASSES = {
    "invented": "the state's text states a fact, status, actor or meaning for which no binding source decides",
    "contradicts": "the state's text disagrees with a binding source",
    "later_state": "the sentence is not this state's to decide: the map sends it to a later state",
    "missing": "a binding source decides something this state must carry, and the state's text does not carry it",
}
QUOTED = {"invented": ("statement",), "contradicts": ("statement", "source"), "later_state": ("statement",),
          "missing": ("source",)}


class ResearchError(ValueError):
    pass


def load_map(path: Path = MAP) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _repository(case: Path) -> Path:
    proc = subprocess.run(["git", "-C", str(case), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return Path(proc.stdout.strip()).resolve() if proc.returncode == 0 and proc.stdout.strip() else case.resolve()


def declaration(case: Path) -> dict[str, Any] | None:
    """The sources the case declares, each with its text; ``None`` when the case declares none."""
    path = case / SOURCES_FILE
    if not path.is_file():
        return None
    try:
        declared = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ResearchError(f"{SOURCES_FILE} is not JSON: {error}") from error
    if not isinstance(declared, dict) or declared.get("schema_version") != SOURCES_SCHEMA:
        raise ResearchError(f"{SOURCES_FILE} must carry schema_version {SOURCES_SCHEMA}")
    entries = declared.get("sources")
    if not isinstance(entries, list) or not entries:
        raise ResearchError(f"{SOURCES_FILE} names no source")
    repository, sources, names = _repository(case), [], set()
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("authority") not in AUTHORITIES:
            raise ResearchError(f"a source has a path and an authority of: {', '.join(AUTHORITIES)}")
        if entry["authority"] == "marked" and not str(entry.get("note") or "").strip():
            raise ResearchError(f"{entry.get('path')}: a marked source says in its note what in it binds")
        target = (case / str(entry.get("path") or "")).resolve()
        if not target.is_file() or repository not in target.parents:
            raise ResearchError(f"{entry.get('path')}: a source is a file of this repository")
        if target.name in names:
            raise ResearchError(f"{target.name}: two sources of one file name cannot be told apart in a quotation")
        names.add(target.name)
        sources.append({"path": str(entry["path"]), "name": target.name, "authority": entry["authority"],
                        "note": str(entry.get("note") or ""), "text": target.read_text(encoding="utf-8")})
    return {"owner_language": str(declared.get("owner_language") or "English"), "sources": sources}


def _digest(texts: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(sorted(texts.items()), ensure_ascii=False).encode("utf-8")).hexdigest()


def _state_texts(case: Path, state: int) -> dict[str, str]:
    return {path.name: path.read_text(encoding="utf-8")
            for _, path in question_documents.design_documents(case, state)}


def _records(case: Path, state: int) -> list[Path]:
    return sorted((case / "research" / f"state{state}").glob("research-*.json"))


def latest(case: Path, state: int) -> dict[str, Any] | None:
    records = _records(case, state)
    return json.loads(records[-1].read_text(encoding="utf-8")) if records else None


def status(case: Path, state: int) -> dict[str, Any]:
    """Whether the state was researched. A case that declares no sources owes none.

    ``ready`` is false only while a declared research was never run, or the declaration cannot be read. A text or a
    source changed since the last research is reported and owes nothing: a second research is the author's choice.
    """
    report: dict[str, Any] = {"schema_version": STATUS_SCHEMA, "project_root": case.resolve().name, "state": state,
                              "declared": False, "researched": False, "ready": True, "research": None,
                              "text_changed": False, "sources_changed": False, "summary": {}, "findings": []}
    try:
        declared = declaration(case)
    except ResearchError as error:
        report.update(declared=True, ready=False, findings=[{
            "code": "RESEARCH-SOURCES-INVALID", "severity": "block", "message": str(error), "path": SOURCES_FILE}])
        return report
    if declared is None:
        return report
    record = latest(case, state)
    report.update(declared=True, researched=record is not None, ready=record is not None)
    if record is None:
        return report
    texts = _state_texts(case, state)
    report.update(
        research=_records(case, state)[-1].name,
        text_changed=record["digests"]["texts"] != _digest(texts),
        sources_changed=record["digests"]["sources"] != _digest({s["name"]: s["text"] for s in declared["sources"]}),
        summary={**{name: sum(1 for item in record["findings"] if item["class"] == name) for name in CLASSES},
                 "unverified": sum(1 for item in record["findings"] if not item["verified"]),
                 "owner_questions": len(record["owner_questions"])})
    return report


def owed(case: Path, state: int) -> bool:
    """A declared research that was never run, for a state that has a document."""
    report = status(case, state)
    return report["declared"] and not report["ready"] and not report["findings"] \
        and any(found == state for found, _ in question_documents.design_documents(case, state))


def _map_text(decision_map: dict[str, Any], state: int) -> str:
    entry = decision_map["states"][str(state)]
    lines = [f"# What State {state} ({entry['title']}) must answer, per {entry['per']}", "",
             f"State {state} owns: {entry['owns']}.", "", decision_map["carry_rule"], ""]
    lines += [f"- {item['id']} {item['question']}" for item in entry["items"]]
    lines += ["", f"## Not State {state}'s to decide"]
    lines += [f"- {item['what']} -> State {item['state']}" for item in entry["must_not_contain"]]
    lines += ["", "## Boundary cases", decision_map["tie_rule"]["rule"], ""]
    lines += [f"- {item['case']}: {item['owner']}" for item in decision_map["boundary_cases"]]
    return "\n".join(lines) + "\n"


def instruction(state: int, owner_language: str) -> str:
    classes = "\n".join(f"- {name}: {meaning}" for name, meaning in CLASSES.items())
    return f"""You research State {state} of a specification before its review. You do not review style and you
design nothing. You compare three things: what the state must answer (map.md), what the state's documents say
(states/), and what the owner decided (sources/).

Authority. A source binds only as the list of sources says. A statement that appears only in the state's documents,
in a part of a source that does not bind, or in the behaviour of an existing implementation, is not a decision of the
owner. Do not treat a plausible statement as decided.

What is the author's. A state owns its design decisions, and map.md names them: for a model, whether it is a value
or an entity, that the product mints its identifier and when, how concepts are split into models, what a model is
called. No source of the owner decides those and none has to. Never report them as invented and never ask the owner
about them. "Invented" is a fact of the business: something the owner or a client would see, store, be allowed or
be refused - a stored fact, a status, a number, a list of kinds, who may do something - that no binding source
decides.

Go through the state's documents unit by unit (a model, a decision, an action row) with the items of map.md, and
report only statements of these classes; pass over what a binding source plainly decides:
{classes}

Then list every question that needs the owner's decision: an invented statement that matters and cannot simply be
deleted, and anything map.md requires that no binding source decides. The owner is not a programmer. Write each
question in {owner_language}, on one concrete situation of the owner's daily work, with two or three answers and for
each answer one sentence on what the owner will see. No terms of the method: no "entity", "model", "identity",
"status vocabulary". Ask only what the owner would see or decide in the work itself; how the program tells two
records apart, numbers them or keeps them is never a question for the owner. Give the smallest set that unblocks the state; if deleting an invented statement removes the
question, mark the finding removable and do not ask.

Quotations are verbatim, copied from the files: "statement" from a document under states/, "source" from a file under
sources/. A finding of class missing has an empty statement; one of class invented or later_state may have an empty
source. Do not paraphrase inside a quotation and do not join two passages into one.

Reply with one JSON object and nothing else:
{{"findings": [{{"class": "invented|contradicts|later_state|missing", "unit": "the heading of the unit",
  "item": "the id of the map item", "statement": "", "source": "", "source_file": "", "later_state": null,
  "removable": false, "note": "one or two sentences: what is wrong and what the nearest source says"}}],
 "owner_questions": [{{"needed_by_state": {state}, "situation": "", "options": [{{"answer": "", "sees": ""}}],
  "why": "which finding or map item it settles"}}]}}"""


def _squeeze(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _parse(answer: str) -> dict[str, Any]:
    body = answer.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", body, re.S)
    try:
        parsed = json.loads(fenced.group(1) if fenced else body)
    except ValueError as error:
        raise ResearchError(f"the model's answer is not JSON: {error}") from error
    if not isinstance(parsed, dict) or not isinstance(parsed.get("findings"), list) \
            or not isinstance(parsed.get("owner_questions"), list):
        raise ResearchError("the model's answer has no findings and owner_questions lists")
    return parsed


def _checked(parsed: dict[str, Any], texts: dict[str, str], sources: list[dict[str, Any]]) -> dict[str, Any]:
    """The answer in its recorded shape, each quotation looked up in the texts the model was given."""
    stated = _squeeze(" ".join(texts.values()))
    decided = {source["name"]: _squeeze(source["text"]) for source in sources}
    findings = []
    for raw in parsed["findings"]:
        if not isinstance(raw, dict) or raw.get("class") not in CLASSES:
            raise ResearchError(f"a finding has a class of: {', '.join(CLASSES)}")
        item = {"class": raw["class"], "unit": str(raw.get("unit") or ""), "item": str(raw.get("item") or ""),
                "statement": str(raw.get("statement") or ""), "source": str(raw.get("source") or ""),
                "source_file": Path(str(raw.get("source_file") or "")).name,
                "later_state": raw.get("later_state") if isinstance(raw.get("later_state"), int) else None,
                "removable": bool(raw.get("removable")), "note": str(raw.get("note") or "")}
        failures = []
        if "statement" in QUOTED[item["class"]] or item["statement"]:
            if not item["statement"] or _squeeze(item["statement"]) not in stated:
                failures.append("the statement is not found verbatim in the state's documents")
        if "source" in QUOTED[item["class"]] or item["source"]:
            where = [decided[item["source_file"]]] if item["source_file"] in decided else list(decided.values())
            if not item["source"] or not any(_squeeze(item["source"]) in text for text in where):
                failures.append("the source passage is not found verbatim in the sources")
        findings.append({**item, "verified": not failures, "failure": "; ".join(failures)})
    questions = []
    for raw in parsed["owner_questions"]:
        options = [{"answer": str(option.get("answer") or ""), "sees": str(option.get("sees") or "")}
                   for option in (raw.get("options") or []) if isinstance(option, dict)] if isinstance(raw, dict) else []
        if not isinstance(raw, dict) or not str(raw.get("situation") or "").strip() or len(options) < 2:
            raise ResearchError("an owner question has a situation and at least two answers")
        questions.append({"needed_by_state": raw.get("needed_by_state") if isinstance(raw.get("needed_by_state"), int)
                          else None, "situation": str(raw["situation"]), "options": options,
                          "why": str(raw.get("why") or "")})
    return {"findings": findings, "owner_questions": questions}


def render(record: dict[str, Any]) -> str:
    lines = [f"# Research of State {record['state']} — {record['research']}", "",
             f"Asked: {record['provider']}. Evidence for the author; it decides nothing and closes nothing.", ""]
    for name, meaning in CLASSES.items():
        found = [item for item in record["findings"] if item["class"] == name]
        if not found:
            continue
        lines += [f"## {name} — {meaning}", ""]
        for item in found:
            mark = "" if item["verified"] else f" **(not verified: {item['failure']})**"
            lines.append(f"- **{item['unit']}** ({item['item']}){mark}: {item['note']}"
                         + (" Removable." if item["removable"] else "")
                         + (f" Belongs to State {item['later_state']}." if item["later_state"] is not None else ""))
            if item["statement"]:
                lines.append(f"  - text: “{_squeeze(item['statement'])}”")
            if item["source"]:
                lines.append(f"  - source ({item['source_file'] or 'unnamed'}): “{_squeeze(item['source'])}”")
        lines.append("")
    if record["owner_questions"]:
        lines += ["## Questions for the owner", ""]
        for number, question in enumerate(record["owner_questions"], 1):
            state = question["needed_by_state"]
            lines.append(f"{number}. {question['situation']}" + (f" (State {state})" if state is not None else ""))
            lines += [f"   - {option['answer']} — {option['sees']}" for option in question["options"]]
        lines.append("")
    return "\n".join(lines)


def run(case: Path, state: int, provider: Any) -> dict[str, Any]:
    """Ask the model once and keep its checked answer as the next research of the state."""
    if state not in STATES:
        raise ResearchError(f"the decision map covers States {', '.join(map(str, STATES))}")
    declared = declaration(case)
    if declared is None:
        raise ResearchError(f"{case.name} declares no sources: write {SOURCES_FILE} (skills/spec-authoring/RESEARCH.md)")
    texts = _state_texts(case, state)
    if not any(found == state for found, _ in question_documents.design_documents(case, state)):
        raise ResearchError(f"{case.name} has no State {state} document to research")
    sources = declared["sources"]
    files = {"map.md": _map_text(load_map(), state),
             **{f"states/{name}": text for name, text in texts.items()},
             **{f"sources/{source['name']}": source["text"] for source in sources}}
    listing = "\n".join(f"- sources/{source['name']}: {AUTHORITIES[source['authority']]}"
                        + (f". {source['note']}" if source["note"] else "") for source in sources)
    text = (f"The state under research is State {state}; its documents are "
            f"{', '.join('states/' + name for name in texts)} (earlier states are given as context).\n"
            f"The sources and their authority:\n{listing}\n")
    prompt = instruction(state, declared["owner_language"])
    if hasattr(provider, "complete_with_files"):
        answer, usage = provider.complete_with_files(prompt, text, files)
    else:
        whole = text + "".join(f"\n=== FILE {name} ===\n{body}" for name, body in files.items())
        answer, usage = provider.complete(prompt, whole)
    checked = _checked(_parse(answer), texts, sources)
    directory = case / "research" / f"state{state}"
    directory.mkdir(parents=True, exist_ok=True)
    name = f"research-{len(_records(case, state)) + 1:02d}"
    record = {"schema_version": SCHEMA, "state": state, "research": name, "provider": provider.name, "usage": usage,
              "documents": sorted(texts), "sources": [{key: source[key] for key in ("path", "authority", "note")}
                                                      for source in sources],
              "digests": {"texts": _digest(texts),
                          "sources": _digest({source["name"]: source["text"] for source in sources})},
              **checked}
    (directory / f"{name}.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (directory / f"{name}.md").write_text(render(record), encoding="utf-8")
    return {"state": state, "research": name,
            **{key: sum(1 for item in checked["findings"] if item["class"] == key) for key in CLASSES},
            "unverified": sum(1 for item in checked["findings"] if not item["verified"]),
            "owner_questions": len(checked["owner_questions"])}
