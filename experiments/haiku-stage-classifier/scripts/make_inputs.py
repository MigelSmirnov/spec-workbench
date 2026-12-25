"""Собирает самодостаточные входы Haiku: режим × пакет. Ни эталона, ни источника, ни этапа происхождения."""
import json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
rd = lambda p: (H/"prompts"/p).read_text()
rows = [json.loads(l) for l in open(H/"dataset.jsonl")]
brief = re.search(r"<!-- BRIEF:START -->\n(.*?)<!-- BRIEF:END -->", (H/"STAGE_BOUNDARIES.md").read_text(), re.S)[1]
brief = "DESIGN STATES\n\n" + brief
for mode in "abc":
    for b in (1, 2):
        part = rows[(b-1)*50:b*50]
        items = [{"statement_id": r["id"], "statement": r["statement"], **({"surrounding_text": r["context"]} if mode == "c" else {})} for r in part]
        extra = "\nsurrounding_text is given only to understand the statement; classify the statement, not the surrounding text.\n" if mode == "c" else ""
        (OUT/f"{mode}{b}.md").write_text(rd("common.md")+extra+"\n"+(rd("states_a.md") if mode == "a" else brief)+"\n"+rd("output.md")+
            "\nITEMS\n"+"\n".join(json.dumps(i, ensure_ascii=False) for i in items)+"\n")
seg = [json.loads(l) for l in open(H/"segmentation.jsonl")]
(OUT/"seg.md").write_text(rd("segment.md")+"\nPASSAGES\n"+"\n".join(json.dumps({"passage_id": s["id"], "text": s["text"]}, ensure_ascii=False) for s in seg)+"\n")
