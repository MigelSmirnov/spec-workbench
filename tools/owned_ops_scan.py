#!/usr/bin/env python3
"""Where do notes describe in prose what a module's operations already own,
and where does generated code do that work by its own means?

A module ("owner") owns some operations. Other modules' notes should name the
operation; a note that describes the step in prose instead leaves every
generator to write its own version. This tool lists those places.

    python tools/owned_ops_scan.py --spec <case>/global_spec.json --config tools/owned_ops_scan.<project>.json
    python tools/owned_ops_scan.py --spec ... --config ... --owner canonical_values --detail
    python tools/owned_ops_scan.py --spec ... --config ... --code <factory>/projects/<p>/<package>
    python tools/owned_ops_scan.py --spec ... --owner clock --phrase "current time" --bypass time.time

It reads; it changes nothing and decides nothing. A row is a place to look at,
not a finding: whether a phrase really asks for the owner's operation is the
author's judgement (see tools/OWNED_OPS_SCAN.md).

Config (JSON), one entry per owner module:

    {"owners": {"canonical_values": {
        "phrases":  ["canonical JSON",                        regexes, case-insensitive
                     {"match": "RFC 8785", "operation": "canonical_bytes"}],
                                                              a phrase may name the one operation that owns it
        "ignore":   ["value_digest"],                         regexes that cancel a match
        "operations": ["canonical_bytes"],                    default: every contract the owner has
        "bypass":   ["json.dumps", "*.model_dump"],           calls that do the work without the owner
        "exempt":   ["sandbox_runner"],                       modules that may not import the owner
        "scope":    "sentence"                                 or "note": where the operation must be named
    }}}

Without "phrases" the owner's operation names are used as phrases
(canonical_bytes -> "canonical bytes").

Every row is one of:
    named         the sentence (or note) names an operation of the owner
    prose         it does not, but the module imports the owning operation (or, for a phrase with
                  no operation given, any operation of the owner): reachable, the note is loose
    prose_no_import   it does not, and the module does not import it: a home-made version is the only way
"""
from __future__ import annotations

import argparse
import ast
import collections
import json
import re
import sys
from pathlib import Path

SENTENCE = re.compile(r"(?<=[.;])\s+|\s+—\s+")


def load_spec(path: Path) -> dict:
    spec = json.loads(path.read_text(encoding="utf-8"))
    for key in ("module_functions", "contracts", "notes"):
        if key not in spec:
            sys.exit(f"{path}: not a global spec (no {key})")
    return spec


def owner_settings(spec: dict, owner: str, raw: dict) -> dict:
    functions = spec["module_functions"]
    if owner not in functions:
        sys.exit(f"owner {owner!r} is not a module of this spec; modules: {', '.join(functions)}")
    operations = raw.get("operations") or [f for f in functions[owner] if spec["contracts"].get(f)]
    phrases = raw.get("phrases") or [{"match": re.escape(op.replace("_", " ")), "operation": op}
                                     for op in operations]
    compiled: list[tuple[re.Pattern, str | None]] = []
    for phrase in phrases:
        match, operation = (phrase, None) if isinstance(phrase, str) else (phrase["match"], phrase.get("operation"))
        if operation is not None and operation not in operations:
            sys.exit(f"{owner}: phrase {match!r} names {operation!r}, which is not an operation of the owner")
        compiled.append((re.compile(match, re.I), operation))
    return {
        "owner": owner,
        "operations": operations,
        "phrases": compiled,
        "ignore": re.compile("|".join(f"(?:{p})" for p in raw["ignore"]), re.I) if raw.get("ignore") else None,
        "bypass": list(raw.get("bypass") or []),
        "exempt": set(raw.get("exempt") or []) | {owner},
        "scope": raw.get("scope", "sentence"),
    }


