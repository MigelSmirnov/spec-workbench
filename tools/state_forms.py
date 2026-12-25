"""The written form each of States 0-5 is read in, and what a text that misses it looks like.

The tools find a state's items by their headings. A text without them is not refused by its parser, it is
not seen: PresuPro's frame stood unseen for two weeks, and State 3 and 4 answered "author it" about a file
that was there. Here a document that belongs to a state and holds none of its items is a finding, and so is
a heading that was meant as an item and is not read as one.

``state_forms_examples/stateN.md`` shows the form of State N. The examples are one small product, and the
tests pass them through the gates one after another, so an example cannot differ from what the gates read.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

EXAMPLES = Path(__file__).resolve().parent / "state_forms_examples"
TITLE = re.compile(r"^#\s+State\s+(\d+)\b", re.IGNORECASE)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
IDENT = r"[a-z][a-z0-9_]*"

# file: the name to write; names: the files a case keeps the state in; item: the heading that is read, as
# written and as a pattern; meant: a level-two heading that was meant as an item
FORMS: dict[int, dict[str, Any]] = {
    1: {"file": "01_models.md", "names": ("01_models*.md", "10_*.md"), "item": "## Model M01 — Name",
        "read": re.compile(r"^model\b.*\bM\d+\b", re.IGNORECASE), "meant": re.compile(r"^(model\b|M\d+\b)", re.I)},
    2: {"file": "02_rules.md", "names": ("02_rules*.md", "20_*.md"), "item": "## Accepted decision A1 — what is decided",
        "read": re.compile(r"\baccepted decision\b|(?=.*\bA\d+\b)(?=.*(decision|accepted))", re.IGNORECASE),
        "meant": re.compile(r"^A\d+\b")},
    3: {"file": "30_modules.md", "names": ("30_*.md",), "item": "## `module_name`",
        "read": re.compile(rf"^`{IDENT}`$"), "meant": re.compile(rf"^(`?module:.+|{IDENT}_{IDENT}|`{IDENT}`.+)$")},
    4: {"file": "40_flows.md", "names": ("40_*.md",), "item": "## `flow:flow_name`",
        "read": re.compile(rf"^`flow:{IDENT}`$"), "meant": re.compile(r"^`?flow\b", re.IGNORECASE)},
    5: {"file": "50_public_apis.md", "names": ("50_*.md",), "item": "## `public_op:module_name.operation_name`",
        "read": re.compile(rf"^`public_op:{IDENT}\.{IDENT}`$"), "meant": re.compile(r"^`?public_op\b", re.IGNORECASE)},
}


def _headings(path: Path) -> list[tuple[int, int, str]]:
    found, fenced = [], False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and (match := HEADING.match(line)):
            found.append((number, len(match.group(1)), match.group(2)))
    return found


def _titled(path: Path) -> int | None:
    """The state the document's own title names."""
    first = next((f"{'#' * level} {title}" for _, level, title in _headings(path)), "")
    match = TITLE.match(first)
    return int(match.group(1)) if match else None


def documents(case: Path, state: int) -> list[Path]:
    """The case's own documents of a state: by the title they carry, else by the name they are kept under."""
    names = {path for pattern in FORMS[state]["names"] for path in case.glob(pattern)}
    return [path for path in sorted(case.glob("*.md")) if path.is_file()
            and (_titled(path) == state or (path in names and _titled(path) is None))]


def _finding(code: str, message: str, path: Path, line: int) -> dict[str, Any]:
    return {"severity": "error", "code": code, "message": message, "source": {"path": path.name, "line": line}}


def check(case: Path, state: int) -> list[dict[str, Any]]:
    """What keeps the tools from seeing the state's text; empty when there is no text yet."""
    form, found, findings, items = FORMS[state], documents(case, state), [], 0
    example = f"tools/{EXAMPLES.name}/state{state}.md"
    for path in found:
        if _titled(path) != state:
            findings.append(_finding("STATE-TITLE", f"{path.name} is named as a State {state} document but its first "
                                     f"heading is not '# State {state} — <title>': the tools do not read it.", path, 1))
        for line, level, title in _headings(path):
            if form["read"].search(title) and (level == 2 or state in (1, 2)):
                items += 1
            elif level == 2 and form["meant"].search(title):
                findings.append(_finding("STATE-ITEM-UNREAD", f"'## {title}' is not read as an item of State {state}. "
                                         f"Write the heading as '{form['item']}'.", path, line))
    if found and not items:
        findings.append(_finding("STATE-NO-ITEM", f"State {state} has a text and the tools see nothing in it: no "
                                 f"heading reads '{form['item']}'. Rewrite it in the form of {example}; move working "
                                 "papers to sources/.", found[0], 1))
    return findings


def example(state: int | None) -> dict[str, str] | None:
    """Where the form of a state is shown, and the example itself."""
    path = EXAMPLES / f"state{state}.md"
    if not path.is_file():
        return None
    return {"file": FORMS[state]["file"] if state in FORMS else "00_product.md",
            "example": f"tools/{EXAMPLES.name}/{path.name}", "text": path.read_text(encoding="utf-8")}
