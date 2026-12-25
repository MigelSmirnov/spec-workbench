"""Входы state1-replay плюс пять строк из proposal.json. Правило старшинства в промпт не входит: модели оно не помогает."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
lines = "".join(f"- {c['case']}: {c['owner']}\n" for c in json.load(open(H/"proposal.json"))["boundary_cases_add"])
last = "- initial value of a fact: a field default is 6; an initial status belongs to the lifecycle (1); a value set by policy is 2\n"
for b in (1, 2, 3):
    s = (X/f"state1-replay/inputs/q{b}.md").read_text(); assert s.count(last) == 1
    (H/f"inputs/p{b}.md").write_text(s.replace(last, last+lines))
print(lines)