def imported_from(spec: dict, module: str, owner: str) -> list[str]:
    declared = ((spec.get("imports") or {}).get("module_internal") or {}).get(module) or {}
    found: list[str] = []
    for target, symbols in declared.items():
        if target.split(".")[-1] == owner and isinstance(symbols, list):
            found.extend(s for s in symbols if isinstance(s, str))
    return sorted(set(found))


def scan_notes(spec: dict, settings: dict, only: set[str] | None) -> list[dict]:
    function_module = {f: m for m, fs in spec["module_functions"].items() for f in fs}
    operation_res = {op: re.compile(r"\b" + re.escape(op) + r"\b") for op in settings["operations"]}
    rows: list[dict] = []
    for index, note in enumerate(spec["notes"]):
        if not isinstance(note, str):
            continue
        scope, _, body = note.partition(":")
        scope = scope.strip()
        module = function_module.get(scope, scope if scope in spec["module_functions"] else "?")
        if module in settings["exempt"] or (only and module not in only):
            continue
        tag = (re.match(r"\s*\[([A-Z_]+)\]", body) or [None, ""])[1]
        imports = imported_from(spec, module, settings["owner"])
        named_in_note = [op for op, rx in operation_res.items() if rx.search(body)]
        for sentence in SENTENCE.split(body):
            matches = [(m, operation) for rx, operation in settings["phrases"] for m in rx.finditer(sentence)
                       if not (settings["ignore"] and settings["ignore"].search(m.group(0)))]
            if not matches:
                continue
            named = ([op for op, rx in operation_res.items() if rx.search(sentence)]
                     if settings["scope"] == "sentence" else named_in_note)
            wanted = sorted({operation for _, operation in matches if operation})
            missing = [operation for operation in wanted if operation not in imports]
            if named:
                verdict = "named"
            elif missing or not imports:
                verdict = "prose_no_import"
            else:
                verdict = "prose"
            rows.append({
                "owner": settings["owner"], "note": index, "module": module, "function": scope, "tag": tag,
                "phrases": sorted({m.group(0) for m, _ in matches}), "named": named, "imports": imports,
                "wanted": wanted, "missing": missing,
                "verdict": verdict, "sentence": " ".join(sentence.split()),
            })
    return rows


# Match a complete class-name list after a project-specific assertion prefix.
_CLASS_NAME = r"[A-Z][A-Za-z0-9_]*"
_ITEM = rf"(?:(?:a|an)\s+)?{_CLASS_NAME}\b"
_SEPARATOR = r"(?:\s*,\s*(?:(?:or|and)\s+)?|\s+(?:or|and)\s+)"
_VARIANT_LIST = re.compile(rf"{_ITEM}(?:{_SEPARATOR}{_ITEM})+")
_LIST_NAME = re.compile(rf"\b{_CLASS_NAME}\b")


def variant_patterns(phrases: list[str], listing: bool) -> list[re.Pattern]:
    if not isinstance(phrases, list) or not phrases:
        sys.exit("variant scan requires at least one configured phrase")
    patterns = []
    for phrase in phrases:
        try:
            pattern = re.compile(phrase)
        except (TypeError, re.error) as error:
            sys.exit(f"invalid variant pattern: {error}")
        if not listing and "variant" not in pattern.groupindex:
            sys.exit(f"variant exclusion pattern needs a named 'variant' group: {phrase}")
        patterns.append(pattern)
    return patterns


def variant_claims(body: str, patterns: list[re.Pattern], listing: bool):
    for pattern in patterns:
        for match in pattern.finditer(body):
            if not listing:
                yield (match.group("variant"),), match.group()
                continue
            items = _VARIANT_LIST.match(body, match.end())
            if items:
                yield tuple(_LIST_NAME.findall(items.group())), body[match.start():items.end()]


