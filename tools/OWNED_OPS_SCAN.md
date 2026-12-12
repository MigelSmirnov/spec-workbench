# Owned operations scan

`tools/owned_ops_scan.py` lists the places where a note describes in prose a step
that some module's operation already owns, and, given generated code, where a
module does that step by its own means.

## Why

A note that says "the canonical JSON of the filter" and names no operation leaves
every generation to write its own serializer. On cabinet-kernel (2026-12-11) the
accepted `service_invoker` carried its own RFC 8785 writer, number formatting
included, because its notes asked for canonical bytes and it did not import
`canonical_bytes`; `store` built its tokens with `json.dumps(sort_keys=True)`.
Two implementations of one form in one product, and no gate compares them.

The scan does not decide anything. It shows where to look before a State 7 round
or before proposing a shared operation.

## Use

```bash
python tools/owned_ops_scan.py --spec <case>/global_spec.json --config tools/owned_ops_scan.<project>.json
python tools/owned_ops_scan.py --spec ... --config ... --owner canonical_values --detail
python tools/owned_ops_scan.py --spec ... --config ... --code <factory>/projects/<project>/<package>
python tools/owned_ops_scan.py --spec ... --owner clock --phrase "current time" --bypass time.time
```

- `--owner` (repeatable) picks owners; default is every owner of the config.
- `--module` (repeatable) keeps only those modules' notes and code.
- `--detail` prints every sentence that is not `named`.
- `--code` adds the code view: calls of the owner's operations and bypass calls,
  with line numbers. The code is the Factory's; the scan only parses it.
- `--json` writes every row.

## Config

One entry per owner module. The phrases are a product's own words, so there is
one config per project, kept beside the tool: `tools/owned_ops_scan.<project>.json`.

`tools/owned_ops_scan.cabinet-kernel.json` holds the `canonical_values` owner of
cabinet-kernel, tuned against a read of `--detail` on spec `6888b1d0`
(2026-12-11). `canonical_value_bytes` (cabinet-kernel decision 71, the one
reading of a kernel value as JSON) was added to its operations on 2026-12-12;
the phrases were not retuned. Add an owner to it only after such a read; an untuned owner gives
mostly noise.

```json
{"owners": {"canonical_values": {
  "operations": ["canonical_bytes", "content_identity"],
  "phrases": [
    {"match": "canonical JSON(?: text| bytes)?", "operation": "canonical_bytes"},
    {"match": "SHA-256", "operation": "content_identity"},
    "JSON text"
  ],
  "ignore": ["value_digest"],
  "bypass": ["json.dumps", "hashlib.sha256", "*.model_dump"],
  "exempt": ["sandbox_runner"],
  "scope": "sentence"
}}}
```

| Field | Meaning | Default |
|---|---|---|
| `operations` | the owner's operations a note may name | every contract of the owner |
| `phrases` | regexes (case-insensitive) of the prose that asks for the step; an entry may name the one operation that owns it | the operation names, underscores as spaces |
| `ignore` | regexes that cancel a match | none |
| `bypass` | calls that do the step without the owner; `*.name` matches any receiver | none (no code view) |
| `exempt` | modules that cannot import the owner (a program run outside the product, an emitted companion) | the owner itself |
| `scope` | where the operation must be named: `sentence` or `note` | `sentence` |

## Reading the result

| Verdict | Meaning |
|---|---|
| `named` | the sentence names an operation of the owner |
| `prose` | it names none, and the module imports the owning operation: reachable, the note is loose |
| `prose_no_import` | it names none, and the module does not import the owning operation: a home-made version is the only way |

A phrase with no `operation` counts as importable when the module imports any
operation of the owner.

## Limits

- A row is a candidate. "A value whose canonical bytes exceed the ceiling" matches
  `canonical bytes` and needs only the length of bytes it already holds.
- The verdict follows the phrases. Loose phrases give noise; narrow ones miss.
  Tune the config against a read of `--detail`, and keep what was tuned.
- Sentences are split at `.`, `;` and ` — `. A note that names the operation in
  one sentence and describes the step in the next is `prose` under `sentence`
  scope; use `"scope": "note"` for an owner whose notes are written that way.
- Imports are read from `imports.module_internal` of the spec, not from a slice.

## Variant exclusions in notes

Run the independent Workbench check against an assembled specification:

    python tools/owned_ops_scan.py --spec <case>/global_spec.json --config tools/owned_ops_scan.cabinet-kernel.json --variant-exclusions --detail

Configure project wording under `variant_exclusions.phrases`. Each regex captures
the excluded model name in a named group `variant`. The scan reads whole notes
and resolves discriminated union members from the parameter annotations and
the model declarations. Each row lists every compatible parameter as a candidate.
The author decides whether the phrase concerns that parameter and whether the
exclusion belongs to the contract or to one caller. Use `--module` to limit
the scan and `--json PATH` for the rows. Note indexes are zero-based.

Use `--variant-subsets` for affirmative lists such as “every input is a Circle
or Square”. Configure `variant_subsets.phrases` as regex prefixes ending
immediately before the list, including any intervening whitespace. The scanner
reads two or more class names (optional articles, comma/or/and separators).
It reports a proper subset of a declared union. A complete list, or a list
containing an unknown class, produces no candidate for that union.

Both variant modes include `union` and `remaining_variants` in JSON. The array
follows declaration order. It retains the listed members for an affirmative
claim and removes the named member for an exclusion. Each row describes one
claim about one union. Multiple compatible parameters are shown together.
