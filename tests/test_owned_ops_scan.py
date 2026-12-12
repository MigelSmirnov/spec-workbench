import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import owned_ops_scan as scan  # noqa: E402


def _spec() -> dict:
    return {
        "module_order": ["canon", "store", "invoker", "runner"],
        "module_functions": {
            "canon": ["canonical_bytes", "content_identity", "CanonError"],
            "store": ["encode_token", "token_content"],
            "invoker": ["prepare_request"],
            "runner": ["runner_arguments"],
        },
        "contracts": {
            "canonical_bytes": "(json_text: str) -> bytes",
            "content_identity": "(subject: object) -> str",
            "encode_token": "(position: int) -> str",
            "token_content": "(position: int) -> object",
            "prepare_request": "(inputs: object) -> object",
            "runner_arguments": "(launch: object) -> tuple[str, str]",
        },
        "imports": {"module_internal": {
            "store": {"canon": ["canonical_bytes"]},
            "invoker": {"app.canon": ["content_identity"]},
        }},
        "notes": [
            "encode_token: [BEHAVIOR] MUST take the canonical bytes, with canonical_bytes, of the token; "
            "it returns them as base64url text.",
            "token_content: [FIELD_ASSIGNMENT] The digest is the SHA-256 of the canonical JSON of the filter.",
            "prepare_request: [BEHAVIOR] The inputs form one object, sent as its RFC 8785 canonical bytes. "
            "The digest is content_identity of the description.",
            "runner_arguments: [BEHAVIOR] Returns one JSON text holding the canonical bytes of nothing.",
            "prepare_request: [RETURN_SHAPE] Returns the value_digest canonical bytes field as given.",
        ],
    }


CONFIG = {
    "operations": ["canonical_bytes", "content_identity"],
    "phrases": [
        {"match": "canonical JSON", "operation": "canonical_bytes"},
        {"match": "canonical bytes", "operation": "canonical_bytes"},
        {"match": "SHA-256", "operation": "content_identity"},
    ],
    "bypass": ["json.dumps", "hashlib.sha256", "*.model_dump"],
    "exempt": ["runner"],
}


def _rows(config=CONFIG, only=None):
    spec = _spec()
    return scan.scan_notes(spec, scan.owner_settings(spec, "canon", dict(config)), only)


def _verdicts(rows):
    return [(row["function"], row["note"], row["verdict"]) for row in rows]


def test_a_sentence_naming_the_operation_is_named_and_prose_is_split_by_import():
    assert _verdicts(_rows()) == [
        ("encode_token", 0, "named"),
        # store imports canonical_bytes but not content_identity: the SHA-256 phrase lacks its operation
        ("token_content", 1, "prose_no_import"),
        # invoker imports content_identity only: canonical bytes are out of its reach
        ("prepare_request", 2, "prose_no_import"),
        ("prepare_request", 4, "prose_no_import"),
    ]


def test_a_row_names_the_operation_the_module_lacks():
    by_note = {row["note"]: row for row in _rows()}
    assert by_note[1]["wanted"] == ["canonical_bytes", "content_identity"]
    assert by_note[1]["missing"] == ["content_identity"]
    assert by_note[2]["missing"] == ["canonical_bytes"]
    assert by_note[0]["named"] == ["canonical_bytes"]


def test_the_operation_must_be_named_in_the_same_sentence_unless_the_scope_is_the_note():
    # note 2 names content_identity only in its second sentence
    assert ("prepare_request", 2, "prose_no_import") in _verdicts(_rows())
    assert ("prepare_request", 2, "named") in _verdicts(_rows({**CONFIG, "scope": "note"}))


def test_an_exempt_module_and_the_owner_are_not_scanned():
    assert all(row["module"] not in {"runner", "canon"} for row in _rows())
    assert any(row["module"] == "runner" for row in _rows({**CONFIG, "exempt": []}))


def test_ignore_cancels_a_match_and_module_filters_the_rows():
    ignored = _rows({**CONFIG, "phrases": ["value_digest", *CONFIG["phrases"]], "ignore": ["value_digest"]})
    assert _verdicts(ignored) == _verdicts(_rows())
    assert {row["module"] for row in _rows(only={"store"})} == {"store"}


def test_a_phrase_without_an_operation_is_reachable_through_any_import():
    rows = _rows({**CONFIG, "phrases": ["canonical JSON"]})
    assert _verdicts(rows) == [("token_content", 1, "prose")]


def test_default_phrases_are_the_operation_names_with_spaces():
    spec = _spec()
    settings = scan.owner_settings(spec, "canon", {})
    assert settings["operations"] == ["canonical_bytes", "content_identity"]  # CanonError has no contract
    assert [(rx.pattern, op) for rx, op in settings["phrases"]] == [
        ("canonical\\ bytes", "canonical_bytes"), ("content\\ identity", "content_identity"),
    ]


