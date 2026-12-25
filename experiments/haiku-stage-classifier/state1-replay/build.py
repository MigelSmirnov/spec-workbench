"""Все 213 вопросов ревьюеров State 1 (раунды 1-5): слепые входы и предварительная разметка тем.
Разметка записана ДО запуска Haiku. 1 = место в State 1, F = чужой этап, B = спорно, O = вне методологии."""
import json, random, re, subprocess
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
C = "107b3f33677686aeb5ccfc3251b0e8983b9ae58d"; B = "examples/presupro/questions/state1"
LAB = {1: "B B 1 1 1 B 1 1 F 1 1 1 F 1 1 1 1 B 1 F F 1 1 1 1 F 1 B B 1 O".split(),
       2: "1 1 B F F B 1 1 1 F".split(),
       3: "1 1 1 F F 1 1 B F F B 1 F B".split(),
       4: "B F B F F 1 B B B F F 1 F B F 1 F F F B 1 1 B B".split(),
       5: "F B F F F F B F F 1 1 F 1".split()}
show = lambda p: json.loads(subprocess.run(["git","show",f"{C}:{p}"],capture_output=True,text=True,check=True).stdout)
def scrub(s, keep_one=False):
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*\((?:[^()]*\b(?:R0|OR|INV|OQ)-\d+[^()]*)\)", "", s); s = re.sub(r"\b0\d_\w+\.(?:md|json):?", "", s)
    parts = re.split(r"(?<=[.?!;])\s+", s); keep = [p for p in parts if not re.search(r"\bStates? \d|этап", p)]
    s = " ".join(keep) if keep or not keep_one else " ".join(parts)
    return re.sub(r"\bStates? \d( action| actions)?", r"the accepted document\1", re.sub(r"\b(?:R0|OR|OQ)-\d+\b", "an accepted decision", s))
topics, items = [], []
for r in range(1, 6):
    s = show(f"{B}/round-{r:02}/summary.json"); disp = {x["topic"]: x for x in show(f"{B}/round-{r:02}/dispositions.json")["dispositions"]}
    revs = [show(f"{B}/round-{r:02}/review-{k}.json")["open_points"] for k in (1, 2, 3)]
    judged = [t for t in s["topics"] if t.get("id")]; assert len(judged) == len(LAB[r]), (r, len(judged), len(LAB[r]))
    for n, t in enumerate(s["topics"]):
        tid = f"R{r}." + (t.get("id") or f"U{n}"); d = disp.get(t.get("id")) or {}
        topics.append({"topic_id": tid, "round": r, "topic": t["topic"], "judge_kind": (t.get("judgement") or {}).get("kind"),
            "judge_later_state": (t.get("judgement") or {}).get("later_state"), "disposition": d.get("disposition"), "carried_to": d.get("to"),
            "label": LAB[r][judged.index(t)] if t.get("id") else None, "label_status": "provisional, LLM, before the Haiku run", "questions": []})
        for m in t["members"]:
            p = revs[int(m[1])-1][int(m[3:])]
            items.append((topics[-1], f"round-{r:02}/{m}", p))
random.Random(77).shuffle(items); rows = []
for n, (t, src, p) in enumerate(items, 1):
    i = f"Q-{n:03}"; t["questions"].append(i)
    rows.append({"statement_id": i, "source": src, "original": p["question"], "statement": scrub(p["question"], True), "surrounding_text": scrub(f"{p['subject']}. {p['text']}")[:700]})
(H/"topics.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False)+"\n" for t in topics))
(H/"questions.jsonl").write_text("".join(json.dumps(q, ensure_ascii=False)+"\n" for q in rows))
rd = lambda p: (X/"prompts"/p).read_text()
brief = "DESIGN STATES\n\n" + re.search(r"<!-- BRIEF:START -->\n(.*?)<!-- BRIEF:END -->", (X/"STAGE_BOUNDARIES.md").read_text(), re.S)[1]
for b in range(3):
    (H/f"inputs/q{b+1}.md").write_text(rd("common.md")+"\nsurrounding_text is given only to understand the statement; classify the statement, not the surrounding text.\n\n"+brief+"\n"+rd("output.md")+
        "\nITEMS\n"+"\n".join(json.dumps({k: q[k] for k in ("statement_id","statement","surrounding_text")}, ensure_ascii=False) for q in rows[b*71:(b+1)*71])+"\n")
from collections import Counter
print(len(rows), Counter(t["label"] for t in topics), Counter((t["label"], t["disposition"]) for t in topics))
