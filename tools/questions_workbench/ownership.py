"""Shared layer classifier for the shadow and decision.route."""
import json
import re
from pathlib import Path

FILTER = Path(__file__).parent / "shadow_state1" / "filter.md"
UNDECIDED = ("ambiguous", "insufficient_context")
OWNERS = (*range(8), "outside_method", *UNDECIDED)


def without_hints(text: str, keep: bool = False) -> str:
    """The text without what tells its state: decision ids, file names and the
    sentences that name a state. With `keep`, a text that is all such sentences stays."""
    text = re.sub(r"\s+", " ", str(text)).strip()
    text = re.sub(r"\s*\((?:[^()]*\b(?:R0|OR|INV|OQ)-\d+[^()]*)\)", "", text)
    text = re.sub(r"\b0\d_\w+\.(?:md|json):?", "", text)
    sentences = re.split(r"(?<=[.?!;])\s+", text)
    kept = [s for s in sentences if not re.search(r"\bStates? \d|этап", s)]
    text = " ".join(kept if kept or not keep else sentences)
    text = re.sub(r"\b(?:R0|OR|OQ)-\d+\b", "an accepted decision", text)
    return re.sub(r"\bStates? \d( action| actions)?", r"the accepted document\1", text)



def batch_text(items):
    return "ITEMS\n" + "\n".join(json.dumps(item, ensure_ascii=False) for item in items) + "\n"


def parse(answer, expected, *, detailed=False):
    rows = json.loads(answer[answer.index("["):answer.rindex("]") + 1])
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError("expected an array of decisions")
    found = {}
    for row in rows:
        key = row["statement_id"]
        owner = row["owning_state"]
        if isinstance(owner, str) and owner.isdigit():
            owner = int(owner)
        if key in found or type(owner) not in (int, str) or owner not in OWNERS:
            raise ValueError("duplicate or invalid ownership")
        if detailed:
            if row["confidence"] not in ("low", "medium", "high") or not all(
                    isinstance(row.get(k), str) and row[k].strip() for k in ("kind", "normative_reference")):
                raise ValueError("incomplete ownership evidence")
            found[key] = dict(row, owning_state=owner)
        else:
            found[key] = owner
    if set(found) != set(expected):
        raise ValueError("missing or unasked decision")
    return found
