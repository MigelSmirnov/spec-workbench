"""Те же входы режима C плюс правило старшинства (владелец принял 25.12.2026 для проверки). Эталон пограничных = самый поздний допустимый этап."""
import json
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
RULE = """TIE RULE
When, after the boundaries above, a statement or question really fits two or more states, the LATER of them owns it; the earlier state only mentions it. Do not answer "ambiguous" then. The rule applies only when both really fit: what fits one state stays there, however important its consequences for later states.

"""
for b in (1, 2):
    s = (X/f"prompts/rendered/c{b}.md").read_text(); assert s.count("\nOUTPUT\n") == 1
    (H/f"inputs/t{b}.md").write_text(s.replace("\nOUTPUT\n", "\n"+RULE+"OUTPUT\n"))
n = 0
with open(H/"reference.jsonl", "w") as f:
    for l in open(X/"reference.jsonl"):
        r = json.loads(l); alt = [a for a in r["acceptable_alternatives"] if isinstance(a, int)]
        new = max([r["reference_state"], *alt]) if alt else r["reference_state"]; n += new != r["reference_state"]
        f.write(json.dumps({"id": r["id"], "difficulty": r["difficulty"], "before": r["reference_state"], "with_rule": new, "basis": r["reference_basis"]}, ensure_ascii=False)+"\n")
print("reference changed by the rule:", n)
