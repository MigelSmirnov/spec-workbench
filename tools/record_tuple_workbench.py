"""Shared data-room table validation and patch service.

The enum-map form and the general record_tuple form are clients of this
service. Nothing here chooses product semantics or grants write authority.
"""
from __future__ import annotations

import difflib
import json
import keyword
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from design_stage6_data import DATA_PROVIDER_CLOSURE
from identity_workbench.service import state6_closure, verify

IDENTITY_SOURCES = ("01_models*.md", "60_model_closure_*.json", "60_contracts.json",
                    DATA_PROVIDER_CLOSURE, "global_spec.json")

def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def identifier(name):
    if not isinstance(name, str) or not name.isidentifier() or keyword.iskeyword(name):
        raise ValueError(f"invalid identifier: {name!r}")
    return name



def identity_findings(project):
    reports = [state6_closure(project)]
    if (project / "global_spec.json").is_file():
        reports.append(verify(project))
    return {(f["code"], f.get("model"), f["message"]) for report in reports for f in report["findings"]}


def identity_trial(case, changed):
    """Run the identity check on the files it reads, with the patch applied to a copy."""
    with tempfile.TemporaryDirectory() as tmp:
        trial = Path(tmp) / case.name
        trial.mkdir()
        for pattern in IDENTITY_SOURCES:
            for path in case.glob(pattern):
                shutil.copyfile(path, trial / path.name)
        for path, text in changed.items():
            (trial / path.name).write_bytes(text.encode("utf-8"))
        return identity_findings(trial)



def render_edit(text, before, after):
    """Keep untouched JSON (including formatting) byte-for-byte in the patch."""
    decoder = json.JSONDecoder()

    def space(pos):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        return pos

    def encode(value, pos):
        start = text.rfind("\n", 0, pos) + 1
        indent = re.match(r"[ \t]*", text[start:pos]).group()
        newline = "\r\n" if "\r\n" in text else "\n"
        return json.dumps(value, ensure_ascii=False, indent=2).replace("\n", newline + indent)

    def edits(pos, old, new):
        if old == new:
            return []
        if not isinstance(old, dict) or not isinstance(new, dict) or old.keys() != new.keys():
            # Append a new entry to an existing object without rewriting its siblings,
            # when the caller put the new keys last; another order re-renders the object.
            if isinstance(old, dict) and old and isinstance(new, dict) and old.keys() < new.keys() and all(
                old[k] == new[k] for k in old
            ) and list(new)[: len(old)] == list(old):
                cursor = space(pos + 1)
                for item in old:
                    key_pos = cursor
                    _, end = decoder.raw_decode(text, cursor)
                    _, end = decoder.raw_decode(text, space(space(end) + 1))
                    cursor = space(space(end) + 1)
                prefix = text[pos + 1 : space(pos + 1)]
                entries = [json.dumps(k) + ": " + encode(new[k], key_pos) for k in new if k not in old]
                return [(end, end, "," + prefix + ("," + prefix).join(entries))]
            _, end = decoder.raw_decode(text, pos)
            return [(pos, end, encode(new, pos))]
        result = []
        cursor = space(pos + 1)
        for key in old:
            _, end = decoder.raw_decode(text, cursor)
            start = space(space(end) + 1)
            result.extend(edits(start, old[key], new[key]))
            _, end = decoder.raw_decode(text, start)
            cursor = space(space(end) + 1)
        return result

    for start, end, replacement in reversed(edits(space(0), before, after)):
        text = text[:start] + replacement + text[end:]
    return text



def enum_values(models, annotation):
    declaration = models.get(annotation)
    if not isinstance(declaration, dict) or declaration.get("kind") != "enum":
        return None
    members = declaration.get("members")
    values = list(members.values()) if isinstance(members, dict) and members else declaration.get("values")
    if (not isinstance(values, list) or not values
            or not all(isinstance(v, str) for v in values) or len(set(values)) != len(values)):
        raise ValueError(f"{annotation}: invalid enum member values")
    return values


def domain(models, annotation):
    if annotation == "bool":
        return [False, True]
    parts = [part.strip() for part in annotation.split("|")]
    if len(parts) == 2 and "None" in parts:
        base = next((p for p in parts if p != "None"), "")
        values = enum_values(models, base)
        return [*values, None] if values is not None else None
    return enum_values(models, annotation)