def test_code_view_counts_bypass_calls_and_the_owners_operations(tmp_path):
    package = tmp_path / "app"
    package.mkdir()
    (package / "store.py").write_text(
        "import json, hashlib\n"
        "from app.canon import canonical_bytes\n"
        "def encode_token(token):\n"
        "    text = json.dumps(token.model_dump(mode='json'), sort_keys=True)\n"
        "    return hashlib.sha256(canonical_bytes(text)).hexdigest()\n",
        encoding="utf-8",
    )
    (package / "runner.py").write_text("import json\ndef f(x):\n    return json.dumps(x)\n", encoding="utf-8")
    (package / "plain.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
    spec = _spec()

    rows = scan.scan_code(package, scan.owner_settings(spec, "canon", dict(CONFIG)), None)

    assert rows == [{
        "owner": "canon", "module": "store",
        "bypass": {"json.dumps": [4], "*.model_dump": [4], "hashlib.sha256": [5]},
        "uses": {"canonical_bytes": 1},
    }]


def test_command_line_writes_the_rows_and_refuses_an_unknown_owner(tmp_path, capsys):
    spec_path = tmp_path / "global_spec.json"
    spec_path.write_text(json.dumps(_spec()), encoding="utf-8")
    config_path = tmp_path / "owned_ops.json"
    config_path.write_text(json.dumps({"owners": {"canon": CONFIG}}), encoding="utf-8")
    out = tmp_path / "rows.json"

    assert scan.main(["--spec", str(spec_path), "--config", str(config_path), "--detail", "--json", str(out)]) == 0

    printed = capsys.readouterr().out
    assert "notes: 4 mentions — named 1, prose 0, prose without import 3" in printed
    assert "lacks content_identity" in printed
    assert len(json.loads(out.read_text(encoding="utf-8"))["canon"]["notes"]) == 4

    try:
        scan.main(["--spec", str(spec_path), "--owner", "absent"])
    except SystemExit as error:
        assert "is not a module of this spec" in str(error)
    else:
        raise AssertionError("an unknown owner must stop the scan")


def test_every_committed_config_names_operations_and_compiles():
    configs = sorted((ROOT / "tools").glob("owned_ops_scan.*.json"))
    assert configs, "the tool ships at least one project config"
    for path in configs:
        owners = json.loads(path.read_text(encoding="utf-8"))["owners"]
        assert owners, path.name
        for owner, raw in owners.items():
            spec = {
                "module_functions": {owner: list(raw["operations"])},
                "contracts": {operation: "() -> None" for operation in raw["operations"]},
                "notes": [],
            }
            settings = scan.owner_settings(spec, owner, dict(raw))  # compiles every phrase, checks its operation
            assert settings["phrases"], f"{path.name}: {owner} has no phrases"
            assert set(raw) <= {"operations", "phrases", "ignore", "bypass", "exempt", "scope"}, path.name


def test_variant_exclusions_cli(tmp_path):
    spec = _spec()
    spec["models"] = {"Shape": {"kind": "discriminated_union", "variants": ["Circle", "Square"]}}
    spec["contracts"]["prepare_request"] = "(inputs: tuple[Shape, ...], fallback: Shape) -> str"
    spec["notes"] = ["prepare_request: Inputs from delivery — never a Circle — are processed.",
                     "prepare_request: never a Triangle.", "prepare_request: can include Circle."]
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec))
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"variant_exclusions": {"phrases": [r"never a (?P<variant>\w+)"]}}))
    out = tmp_path / "results.json"
    args = ["--spec", str(spec_path), "--config", str(config), "--variant-exclusions", "--json", str(out)]
    assert scan.main(args) == 0
    assert json.loads(out.read_text())["variant_exclusions"] == [{
        "module": "invoker", "function": "prepare_request", "note": 0, "variant": "Circle",
        "union": "Shape", "remaining_variants": ["Square"],
        "quote": "never a Circle", "candidate_parameters": {"inputs": "tuple[Shape, ...]", "fallback": "Shape"},
    }]
    assert scan.main([*args, "--module", "store"]) == 0
    assert json.loads(out.read_text())["variant_exclusions"] == []


def test_affirmative_subset_cli_without_negation(tmp_path):
    spec = _spec()
    spec["models"] = {"Shape": {"kind": "discriminated_union", "variants": ["Square", "Circle", "Line"]}}
    spec["contracts"]["prepare_request"] = "(inputs: tuple[Shape, ...]) -> str"
    spec["notes"] = ["prepare_request: every input is a Circle or a Square.",
                     "prepare_request: every input is a Circle, Square, or Line.",
                     "prepare_request: every input is a Circle or a Triangle.",
                     "prepare_request: examples include Circle or Square."]
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec))
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"variant_subsets": {"phrases": [r"every input is\s+"]}}))
    out = tmp_path / "out.json"
    assert scan.main(["--spec", str(spec_path), "--config", str(config), "--variant-subsets", "--json", str(out)]) == 0
    row, = json.loads(out.read_text())["variant_subsets"]
    assert row["note"] == 0
    assert row["quote"] == "every input is a Circle or a Square"
    assert row["remaining_variants"] == ["Square", "Circle"]