def scan_variant_exclusions(spec: dict, phrases: list[str], only: set[str] | None,
                            *, listing: bool = False) -> list[dict]:
    patterns = variant_patterns(phrases, listing)
    modules = {f: m for m, functions in spec["module_functions"].items() for f in functions}
    unions = {name: model["variants"] for name, model in spec.get("models", {}).items()
              if isinstance(model, dict) and model.get("kind") == "discriminated_union"}
    rows = []
    for index, note in enumerate(spec["notes"]):
        if not isinstance(note, str):
            continue
        scope, _, body = note.partition(":")
        scope = scope.strip()
        module = modules.get(scope)
        signature = spec["contracts"].get(scope)
        if not module or (only and module not in only) or not isinstance(signature, str):
            continue
        matches = set(variant_claims(body, patterns, listing))
        if not matches:
            continue
        try:
            args = ast.parse(f"def contract{signature}: pass").body[0].args
        except SyntaxError:
            continue
        parameters = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
        for variants, quote in sorted(matches):
            mentioned = set(variants)
            candidates_by_union = collections.defaultdict(dict)
            for param in parameters:
                if param is None or param.annotation is None:
                    continue
                names = {node.id for node in ast.walk(param.annotation) if isinstance(node, ast.Name)}
                for name in sorted(names.intersection(unions)):
                    if mentioned.issubset(unions[name]):
                        candidates_by_union[name][param.arg] = ast.unparse(param.annotation)
            for name, candidates in candidates_by_union.items():
                declared = unions[name]
                remaining = [v for v in declared if (v in mentioned) == listing]
                if listing and len(remaining) == len(declared):
                    continue
                row = {"module": module, "function": scope, "note": index, "union": name,
                       "quote": quote, "candidate_parameters": candidates, "remaining_variants": remaining}
                if listing:
                    row["listed_variants"] = list(variants)
                else:
                    row["variant"] = variants[0]
                rows.append(row)
    return rows


def dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return node.id if isinstance(node, ast.Name) else ""


def scan_code(package: Path, settings: dict, only: set[str] | None) -> list[dict]:
    exact = {b for b in settings["bypass"] if not b.startswith("*.")}
    suffix = {b[2:] for b in settings["bypass"] if b.startswith("*.")}
    operations = set(settings["operations"])
    rows: list[dict] = []
    for path in sorted(package.glob("*.py")):
        module = path.stem
        if module in settings["exempt"] or (only and module not in only):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        bypass: dict[str, list[int]] = collections.defaultdict(list)
        uses: collections.Counter = collections.Counter()
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = dotted(node.func)
            short = name.rsplit(".", 1)[-1]
            if name in exact or short in suffix:
                bypass[name if name in exact else "*." + short].append(node.lineno)
            if short in operations:
                uses[short] += 1
        if bypass or uses:
            rows.append({"owner": settings["owner"], "module": module, "bypass": dict(bypass), "uses": dict(uses)})
    return rows


def print_notes(rows: list[dict], order: list[str], detail: bool) -> None:
    by_module: dict[str, list[dict]] = collections.defaultdict(list)
    for row in rows:
        by_module[row["module"]].append(row)
    print(f"  {'module':18}{'named':>6}{'prose':>6}{'no import':>10}  imports")
    for module in [m for m in order if m in by_module] + sorted(set(by_module) - set(order)):
        counts = collections.Counter(r["verdict"] for r in by_module[module])
        print(f"  {module:18}{counts['named']:6}{counts['prose']:6}{counts['prose_no_import']:10}  "
              f"{', '.join(by_module[module][0]['imports']) or '-'}")
    if detail:
        for row in rows:
            if row["verdict"] == "named":
                continue
            lacks = f" — lacks {', '.join(row['missing'])}" if row["missing"] else ""
            print(f"\n  [{row['verdict']}] {row['module']}.{row['function']} [{row['tag']}] note #{row['note']} "
                  f"({'; '.join(row['phrases'])}){lacks}\n    {row['sentence'][:360]}")


