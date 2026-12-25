import json, re
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
T = {t["topic_id"]: t for t in map(json.loads, open(X/"state1-replay/topics.jsonl")) if t["label"]}
P = {}
for b in (1, 2, 3):
    for x in json.load(open(X/f"state1-replay/predictions/q{b}.r1.json")): P[x["statement_id"]] = x["owning_state"]
filt = lambda t: all(P[q] not in (1, "ambiguous", "insufficient_context") for q in T[t]["questions"])
A = {}
for k in ("old", "new"):
    A[k] = {}
    for r in range(1, 6):
        d = json.loads((H/f"answers/{k}{r}.json").read_text())
        for j in d["judgements"]: assert f"R{r}.{j['id']}" not in A[k]; A[k][f"R{r}.{j['id']}"] = j
    assert set(A[k]) == set(T), (k, set(T) ^ set(A[k]))
BL = {"old": ("contradiction", "consequential_gap", "standard_violation"), "new": ("contradiction", "missing")}
AWAY = {"old": "later_state", "new": "not_ours"}
hist = lambda t: T[t]["judge_kind"] in BL["old"]
blk = {k: (lambda t, k=k: A[k][t]["kind"] in BL[k]) for k in A}
cols = {"history gpt-5.6-sol": hist, "old": blk["old"], "new": blk["new"], "filter+old": lambda t: blk["old"](t) and not filt(t), "filter+new": lambda t: blk["new"](t) and not filt(t)}
for k in A: print(k, Counter(A[k][t]["kind"] for t in T), {l: dict(Counter(A[k][t]["kind"] for t in T if T[t]["label"] == l)) for l in "1FBO"})
print("\nBLOCKING", "all 1 F B O | by round | of label F, n=31")
for n, f in cols.items(): print(f"{n:20}", sum(map(f, T)), [sum(f(t) for t in T if T[t]["label"] == l) for l in "1FBO"], [sum(f(t) for t in T if T[t]["round"] == r) for r in range(1, 6)])
for k in A: print(k, "sent away: label F", sum(A[k][t]["kind"] == AWAY[k] for t in T if T[t]["label"] == "F"), "/31; label 1", [(t, T[t]["topic"][:70], T[t]["disposition"], A[k][t].get("why", "")[:200]) for t in T if T[t]["label"] == "1" and A[k][t]["kind"] == AWAY[k]])
own = [t for t in T if T[t]["label"] == "1"]
print("\nlabel 1: old blocking & new not", [(t, A["new"][t]["kind"], T[t]["judge_kind"], T[t]["topic"][:60]) for t in own if blk["old"](t) and not blk["new"](t)])
print("label 1: history blocking & new not", [(t, A["new"][t]["kind"], T[t]["topic"][:60]) for t in own if hist(t) and not blk["new"](t)])
print("label 1: history blocking & old not", [(t, A["old"][t]["kind"], T[t]["topic"][:60]) for t in own if hist(t) and not blk["old"](t)])
print("label F still blocking in new:", [(t, A["new"][t]["changes"], T[t]["topic"][:70], "FILTERED" if filt(t) else "") for t in T if T[t]["label"] == "F" and blk["new"](t)])
print("new missing answers", Counter(A["new"][t]["answers"] for t in T if A["new"][t]["kind"] == "missing"), {l: dict(Counter(A["new"][t]["answers"] for t in T if A["new"][t]["kind"] == "missing" and T[t]["label"] == l)) for l in "1FB"})
print("owner questions", [(t, T[t]["topic"][:80]) for t in T if A["new"][t]["kind"] == "missing" and A["new"][t]["answers"] == "owner"])
n = lambda s: re.sub(r"\s+", " ", re.sub(r"[`*]", "", s)).strip()
for k in A:
    q = [(x, r) for t in T for r in [T[t]["round"]] for x in A[k][t].get("quotes", []) if x]
    txt = {r: n((H/f"inputs/{k}{r}.md").read_text().split("=== TOPICS TO JUDGE")[0]) for r in range(1, 6)}
    print(k, "quotes verbatim", sum(n(x) in txt[r] for x, r in q), "/", len(q), "answer chars", sum((H/f"answers/{k}{r}.json").stat().st_size for r in range(1, 6)))
for l in "1F": print("paired label", l, "blocked only by old", [t for t in T if T[t]["label"]==l and blk["old"](t) and not blk["new"](t)], "only by new", [t for t in T if T[t]["label"]==l and blk["new"](t) and not blk["old"](t)])
print("label 1, history blocking, both judges 'answered'", sum(hist(t) and A["old"][t]["kind"]==A["new"][t]["kind"]=="answered" for t in own))
