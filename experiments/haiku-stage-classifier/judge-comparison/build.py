"""Входы двух судей на одних и тех же темах и текстах. old = инструкция из кода Workbench (State 1), new = new_prompt.md."""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[2]; sys.path.insert(0, str(R/"tools"))
from questions_workbench import documents, prompts
from questions_workbench.service import _has_witness
C = "107b3f33677686aeb5ccfc3251b0e8983b9ae58d"; B = "examples/presupro/questions/state1"
AT = {1: "f9644063 f9644063", 2: "72596501 72596501", 3: "72596501 b19f117f", 4: "a135b4f2 a135b4f2", 5: "b51327a9 b51327a9"}
show = lambda c, p: subprocess.run(["git","-C",str(R),"show",f"{c}:{p}"],capture_output=True,text=True,check=True).stdout
std = prompts.standard_text(documents.standard_sections(1)); scope = documents.question_scope(1)
old = prompts.judge_instruction(1, False, scope=scope, witness=True, standard=bool(std), requirement=documents.gap_needs_requirement(1))
new = (H/"new_prompt.md").read_text().strip()
for r, cs in AT.items():
    a, b = cs.split(); s = json.loads(show(C, f"{B}/round-{r:02}/summary.json"))
    revs = [json.loads(show(C, f"{B}/round-{r:02}/review-{k}.json"))["open_points"] for k in (1, 2, 3)]
    text = prompts.ask_input([(0, "00_product.md", show(a, "examples/presupro/00_product.md")), (1, "01_models.md", show(b, "examples/presupro/01_models.md"))])
    items = []
    for t in s["topics"]:
        if t.get("id"):
            ps = [revs[int(m[1])-1][int(m[3:])] for m in t["members"]]
            items.append({"id": t["id"], "topic": t["topic"], "points": [f"{p.get('text','')} -> {p.get('question','')}"
                + (f" | breaks SPEC_STANDARD §{p.get('section','')}: {p['rule']}" if p.get("rule") else "")
                + (f" | reviewer's witness: {json.dumps(p['witness'], ensure_ascii=False)}" if _has_witness(p) else "") for p in ps]})
    (H/f"inputs/old{r}.md").write_text(old + "\n\n" + prompts.judge_input(text, items, None, None, None, std or None))
    (H/f"inputs/new{r}.md").write_text(new + "\n\n" + prompts.judge_input(text, items, None))
    print(r, len(items), *(len((H/f"inputs/{k}{r}.md").read_text()) for k in ("old", "new")))
print("instruction chars old", len(old), "+ standard", len(std), "new", len(new))
