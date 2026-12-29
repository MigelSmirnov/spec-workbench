"""The one list of what a test may call (tools/tests_surface.py)."""
from __future__ import annotations

from pathlib import Path

import pytest

import tests_surface as surface

LIST = """# The surface

- Each test gets a new shop.

| call | reaches | what |
|---|---|---|
| `lend(book, days=…)` → answer / `back(book)` → answer | `api.serve_request` | a\\|b |

| capability | enters | reaches |
|---|---|---|
| `clock.set`, `clock.advance` | `clock` | `clock.now` |
| `hold()` → gate with `release()`, `gate` being its name | `outside` | `store.copy` |
"""
CONTRACTS = """# State 6 — Contracts

`now`, `copy` and `serve_request` are here.

## Test seams

- **`clock`, as a whole.** Tests replace it.

## Open
"""
TESTS = '''import threading


def _later(host, days):
    host.clock.advance(days=days)


def _return(shop):
    ticking = shop.clock
    ticking.set("noon")
    return shop.back("b")


def test_lent(semantic_runtime):
    rt = semantic_runtime
    assert rt.lend("b", days=3)["kind"] == "lent"
    _later(rt, 8)


def test_back(semantic_runtime):
    threading.Thread(target=_return, args=(semantic_runtime,)).start()
    _return(semantic_runtime)
    gate = semantic_runtime.hold()
    gate.release()
'''


@pytest.fixture
def case(tmp_path: Path) -> Path:
    root = tmp_path / "case"
    (root / "tests/semantic").mkdir(parents=True)
    (root / "30_modules.md").write_text("# State 3 — Modules\n\n## api\n\n## clock\n\n## store\n", encoding="utf-8")
    (root / "60_contracts.md").write_text(CONTRACTS, encoding="utf-8")
    (root / surface.SURFACE).write_text(LIST, encoding="utf-8")
    (root / "tests/semantic/test_a01.py").write_text(TESTS, encoding="utf-8")
    surface.align(root)
    return root


def _change(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def _codes(case: Path) -> list[str]:
    return [item["code"] for item in surface.status(case)["findings"]]


def test_a_list_every_test_keeps_to_is_ready(case):
    assert surface.status(case)["findings"] == [] and surface.status(case)["ready"]
    assert surface.uses(case) == {
        "test_a01::test_lent": {"calls": ["clock.advance", "lend"], "seams": ["clock"]},
        "test_a01::test_back": {"calls": ["back", "clock.set", "hold"], "seams": ["clock"]}}


def test_without_a_list_the_room_waits_and_a_list_without_a_table_stops(case):
    path = case / surface.SURFACE
    path.write_text("# Prose\n", encoding="utf-8")
    assert _codes(case) == ["SURFACE-NO-LIST"]
    path.unlink()
    report = surface.status(case)
    assert not report["ready"] and not report["findings"]


def test_a_capability_enters_only_where_state_6_names_the_point(case):
    _change(case / "60_contracts.md", "**`clock`, as a whole.**", "**`store._copy`.**")
    report = surface.status(case)
    assert [(item["code"], item["severity"]) for item in report["findings"]] == [
        ("SURFACE-NO-SEAM", "block"), ("SURFACE-SEAM-UNUSED", "warning")]
    _change(case / surface.SURFACE, "| `outside` |", "| |")
    assert "SURFACE-NO-ENTRY" in _codes(case)


def test_a_name_the_later_states_do_not_have_stops(case):
    _change(case / surface.SURFACE, "`store.copy`", "`store.duplicate`")
    assert "SURFACE-UNKNOWN-NAME" in _codes(case)


@pytest.mark.parametrize(("old", "new", "code"), [
    ('rt.lend("b", days=3)', 'rt.sell("b")', "TESTS-UNLISTED-CALL"),
    ('rt.lend("b", days=3)', 'rt.lend("b", weeks=3)', "TESTS-WRONG-CALL"),
    ('rt.lend("b", days=3)', 'rt.lend(days=3)', "TESTS-WRONG-CALL"),
    ('rt.lend("b", days=3)', 'rt.lend("b", 3, 4)', "TESTS-WRONG-CALL"),
    ("host.clock.advance", "host.clock.rewind", "TESTS-UNLISTED-CALL")])
def test_a_call_beside_the_list_stops_also_in_a_helper(case, old, new, code):
    _change(case / "tests/semantic/test_a01.py", old, new)
    assert code in _codes(case)


def test_a_parameter_the_conventions_give_every_call_is_accepted(case):
    _change(case / "tests/semantic/test_a01.py", 'rt.lend("b", days=3)', 'rt.lend("b", actor="owner")')
    assert "TESTS-WRONG-CALL" in _codes(case)
    _change(case / surface.SURFACE, "a new shop.", "a new shop. Every call takes `actor=…`.")
    assert "TESTS-WRONG-CALL" not in _codes(case)


def test_a_changed_row_names_the_tests_that_lean_on_it(case):
    _change(case / surface.SURFACE, "| `clock.now` |", "| `clock.now`, twice |")
    moved = {item["key"]: item["tests"] for item in surface.status(case)["findings"]}
    assert moved == {"clock.advance": ["test_a01::test_lent"], "clock.set": ["test_a01::test_back"]}
    assert surface.align(case, ["test_lent"]) == 1
    assert [item["key"] for item in surface.status(case)["findings"]] == ["clock.set"]
    surface.align(case, ["test_a01"])
    assert surface.status(case)["ready"]
    _change(case / surface.SURFACE, "a new shop", "the same shop")
    assert [len(item["tests"]) for item in surface.status(case)["findings"]] == [2]


def test_a_new_test_is_read_against_the_list_first(case):
    path = case / "tests/semantic/test_a01.py"
    path.write_text(path.read_text() + '\n\ndef test_new(semantic_runtime):\n    semantic_runtime.back("b")\n', encoding="utf-8")
    assert surface.status(case)["findings"][0]["tests"] == ["test_a01::test_new"]
    with pytest.raises(surface.SurfaceError, match="no such"):
        surface.align(case, ["test_gone"])


def test_a_call_the_list_gives_in_words_is_named_and_an_answers_method_is_not():
    head = "| capability | enters |\n|---|---|\n"
    assert surface.unread(head + "| `put(name)` puts a file; `names()` → every name | `outside` |\n") == ["put(name)"]
    assert surface.unread(LIST) == []
    assert surface.unread("| kind | call |\n|---|---|\n| `put(name)` puts | x |\n") == []


def test_an_objects_calls_given_in_the_text_of_its_row_are_named_as_unchecked(case):
    assert "SURFACE-CALLS-IN-TEXT" not in _codes(case)
    _change(case / surface.SURFACE, "| `clock.set`, `clock.advance` | `clock` | `clock.now` |",
            "| `clock` | `clock` | `set(day)`, `advance(days=0)` |")
    (said,) = [one for one in surface.status(case)["findings"] if one["code"] == "SURFACE-CALLS-IN-TEXT"]
    assert said["severity"] == "warning"
    assert said["message"].endswith(": clock.advance, clock.set")
