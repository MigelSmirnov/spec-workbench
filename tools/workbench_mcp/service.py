"""Read-only service behind the Spec Workbench MCP gateway.

One named mechanism: answer "where did this specification line come from, and
what does the workbench already know about it" for one logical project.

The factory MCP diagnoses an accepted spec and computes which ops instrument
may patch it. This service answers the question underneath: which accepted
design decision owns the touched name, whether a reported gap is an instance
of a known closure class, and whether a finding was already waived with a
reason. An agent that sees an accepted decision behind a spec address stops
patching design intent as if it were a bug.

Every project-scoped answer is computed on a temporary read-only worktree of
the project's canonical ref (authoring_pipeline.materialized_project), never
on someone's working checkout. Pure case-level functions take a materialized
``case_root`` so they stay testable against the checked-in example cases.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import authoring_pipeline
import design_closure_gaps
import design_index
import design_stage6_contracts
import project_navigation
from notes_workbench import language

SCHEMA_PREFIX = "spec_workbench_mcp"
FACTORY_TARGET_FILE = "90_factory_target.json"
CONTRACT_PLAN_FILE = "60_contract_plan.json"
CONTRACT_CATALOG_FILE = "60_contracts.json"
TRACE_FILE = "30_trace.json"
WAIVERS_FILE = "closure_gap_waivers.json"
ASSEMBLED_SPEC_FILE = "global_spec.json"

MAX_MENTIONED_ITEMS = 12
MAX_SECTION_LINES = 40
MAX_NOTES = 20


FACTORY_ROOT_ENV = "SPEC_WORKBENCH_FACTORY_ROOT"


def _git_out(path: Path, *args: str) -> str | None:
    proc = subprocess.run(["git", "-C", str(path), *args], text=True, capture_output=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


def adopt_session_factory_root(environ: dict[str, str] | None = None, cwd: Path | None = None) -> str:
    """Point the workbench's Factory lookups at the checkout the session works in.

    Every tool that reads the Factory (decision witnesses, emitter catalog,
    imports, address resolution) honours SPEC_WORKBENCH_FACTORY_ROOT, else a
    sibling `code_factory`. The gateway answers on temporary worktrees, where no
    sibling exists, so the variable used to be pinned in the MCP registration —
    and a pin set for one task outlived it: on 2026-12-08 it still named the
    Registry worktree, and workbench_state reported 19 witness checks as
    undefined that the kernel's line in `code_factory` defines.

    Claude Code starts a stdio server in the session's working directory. When
    the variable is unset and that directory lies in a Factory checkout (a git
    top level holding factory_control/), the variable is set to it for this
    process and every tool it runs. An explicit variable still wins; a session
    outside the Factory keeps the tools' own sibling discovery. Returns the
    source: "env", "session_cwd" or "sibling".
    """
    env = os.environ if environ is None else environ
    if env.get(FACTORY_ROOT_ENV):
        return "env"
    top = _git_out(cwd or Path.cwd(), "rev-parse", "--show-toplevel")
    if top and (Path(top) / "factory_control").is_dir():
        env[FACTORY_ROOT_ENV] = str(Path(top).resolve())
        return "session_cwd"
    return "sibling"


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _read_at_ref(repo_root: Path, ref: str, relpath: str) -> dict[str, Any] | None:
    """Read one JSON blob from a git ref without materializing a worktree."""
    try:
        raw = authoring_pipeline._git(repo_root, "show", f"{ref}:{relpath}")
    except authoring_pipeline.AuthoringPipelineError:
        return None
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


# ---------------------------------------------------------------- projects

def list_cases(repo_root: Path) -> dict[str, Any]:
    """Curated logical projects with their factory targets, from canonical refs."""
    rows = []
    for view in project_navigation.list_projects(repo_root):
        target = _read_at_ref(repo_root, view.resolved_ref, f"{view.path}/{FACTORY_TARGET_FILE}")
        rows.append({
            **project_navigation.as_jsonable(view),
            "factory_project": (target or {}).get("factory_project"),
        })
    return {"schema_version": f"{SCHEMA_PREFIX}_cases.v1", "cases": rows}


def resolve_case_for_factory_project(repo_root: Path, factory_project: str) -> str | None:
    """The workbench case id whose 90_factory_target names this factory project."""
    for row in list_cases(repo_root)["cases"]:
        if row.get("factory_project") == factory_project:
            return row.get("id")
    return None


# ---------------------------------------------------------------- provenance

def _surface_entry(case_root: Path, name: str) -> dict[str, Any] | None:
    plan = _load_json(case_root / CONTRACT_PLAN_FILE) or {}
    catalog = _load_json(case_root / CONTRACT_CATALOG_FILE) or {}
    for entry in plan.get("functions") or []:
        if isinstance(entry, dict) and entry.get("function") == name:
            return {
                "function": name,
                "module": entry.get("module"),
                "visibility": entry.get("visibility"),
                "public_operation": entry.get("public_operation"),
                "purpose": entry.get("purpose"),
                "signature": (catalog.get("contracts") or {}).get(name),
            }
    return None


def _module_of_name(case_root: Path, name: str, surface: dict[str, Any] | None) -> str | None:
    if surface and isinstance(surface.get("module"), str):
        return surface["module"].removeprefix("module:")
    plan = _load_json(case_root / CONTRACT_PLAN_FILE) or {}
    modules = {str(e.get("module") or "").removeprefix("module:")
               for e in plan.get("functions") or [] if isinstance(e, dict)}
    return name if name in modules else None


def _trace_ownership(case_root: Path, module: str | None) -> list[dict[str, Any]]:
    if not module:
        return []
    trace = _load_json(case_root / TRACE_FILE) or {}
    rows = []
    for decision_id, entry in sorted((trace.get("decisions") or {}).items()):
        if not isinstance(entry, dict):
            continue
        owner = entry.get("primary_owner") == f"module:{module}"
        consumer = f"module:{module}" in (entry.get("consumers") or [])
        if owner or consumer:
            rows.append({"decision": decision_id, "role": "owner" if owner else "consumer"})
    return rows


def _section_text(case_root: Path, item: dict[str, Any]) -> list[str]:
    source = item.get("source") or {}
    path = case_root / str(source.get("path") or "")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    start = max(1, int(source.get("start_line") or 1))
    end = min(len(lines), int(source.get("end_line") or start))
    body = lines[start - 1:end]
    if len(body) > MAX_SECTION_LINES:
        body = body[:MAX_SECTION_LINES] + [f"... ({end - start + 1 - MAX_SECTION_LINES} more lines; "
                                           f"design_context {source.get('path')}:{start})"]
    return body


def _waivers_for(case_root: Path, name: str, module: str | None) -> list[dict[str, Any]]:
    payload = _load_json(case_root / WAIVERS_FILE) or {}
    hits = []
    for waiver in payload.get("waivers") or []:
        if not isinstance(waiver, dict):
            continue
        rendered = json.dumps(waiver, ensure_ascii=False)
        if name in rendered or (module and module in rendered):
            hits.append(waiver)
    return hits


def _scoped_notes(case_root: Path, name: str) -> list[str]:
    spec = _load_json(case_root / ASSEMBLED_SPEC_FILE) or {}
    scoped = []
    for note in spec.get("notes") or []:
        text = str(note)
        scope = language.note_scope(text)
        if scope == name or (scope or "").split(".", 1)[0] == name:
            scoped.append(text)
    return scoped[:MAX_NOTES]


NUMBERED_SECTION_RE = re.compile(r"^#{1,6}\s+Decisions?\b", re.IGNORECASE)
NUMBERED_DECISION_RE = re.compile(r"^(\d+)\.\s+\*\*")
HEADING_LINE_RE = re.compile(r"^#{1,6}\s")
MAX_FIELD_DECISIONS = 20


def _numbered_decisions(case_root: Path) -> list[dict[str, Any]]:
    """The numbered decisions a case records under a "Decision(s) ..." heading.

    State 6 and later stages record decisions as a numbered list in
    60_contracts.md ("67. **The store kept before K-18 ...**" under "## Decision
    closed ..."), not as headings, so design_index does not hold them. Without
    them design_provenance answered "no decisions" for names those decisions
    shaped (Cabinet Kernel's ElementKey and decision 67, 2026-12-10).
    """
    found: list[dict[str, Any]] = []
    for path in design_index.iter_markdown(case_root):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        rel = path.relative_to(case_root).as_posix()
        in_section = False
        current: dict[str, Any] | None = None
        for number, line in enumerate(lines, start=1):
            if HEADING_LINE_RE.match(line):
                in_section = bool(NUMBERED_SECTION_RE.match(line))
                current = None
                continue
            match = NUMBERED_DECISION_RE.match(line) if in_section else None
            if match:
                current = {"number": int(match.group(1)), "path": rel, "start_line": number, "lines": []}
                found.append(current)
            if current is not None:
                current["lines"].append(line)
    for decision in found:
        text = "\n".join(decision["lines"]).rstrip()
        decision["lines"] = text.splitlines()
        title = re.search(r"\*\*(.+?)\*\*", text, re.DOTALL)
        decision["title"] = " ".join(title.group(1).split()) if title else ""
        decision["text"] = text
    return found


def _model_fields(case_root: Path, name: str) -> list[str]:
    spec = _load_json(case_root / ASSEMBLED_SPEC_FILE) or {}
    models = spec.get("models") or []
    if isinstance(models, dict):
        model = models.get(name)
    else:
        model = next((m for m in models if isinstance(m, dict) and m.get("name") == name), None)
    fields = (model or {}).get("fields") if isinstance(model, dict) else None
    if isinstance(fields, dict):
        return [str(f) for f in fields]
    return [str(f["name"]) for f in fields or [] if isinstance(f, dict) and f.get("name")]


def _numbered_decision_row(decision: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": f"decision {decision['number']}",
        "kind": "decision",
        "state": None,
        "title": decision["title"],
        "location": f"{decision['path']}:{decision['start_line']}",
    }


def _numbered_decisions_for(case_root: Path, name: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Numbered decisions naming ``name``, and those naming one of its fields.

    A decision about a model's fields shapes the model as much as one naming
    it: decision 67 names `enclosing`, never ElementKey. Field matches need the
    field in backticks (`enclosing` or `ElementKey.enclosing`) and come back
    with the fields that matched, since a common field name (`status`) also
    matches decisions about other models.
    """
    decisions = _numbered_decisions(case_root)
    named_re = re.compile(r"(?<![\w.])" + re.escape(name) + r"(?!\w)")
    named, by_field = [], []
    fields = _model_fields(case_root, name)
    for decision in decisions:
        text = decision["text"]
        if named_re.search(text):
            body = decision["lines"]
            if len(body) > MAX_SECTION_LINES:
                body = body[:MAX_SECTION_LINES] + [f"... ({len(decision['lines']) - MAX_SECTION_LINES} more lines; "
                                                   f"design_context {decision['path']}:{decision['start_line']})"]
            named.append({**_numbered_decision_row(decision), "mentions": len(named_re.findall(text)), "body": body})
            continue
        matched = [f for f in fields if f"`{f}`" in text or f"`{name}.{f}`" in text]
        if matched:
            by_field.append({**_numbered_decision_row(decision), "fields": matched})
    return named[:MAX_MENTIONED_ITEMS], by_field[:MAX_FIELD_DECISIONS]


def provenance(case_root: Path, name: str) -> dict[str, Any]:
    """Everything the design corpus states about one name, decisions first.

    Decisions come back with their authored body so the caller sees the
    rationale and consequence, not just a pointer. A non-empty ``decisions``
    list means the name is design intent with an owner: changing its meaning
    requires engaging those decisions, not only the spec address.
    """
    surface = _surface_entry(case_root, name)
    module = _module_of_name(case_root, name, surface)

    mentions = design_index.find_mentions_in_items(case_root, name)
    items: dict[str, dict[str, Any]] = {}
    order: list[str] = []
    for mention in mentions:
        key = mention.item_key
        if key is None:
            continue
        if key not in items:
            item = design_index.get_item(case_root, key) or {}
            items[key] = {
                "key": key,
                "kind": item.get("kind"),
                "state": item.get("state"),
                "title": mention.item_title,
                "location": f"{mention.path}:{mention.line}",
                "mentions": 0,
            }
            order.append(key)
        items[key]["mentions"] += 1

    decisions = []
    referenced = []
    for key in order[:MAX_MENTIONED_ITEMS]:
        row = items[key]
        if row["kind"] == "decision":
            item = design_index.get_item(case_root, key) or {}
            decisions.append({**row, "body": _section_text(case_root, item)})
        else:
            referenced.append(row)

    for trace_row in _trace_ownership(case_root, module):
        if trace_row["decision"] not in items:
            item = design_index.get_item(case_root, trace_row["decision"]) or {}
            if item:
                decisions.append({
                    "key": trace_row["decision"],
                    "kind": "decision",
                    "state": item.get("state"),
                    "title": item.get("title"),
                    "location": f"{(item.get('source') or {}).get('path')}:{(item.get('source') or {}).get('start_line')}",
                    "mentions": 0,
                    "trace_role": trace_row["role"],
                    "body": _section_text(case_root, item) if trace_row["role"] == "owner" else [],
                })

    numbered, field_decisions = _numbered_decisions_for(case_root, name)
    decisions.extend(numbered)
    waivers = _waivers_for(case_root, name, module)

    return {
        "schema_version": f"{SCHEMA_PREFIX}_provenance.v1",
        "name": name,
        "surface": surface,
        "module": module,
        "decisions": decisions,
        "field_decisions": field_decisions,
        "referenced_in": referenced,
        "waivers": waivers,
        "notes": _scoped_notes(case_root, name),
        "deliberate_design_signals": bool(decisions) or bool(field_decisions) or bool(waivers),
    }


# ---------------------------------------------------------------- diagnostics

def _waived(finding: dict[str, Any], waivers: list[dict[str, Any]]) -> str | None:
    for waiver in waivers:
        keys = {k: v for k, v in waiver.items() if k not in {"reason", "decided"}}
        if keys and all(finding.get(k) == v for k, v in keys.items()) and waiver.get("reason"):
            return str(waiver["reason"])
    return None


def closure(case_root: Path) -> dict[str, Any]:
    """Closure-gap fuses with waiver status, plus State 6 contract warnings.

    A waived finding is a deliberate decision with a recorded reason — treat it
    as design intent, not as a gap to close in passing.
    """
    report = design_closure_gaps.run(case_root)
    payload = _load_json(case_root / WAIVERS_FILE) or {}
    waivers = [w for w in payload.get("waivers") or [] if isinstance(w, dict)]
    findings = []
    for finding in report["findings"]:
        reason = _waived(finding, waivers)
        findings.append({**finding, "waived": reason is not None,
                         **({"waiver_reason": reason} if reason else {})})

    stage6: dict[str, Any] = {}
    try:
        lint = design_stage6_contracts.lint(case_root)
        stage6 = {"summary": lint["summary"],
                  "warnings": [f for f in lint["findings"] if f.get("severity") == "warning"]}
    except design_stage6_contracts.DesignStage6ContractsError as exc:
        stage6 = {"skipped": str(exc)}

    return {
        "schema_version": f"{SCHEMA_PREFIX}_closure.v1",
        "summary": report["summary"],
        "open_findings": [f for f in findings if not f["waived"]],
        "waived_findings": [f for f in findings if f["waived"]],
        "stage6_contracts": stage6,
    }


def notes_language(case_root: Path, scope: str | None = None) -> dict[str, Any]:
    """The notes-language report the factory gate will apply, optionally scoped."""
    report = language.report(case_root)
    if scope:
        report = {
            **report,
            "findings": [f for f in report["findings"]
                         if scope in json.dumps(f, ensure_ascii=False)],
            "filtered_to_scope": scope,
        }
    return report


def design_context(case_root: Path, location: str, radius: int = 6) -> dict[str, Any]:
    """Authored design text around PATH:LINE, with the owning indexed item."""
    context = design_index.context_at(case_root, location, radius=radius)
    return {
        "schema_version": f"{SCHEMA_PREFIX}_context.v1",
        "path": context.path,
        "line": context.line,
        "item_key": context.item_key,
        "item_title": context.item_title,
        "heading_path": list(context.heading_path),
        "lines": list(context.lines),
    }


# ---------------------------------------------------------------- notes writer
#
# The tools a writing agent asks while it writes one module's notes
# (tools/DATA_CLOSURE_WORKBENCH.md §4): M1 is the Factory's resolver, M2 / M4 /
# M6 the declared surface of the in-memory projection, and the draft check the
# same detector and lint the gate will apply; spec_standard and module_slice
# are the rules and the module, read on demand instead of pasted into the task. They read; the environment
# writes notes only after lint (decision Q15).

DRAFT_PATH = "<draft>"


def _surface(case_root: Path) -> dict[str, Any]:
    from spec_projection_workbench import projected_spec

    return projected_spec(case_root)


# The forms the Factory resolver checks (code-factory tools/spec_address.py:
# DATA_ADDRESS_RE, IMPORTED_CONSTANT_RE); anything else it refuses as input.
_NOTE_ADDRESS_FORM_RE = re.compile(
    r"=\s*(?:models|rules|config)\.[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    r"|the imported [A-Za-z_][A-Za-z0-9_]* constant"
)


def resolve_address(case_root: Path, address: str, factory_root: Path | None = None) -> dict[str, Any]:
    """M1: is one address, written as in a note, a legal node — the Factory's verdict."""
    from notes_workbench import factory_addresses

    if not _NOTE_ADDRESS_FORM_RE.fullmatch(address.strip()):
        # the Factory resolver refuses it as input, not as a verdict; say what it checks
        raise ValueError(f"{address!r} is not a data address the resolver checks. It checks "
                         "'= models.X' and 'the imported X constant' (in standard_version 2 also "
                         "'= rules.<backend>.…' and '= config.persistence.…'); a runtime setting "
                         "is named by its field of the settings object and has no address")

    report = factory_addresses.run_resolver(_surface(case_root), [address], factory_root)
    return {
        "schema_version": f"{SCHEMA_PREFIX}_address.v1",
        "standard_version": report.get("standard_version"),
        **report["addresses"][0],
    }


def value_homes(case_root: Path, value: str) -> dict[str, Any]:
    """M2: the declared homes of one literal, and those whose value reaches a
    generated module (the ones a note may name instead of the literal)."""
    from notes_authoring.index import SpecIndex

    index = SpecIndex.build(_surface(case_root))
    return {
        "schema_version": f"{SCHEMA_PREFIX}_value_homes.v1",
        "value": value,
        "homes": index.homes(value),
        "homes_reaching_code": index.homes(value, reaching_code=True),
    }


def absence(case_root: Path, terms: list[str]) -> dict[str, Any]:
    """M4: where each term occurs in models / config / rules / contracts, and
    the sha256 of each namespace, for the `absence` of a structure request."""
    from notes_authoring.index import SpecIndex

    return {"schema_version": f"{SCHEMA_PREFIX}_absence.v1",
            **SpecIndex.build(_surface(case_root)).absence(terms)}


def module_notes(case_root: Path, module: str) -> dict[str, Any]:
    """M6: the callables of one module and its authored notes, to rewrite
    rather than add beside; plus how many notes of the case bind nowhere."""
    from notes_authoring import binding

    spec = _surface(case_root)
    by_module, unbound = binding.bind(language.authored_notes(case_root), spec)
    if module not in by_module:
        raise ValueError(f"unknown module {module!r}; modules: {sorted(by_module)}")
    return {
        "schema_version": f"{SCHEMA_PREFIX}_module_notes.v1",
        "module": module,
        "callables": list((spec.get("module_functions") or {}).get(module) or []),
        "notes": by_module[module],
        "unbound_notes_in_case": len(unbound),
    }


def spec_standard(case_root: Path, section: str | None = None) -> dict[str, Any]:
    """The rules of writing in the standard's own words: without ``section``
    the quick index and the table of contents, with it one section and its
    subsections — the copy of SPEC_STANDARD on the case's ref."""
    from notes_authoring import standard

    # the case ref's repository: the nearest ancestor that carries the standard,
    # whatever depth the case lives at
    repo = next((p for p in case_root.resolve().parents if (p / standard.SKILL / standard.STANDARD).is_file()), None)
    payload = standard.contents(repo) if section is None else standard.section(section, repo)
    return {"schema_version": f"{SCHEMA_PREFIX}_spec_standard.v1", **payload}


def module_slice(case_root: Path, module: str) -> dict[str, Any]:
    """What one module is, for its notes writer: callables and signatures,
    the models they name, what the design says it does, open structure requests."""
    from notes_authoring import brief
    from notes_workbench import service as notes_service

    spec = _surface(case_root)
    if module not in (spec.get("module_functions") or {}):
        raise ValueError(f"unknown module {module!r}; modules: {sorted(spec.get('module_functions') or {})}")
    return brief.build(case_root, module, spec, notes_service.module_slice(case_root, module))


def check_note_draft(case_root: Path, note: str, factory_root: Path | None = None) -> dict[str, Any]:
    """One draft note ``<scope>: [CLASS] text`` through what will judge it:
    the State 7 gate's own checks of one note (``gate.note_findings``; from
    standard_version 3 its address and class checks by the Factory's
    resolver), then lint L2–L5 against the case's other notes, each suspect
    settled by the case's judgements (notes_authoring.judge) — the same
    findings the State 7 gate and admission FA025 block on."""
    from notes_authoring import binding, judge
    from notes_authoring.lint import lint
    from notes_workbench import factory_addresses, gate

    match = gate.NOTE_RE.fullmatch(note.strip())
    if not match or len(note.strip().splitlines()) != 1:
        raise ValueError("a note is one line '<scope>: [NOTE_CLASS] prose'")
    draft = {"path": DRAFT_PATH, "line": 1, "scope": match.group("scope"),
             "class": match.group("class"), "text": match.group("text").strip()}
    context = gate.note_context(case_root)
    findings = gate.note_findings(draft, context)
    if context["factory_judged"]:
        findings += factory_addresses.findings(case_root, [draft], factory_root)
    for item in findings:
        item.setdefault("rule", "gate")
        item["path"] = DRAFT_PATH
    spec = _surface(case_root)
    report = judge.apply(lint(language.authored_notes(case_root) + [draft], spec), judge.load(case_root))
    findings += [f for f in report["findings"] if f["path"] == DRAFT_PATH]
    owners = binding.owners(spec)
    module = owners.get(draft["scope"]) or owners.get(draft["scope"].split(".", 1)[0])
    return {
        "schema_version": f"{SCHEMA_PREFIX}_note_draft.v1",
        "scope": draft["scope"],
        "module": module,
        "clean": not any(f["severity"] == "block" for f in findings),
        "findings": findings,
    }