def print_code(rows: list[dict]) -> None:
    for row in rows:
        bypass = ", ".join(f"{name} x{len(lines)} (lines {', '.join(map(str, lines[:6]))}"
                           f"{'…' if len(lines) > 6 else ''})" for name, lines in sorted(row["bypass"].items()))
        uses = ", ".join(f"{name} x{count}" for name, count in sorted(row["uses"].items()))
        print(f"  {row['module']:18} own: {bypass or '-'}\n  {'':18} owner's: {uses or '-'}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--spec", required=True, type=Path, help="global_spec.json")
    parser.add_argument("--config", type=Path, help="owners config (JSON)")
    parser.add_argument("--owner", action="append", help="owner module; repeat; default: every owner of the config")
    parser.add_argument("--module", action="append", help="only notes and code of these modules; repeat")
    parser.add_argument("--phrase", action="append", help="add a phrase regex (with one --owner)")
    parser.add_argument("--bypass", action="append", help="add a bypass call, e.g. json.dumps or *.model_dump")
    parser.add_argument("--code", type=Path, help="package directory of generated modules")
    parser.add_argument("--detail", action="store_true", help="print every prose sentence")
    parser.add_argument("--json", type=Path, help="write all rows as JSON")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--variant-subsets", action="store_true", help="scan affirmative lists of parameter union variants")
    modes.add_argument("--variant-exclusions", action="store_true", help="scan notes for configured exclusions of parameter union variants")
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    document = json.loads(args.config.read_text(encoding="utf-8")) if args.config else {}
    if args.variant_exclusions or args.variant_subsets:
        section = "variant_subsets" if args.variant_subsets else "variant_exclusions"
        if args.owner or args.phrase or args.bypass or args.code:
            parser.error("the variant scan accepts --config, --module, --detail and --json")
        rows = scan_variant_exclusions(spec, document.get(section, {}).get("phrases"),
                                       set(args.module or ()), listing=args.variant_subsets)
        label = "Variant subsets" if args.variant_subsets else "Variant exclusions"
        print(f"{label}: {len(rows)} candidates")
        for row in rows:
            params = ", ".join(f"{p}: {t}" for p, t in row["candidate_parameters"].items())
            print(f"  {row['module']}.{row['function']} [{params}] — {row['quote']} (note #{row['note']})")
            if args.detail:
                print(f"    {spec['notes'][row['note']]}")
        if args.json:
            args.json.write_text(json.dumps({section: rows}, indent=1) + "\n", encoding="utf-8")
        return 0
    config = document.get("owners", {})
    owners = args.owner or list(config)
    if not owners:
        sys.exit("name an --owner or give a --config with owners")
    if (args.phrase or args.bypass) and len(owners) != 1:
        sys.exit("--phrase and --bypass go with exactly one --owner")
    only = set(args.module) if args.module else None
    order = spec.get("module_order") or list(spec["module_functions"])

    output: dict[str, dict] = {}
    for owner in owners:
        raw = dict(config.get(owner) or {})
        if args.phrase:
            raw["phrases"] = [*(raw.get("phrases") or []), *args.phrase]
        if args.bypass:
            raw["bypass"] = [*(raw.get("bypass") or []), *args.bypass]
        settings = owner_settings(spec, owner, raw)
        notes = scan_notes(spec, settings, only)
        counts = collections.Counter(r["verdict"] for r in notes)
        print(f"== {owner}: operations {', '.join(settings['operations'])}")
        print(f"   notes: {len(notes)} mentions — named {counts['named']}, prose {counts['prose']}, "
              f"prose without import {counts['prose_no_import']}")
        print_notes(notes, order, args.detail)
        code: list[dict] = []
        if args.code:
            if not settings["bypass"]:
                print("   code: no bypass calls configured for this owner")
            else:
                code = scan_code(args.code, settings, only)
                print("   code:")
                print_code(code)
        print()
        output[owner] = {"notes": notes, "code": code}
    if args.json:
        args.json.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