def check_key(models, fields, key, total):
    if (not isinstance(key, list) or not key or not all(isinstance(k, str) for k in key)
            or len(key) != len(set(key)) or not set(key) <= fields.keys()):
        raise ValueError("key must be a non-empty ordered list of distinct row fields")
    if type(total) is not bool:
        raise ValueError("total must be a boolean")
    for name, annotation in fields.items():
        if not isinstance(annotation, str) or (annotation not in ("str", "int") and domain(models, annotation) is None):
            raise ValueError(f"{name}: unsupported record_tuple field type {annotation!r}")
    if total and any(domain(models, fields[k]) is None for k in key):
        raise ValueError("total requires finite enum/bool key domains")


def validate_records(models, fields, key, rows, total=False):
    """§6.10 v2 record cells and key coverage; no inferred defaults/coercion."""
    check_key(models, fields, key, total)
    if not isinstance(rows, list) or not rows:
        raise ValueError("record_tuple requires a non-empty list of rows")
    seen = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or row.keys() != fields.keys():
            raise ValueError(f"row {index}: fields must exactly match {list(fields)}")
        for name, annotation in fields.items():
            cell = row[name]
            if annotation == "str":
                valid = type(cell) is str and bool(cell)
            elif annotation == "int":
                valid = type(cell) is int
            elif annotation == "bool":
                valid = type(cell) is bool
            else:
                valid = any(type(cell) is type(v) and cell == v for v in domain(models, annotation))
            if not valid:
                raise ValueError(f"row {index}.{name}: {cell!r} does not match {annotation}")
        identity = tuple(row[k] for k in key)
        if identity in seen:
            raise ValueError(f"row {index}: duplicate key {identity!r}")
        seen.add(identity)
    if total:
        count = math.prod(len(domain(models, fields[k])) for k in key)
        if len(seen) != count:
            raise ValueError(f"total key misses {count-len(seen)} combinations")


def declare_record_tuple(backend, models, symbol, row_model, key, rows, total=False):
    """The single declaration primitive used by both author forms.

    Callers decide whether a replacement is allowed (legacy enum editing,
    create, add_rows). No I/O or permission decision here.
    """
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", symbol):
        raise ValueError("expected an UPPER_SNAKE table symbol")
    model = models.get(row_model)
    fields = model.get("fields") if isinstance(model, dict) else None
    if not isinstance(fields, dict) or not fields:
        raise ValueError(f"{row_model}: declare a row model first")
    validate_records(models, fields, key, rows, total)
    constant = {"value_type": "record_tuple", "row_model": row_model, "key": key}
    if total:
        constant["total"] = True
    backend["schema_version"] = 2
    backend["constants"][symbol] = {**constant, "value": rows}


def prepare_patch(case, originals, docs):
    """Render exactly the changed JSON documents using the legacy editor."""
    located = subprocess.run(["git", "-C", str(case), "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True)
    if located.returncode:
        raise ValueError(f"{case} is not inside a git checkout; open the case in its spec-workbench checkout")
    root = Path(located.stdout.strip())
    diff, changed = [], {}
    for path, raw in originals.items():
        before = raw.decode("utf-8")
        if json.loads(before) == docs[path]:
            continue
        if path.is_symlink():
            raise ValueError(f"refusing to replace symlink {path}")
        rel = path.relative_to(root).as_posix()
        after = changed[path] = render_edit(before, json.loads(before), docs[path])
        if json.loads(after) != docs[path]:
            raise ValueError(f"rendered JSON did not match the proposed document: {path}")
        for line in difflib.unified_diff(before.splitlines(True), after.splitlines(True), f"a/{rel}", f"b/{rel}"):
            diff.append(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n")
    return root, "".join(diff), changed


def apply_patch(root, patch, originals, changed):
    """Shared write path; refuse a changed target and let git verify the patch."""
    for path in changed:
        if path.is_symlink() or path.read_bytes() != originals[path]:
            raise ValueError(f"stale target {path}; nothing was written")
    subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=root,
                   input=patch.encode(), check=True)
