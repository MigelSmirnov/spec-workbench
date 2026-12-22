"""Propagate canonical State 7 notes into an assembled ``global_spec.json``.

The assembled specification may contain notes lowered from modular State 7
sources whose authored shorthand is not reversible. This module therefore owns
only one narrow propagation path: exact inline notes authored in ``80_notes.md``.

Changes are derived from an explicit Git base revision (or injected base text in
tests), then applied to ``global_spec.json[\"notes\"]`` while preserving unrelated
assembled notes. Ambiguous matches fail closed.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from notes_workbench import language
from notes_workbench.note_parser import NOTE_RE


SCHEMA_VERSION = "spec_workbench_notes_propagation.v1"
DEFAULT_SOURCE = "80_notes.md"
DEFAULT_ASSEMBLED = "global_spec.json"
LAST_SYNC = "last-sync"


class NotesPropagationError(ValueError):
    pass


def _finding(code: str, message: str, **fields: Any) -> dict[str, Any]:
    return {"severity": "block", "code": code, "message": message, **fields}


def _canonical_notes(text: str) -> list[str]:
    notes: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        match = NOTE_RE.match(line)
        if not match:
            continue
        notes.append(
            f"{match.group('scope')}: [{match.group('class')}] "
            f"{match.group('text').strip()}"
        )
    duplicates = sorted(note for note, count in Counter(notes).items() if count > 1)
    if duplicates:
        raise NotesPropagationError(
            "80_notes.md contains exact duplicate canonical notes; propagation "
            "requires unique inline note identities: " + ", ".join(duplicates)
        )
    return notes


def _note_key(note: str) -> tuple[str, str] | None:
    match = NOTE_RE.match(note.strip())
    if not match:
        return None
    return match.group("scope"), match.group("class")


def _modal_normalized(note: str) -> tuple[str, str, str] | None:
    match = NOTE_RE.match(note.strip())
    if not match:
        return None
    text = language.POSITIVE_MODAL_RE.sub("", match.group("text"))
    text = re.sub(r"\s+", " ", text).strip().casefold()
    return match.group("scope"), match.group("class"), text


def _notes_hash(notes: list[str]) -> str:
    encoded = json.dumps(notes, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _repo_root(project: Path) -> Path:
    result = subprocess.run(
        ["git", "-C", str(project), "rev-parse", "--show-toplevel"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "not inside a Git worktree"
        raise NotesPropagationError(f"cannot resolve Git repository root: {message}")
    return Path(result.stdout.strip()).resolve()


def last_sync(project: Path) -> str:
    """The last commit that changed the assembled notes: the base every later note edit is compared with.

    ``HEAD`` cannot serve once an edit of 80_notes.md is committed: an added note then has no
    base and a removed one is not seen at all. A commit that touched global_spec.json but left
    its notes as they were, such as a projection, synced nothing.
    """
    root = _repo_root(project)
    relative = (project / DEFAULT_ASSEMBLED).resolve().relative_to(root).as_posix()
    result = subprocess.run(["git", "-C", str(root), "log", "--format=%H", "--", relative],
                            check=False, capture_output=True, text=True)
    commits = result.stdout.split()
    if result.returncode != 0 or not commits:
        raise NotesPropagationError(f"no commit holds {relative}: there is no last sync to compare with")
    notes = _read_base_assembled_notes(project, commits[0])
    for newer, older in zip(commits, commits[1:]):
        before = _read_base_assembled_notes(project, older)
        if before != notes:
            return newer
        notes = before
    return commits[-1]


def _read_base_source(project: Path, base_ref: str) -> str:
    if not base_ref.strip():
        raise NotesPropagationError("base_ref must be non-empty")
    root = _repo_root(project)
    source = (project / DEFAULT_SOURCE).resolve()
    try:
        relative = source.relative_to(root)
    except ValueError as exc:
        raise NotesPropagationError(
            f"{source} is outside Git repository {root}"
        ) from exc
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{base_ref}:{relative.as_posix()}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = result.stderr.strip() or "git show failed"
        raise NotesPropagationError(
            f"cannot read {relative.as_posix()} from {base_ref}: {message}"
        )
    return result.stdout


def _read_base_assembled_notes(project: Path, base_ref: str) -> list[str] | None:
    """Assembled notes at ``base_ref``, or None when the base has no assembled file."""
    root = _repo_root(project)
    relative = (project / DEFAULT_ASSEMBLED).resolve().relative_to(root)
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{base_ref}:{relative.as_posix()}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    try:
        notes = json.loads(result.stdout).get("notes")
    except (json.JSONDecodeError, AttributeError) as exc:
        raise NotesPropagationError(
            f"invalid assembled specification at {base_ref}: {exc}"
        ) from exc
    if not isinstance(notes, list) or not all(isinstance(item, str) for item in notes):
        raise NotesPropagationError(
            f"assembled specification 'notes' at {base_ref} must be a list of strings"
        )
    return notes


def removed_but_assembled(project: Path) -> list[str]:
    """Notes gone from 80_notes.md since the last sync that global_spec.json still holds.

    Only a note the canonical source held at the sync counts: assembled notes of other sources
    are not its to remove. A case with no commit of its own has no earlier source to compare with.
    """
    relative = f"./{DEFAULT_ASSEMBLED}"
    known = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%H", "--", relative],
                           check=False, capture_output=True, text=True)
    if known.returncode != 0 or not known.stdout.strip():
        return []
    base = last_sync(project)
    held = subprocess.run(["git", "-C", str(project), "cat-file", "-e", f"{base}:./{DEFAULT_SOURCE}"],
                          check=False, capture_output=True)
    if held.returncode != 0:  # the canonical source is younger than the last sync
        return []
    current = set(_canonical_notes((project / DEFAULT_SOURCE).read_text(encoding="utf-8")))
    assembled = set(_load_spec(project)["notes"])
    return [note for note in _canonical_notes(_read_base_source(project, base))
            if note not in current and note in assembled]


def _load_spec(project: Path) -> dict[str, Any]:
    path = project / DEFAULT_ASSEMBLED
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise NotesPropagationError(f"assembled specification not found: {path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise NotesPropagationError(f"invalid assembled specification {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise NotesPropagationError("assembled specification must be a JSON object")
    notes = payload.get("notes")
    if not isinstance(notes, list) or not all(isinstance(item, str) for item in notes):
        raise NotesPropagationError("assembled specification 'notes' must be a list of strings")
    return payload


def _dependency_blocks(spec: dict[str, Any], note: str) -> list[dict[str, Any]]:
    probe = {
        "contracts": spec.get("contracts"),
        "notes": [note],
    }
    return [
        item
        for item in language.dependency_bindings(probe)
        if item.get("severity") == "block"
    ]


def _indices(items: list[str], value: str) -> list[int]:
    return [index for index, item in enumerate(items) if item == value]


def _same_key_indices(items: list[str], key: tuple[str, str]) -> list[int]:
    return [
        index
        for index, item in enumerate(items)
        if _note_key(item) == key
    ]


def _insertion_index(assembled: list[str], current: list[str], note: str) -> int:
    position = current.index(note)
    for previous in reversed(current[:position]):
        found = _indices(assembled, previous)
        if len(found) == 1:
            return found[0] + 1
    for following in current[position + 1 :]:
        found = _indices(assembled, following)
        if len(found) == 1:
            return found[0]
    return len(assembled)


def _prepare(
    project: Path,
    *,
    base_ref: str,
    base_text: str | None,
    base_assembled_notes: list[str] | None = None,
    prune_stale: bool = False,
    replace_all: bool = False,
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    if base_ref == LAST_SYNC and base_text is None and not replace_all:
        base_ref = last_sync(project)
    source_path = project / DEFAULT_SOURCE
    try:
        current_text = source_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise NotesPropagationError(f"canonical notes source not found: {source_path}") from exc

    current = _canonical_notes(current_text)
    if replace_all:
        old = list(current)
    else:
        old_text = base_text if base_text is not None else _read_base_source(project, base_ref)
        old = _canonical_notes(old_text)
    old_set = set(old)
    current_set = set(current)

    spec = _load_spec(project)
    before = list(spec["notes"])
    working = list(before)
    operations: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []

    removed = [note for note in old if note not in current_set]
    added = [note for note in current if note not in old_set]
    paired_removed: set[str] = set()

    # Full replacement: 80_notes.md is the complete note source (the State 7
    # gate is handoff-ready, so every callable is covered), and the assembled
    # notes become exactly the canonical notes. Used when a case's notes were
    # rewritten as a whole (a migration onto a new standard), where an
    # incremental diff against a base has no base to diff from.
    if replace_all:
        from notes_workbench import gate as notes_gate

        if not notes_gate.handoff(project).get("ready"):
            raise NotesPropagationError(
                "--replace-all needs a handoff-ready State 7 notes gate: 80_notes.md must be the complete note source"
            )
        for index, note in reversed(list(enumerate(before))):
            if note not in current_set:
                operations.append({"kind": "delete", "reason": "replace_all", "index": index, "old": note})
        for note in current:
            if note not in set(before):
                operations.append({"kind": "insert", "reason": "replace_all", "note": note})
        working = list(current)
        removed, added = [], []
        base_assembled_notes = None

    # A note an earlier, uncommitted propagation wrote is in neither the base
    # nor the current canonical source, so the diff above never removes it.
    # It is recognised against the assembled notes at the same base: added to
    # the assembled file since the base, gone from the canonical source, and
    # under a scope/class the canonical source owns. Without --prune-stale it
    # blocks (the module fails closed); with it, it is deleted.
    if base_assembled_notes is None and base_text is None and not replace_all:
        base_assembled_notes = _read_base_assembled_notes(project, base_ref)
    stale: list[str] = []
    if base_assembled_notes is not None:
        base_assembled = set(base_assembled_notes)
        owned_keys = {_note_key(note) for note in old} | {_note_key(note) for note in current}
        for note in before:
            if (
                note not in base_assembled
                and note not in current_set
                and note not in old_set
                and note not in stale
                and _note_key(note) in owned_keys
            ):
                stale.append(note)
    if stale and not prune_stale:
        for note in stale:
            findings.append(_finding(
                "stale_propagated_note",
                "Assembled note was added after the base revision and is no longer in "
                "the canonical source: an earlier propagation of an uncommitted edit. "
                "Rerun with --prune-stale, or restore global_spec.json from the base "
                "revision, and propagate again.",
                note=note,
            ))
    elif stale:
        for note in stale:
            for index in reversed(_indices(working, note)):
                del working[index]
                operations.append({
                    "kind": "delete",
                    "reason": "stale_propagated_note",
                    "index": index,
                    "old": note,
                })

    old_key_counts = Counter(_note_key(note) for note in old)
    current_key_counts = Counter(_note_key(note) for note in current)

    for new_note in added:
        if len(_indices(working, new_note)) == 1:
            operations.append({"kind": "already_present", "note": new_note})
            continue
        if len(_indices(working, new_note)) > 1:
            findings.append(_finding(
                "duplicate_assembled_note",
                "New canonical note already occurs more than once in assembled notes.",
                note=new_note,
            ))
            continue

        key = _note_key(new_note)
        if key is None:
            findings.append(_finding(
                "invalid_canonical_note",
                "Canonical note cannot be parsed during propagation.",
                note=new_note,
            ))
            continue

        old_candidates = [
            note
            for note in removed
            if note not in paired_removed and _note_key(note) == key
        ]
        normalized_matches = [
            note
            for note in old_candidates
            if _modal_normalized(note) == _modal_normalized(new_note)
            and len(_indices(working, note)) == 1
        ]
        if len(normalized_matches) == 1:
            old_note = normalized_matches[0]
            index = _indices(working, old_note)[0]
            working[index] = new_note
            paired_removed.add(old_note)
            operations.append({
                "kind": "replace",
                "reason": "modal_normalized_match",
                "index": index,
                "old": old_note,
                "new": new_note,
            })
            continue

        if (
            len(old_candidates) == 1
            and old_key_counts[key] == 1
            and current_key_counts[key] == 1
            and len(_indices(working, old_candidates[0])) == 1
        ):
            old_note = old_candidates[0]
            index = _indices(working, old_note)[0]
            working[index] = new_note
            paired_removed.add(old_note)
            operations.append({
                "kind": "replace",
                "reason": "unique_canonical_scope_class",
                "index": index,
                "old": old_note,
                "new": new_note,
            })
            continue

        same_key = _same_key_indices(working, key)
        normalized_assembled = [
            index
            for index in same_key
            if _modal_normalized(working[index]) == _modal_normalized(new_note)
        ]
        if len(normalized_assembled) == 1:
            index = normalized_assembled[0]
            old_note = working[index]
            working[index] = new_note
            operations.append({
                "kind": "replace",
                "reason": "assembled_modal_normalized_match",
                "index": index,
                "old": old_note,
                "new": new_note,
            })
            continue

        preserved = [
            index for index in same_key if working[index] in current_set
        ]
        if preserved:
            index = _insertion_index(working, current, new_note)
            working.insert(index, new_note)
            operations.append({
                "kind": "insert",
                "reason": "additional_canonical_note_for_existing_scope_class",
                "index": index,
                "new": new_note,
            })
            continue

        if same_key:
            candidate_notes = [working[index] for index in same_key]
            candidate_blocks = [_dependency_blocks(spec, note) for note in candidate_notes]
            new_blocks = _dependency_blocks(spec, new_note)
            if all(candidate_blocks) and not new_blocks:
                index = min(same_key)
                for candidate_index in reversed(same_key):
                    del working[candidate_index]
                working.insert(index, new_note)
                operations.append({
                    "kind": "reconcile_dependency",
                    "reason": "replace_blocking_assembly_only_bindings",
                    "index": index,
                    "removed": candidate_notes,
                    "new": new_note,
                })
                continue

            findings.append(_finding(
                "ambiguous_scope_class_match",
                "Cannot safely decide whether existing assembled notes with the same "
                "scope/class are modular evidence or stale assembly-only notes.",
                scope=key[0],
                note_class=key[1],
                new_note=new_note,
                candidates=candidate_notes,
            ))
            continue

        index = _insertion_index(working, current, new_note)
        working.insert(index, new_note)
        operations.append({
            "kind": "insert",
            "reason": "new_canonical_note",
            "index": index,
            "new": new_note,
        })

    for old_note in removed:
        if old_note in paired_removed:
            continue
        found = _indices(working, old_note)
        if len(found) == 1:
            index = found[0]
            del working[index]
            operations.append({
                "kind": "delete",
                "reason": "removed_from_canonical_source",
                "index": index,
                "old": old_note,
            })
        elif len(found) > 1:
            findings.append(_finding(
                "duplicate_stale_assembled_note",
                "Removed canonical note occurs more than once in assembled notes.",
                note=old_note,
                occurrences=len(found),
            ))

    for note in current:
        count = len(_indices(working, note))
        if count != 1:
            findings.append(_finding(
                "canonical_note_not_closed",
                "Every current canonical inline note must occur exactly once after propagation.",
                note=note,
                occurrences=count,
            ))

    after_spec = dict(spec)
    after_spec["notes"] = working
    from notes_workbench import gate  # gate imports language; read lazily

    emitted = gate._load_deterministic_callable_scopes(project)
    coverage_before = len(language.factory_coverage(spec, emitted))
    coverage_after = len(language.factory_coverage(after_spec, emitted))
    dependency_before = len([
        item for item in language.dependency_bindings(spec)
        if item.get("severity") == "block"
    ])
    dependency_after = len([
        item for item in language.dependency_bindings(after_spec)
        if item.get("severity") == "block"
    ])
    if coverage_after > coverage_before:
        findings.append(_finding(
            "factory_coverage_regression",
            "Propagation would increase Factory callable coverage blockers.",
            before=coverage_before,
            after=coverage_after,
        ))
    if dependency_after > dependency_before:
        findings.append(_finding(
            "dependency_binding_regression",
            "Propagation would increase dependency-binding blockers.",
            before=dependency_before,
            after=dependency_after,
        ))

    changes = [
        item for item in operations if item["kind"] != "already_present"
    ]
    changed = working != before
    report = {
        "schema_version": SCHEMA_VERSION,
        "project": project.name,
        "base_ref": None if replace_all else base_ref,
        "mode": "replace_all" if replace_all else "incremental",
        "status": "blocked" if findings else "drift" if changed else "in_sync",
        "ready": not findings,
        "changed": changed,
        "written": False,
        "summary": {
            "canonical_notes_base": len(old),
            "canonical_notes_current": len(current),
            "assembled_notes_before": len(before),
            "assembled_notes_after": len(working),
            "changes": len(changes),
            "replacements": sum(
                item["kind"] in {"replace", "reconcile_dependency"} for item in changes
            ),
            "insertions": sum(item["kind"] == "insert" for item in changes),
            "deletions": sum(item["kind"] == "delete" for item in changes),
            "stale_notes": len(stale),
            "blocks": len(findings),
            "factory_coverage_blocks_before": coverage_before,
            "factory_coverage_blocks_after": coverage_after,
            "dependency_binding_blocks_before": dependency_before,
            "dependency_binding_blocks_after": dependency_after,
            "base_notes_sha256": _notes_hash(old),
            "current_notes_sha256": _notes_hash(current),
            "assembled_notes_before_sha256": _notes_hash(before),
            "assembled_notes_after_sha256": _notes_hash(working),
        },
        "operations": operations,
        "findings": findings,
    }
    return report, spec, working


def plan(
    project: Path,
    *,
    base_ref: str = "HEAD",
    base_text: str | None = None,
    base_assembled_notes: list[str] | None = None,
    prune_stale: bool = False,
    replace_all: bool = False,
) -> dict[str, Any]:
    report, _spec, _working = _prepare(
        project, base_ref=base_ref, base_text=base_text,
        base_assembled_notes=base_assembled_notes, prune_stale=prune_stale,
        replace_all=replace_all,
    )
    return report


def _whole_list(project: Path, base: str) -> tuple[dict[str, Any], dict[str, Any], list[str]] | None:
    """The replacement of all notes, when it loses nothing; None when it could.

    Several changed notes of one scope and class cannot be paired one by one. Taking the whole of
    80_notes.md answers that, provided it deletes only notes 80_notes.md itself held at the base:
    an assembled note of another source is then never dropped.
    """
    held = set(_canonical_notes(_read_base_source(project, base)))
    try:
        report, spec, working = _prepare(project, base_ref=base, base_text=None, replace_all=True)
    except NotesPropagationError:  # the notes gate is not ready, so 80_notes.md may be incomplete
        return None
    if not report["ready"] or any(item["kind"] == "delete" and item["old"] not in held
                                  for item in report["operations"]):
        return None
    return {**report, "base_ref": base}, spec, working


def propagate(
    project: Path,
    *,
    base_ref: str = "HEAD",
    write: bool = True,
    base_text: str | None = None,
    base_assembled_notes: list[str] | None = None,
    prune_stale: bool = False,
    replace_all: bool = False,
) -> dict[str, Any]:
    report, spec, working = _prepare(
        project, base_ref=base_ref, base_text=base_text,
        base_assembled_notes=base_assembled_notes, prune_stale=prune_stale,
        replace_all=replace_all,
    )
    if base_ref == LAST_SYNC and any(item["code"] == "ambiguous_scope_class_match" for item in report["findings"]):
        report, spec, working = _whole_list(project, report["base_ref"]) or (report, spec, working)
    if not report["ready"] or not write or not report["changed"]:
        return report

    spec["notes"] = working
    path = project / DEFAULT_ASSEMBLED
    path.write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    report["written"] = True
    report["status"] = "applied"
    return report
