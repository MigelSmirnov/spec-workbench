import json
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
Q = {q["statement_id"]: q for q in map(json.loads, open(X/"state1-replay/questions.jsonl"))}; T = [t for t in map(json.loads, open(X/"state1-replay/topics.jsonl")) if t["label"]]
def load(d, k, r):
    o = {x["statement_id"]: x["owning_state"] for b in (1,2,3) for x in json.load(open(d/f"{k}{b}.{r}.json"))}; assert set(o)==set(Q); return o
V = {"before": load(X/"state1-replay/predictions","q","r1"), "lines r1": load(H/"predictions","p","r1"), "lines r2": load(H/"predictions","p","r2")}
BL = ("consequential_gap","contradiction","standard_violation"); OUT = lambda v: v not in (1,"ambiguous","insufficient_context")
gone = lambda V, t: all(OUT(V[q]) for q in t["questions"])
for n, P in V.items():
    b = [t for t in T if t["judge_kind"] in BL]
    print(f"{n:9} questions out {sum(OUT(v) for v in P.values())}/213 | topics out: own {sum(gone(P,t) for t in T if t['label']=='1')}/38 foreign {sum(gone(P,t) for t in T if t['label']=='F')}/31 disputed {sum(gone(P,t) for t in T if t['label']=='B')}/22 | blocking out {sum(gone(P,t) for t in b)}/65, left by round", [sum(not gone(P,t) for t in b if t["round"]==r) for r in range(1,6)], "| own questions out", sum(OUT(P[q]) for t in T if t["label"]=="1" for q in t["questions"]), "/78")
print("repeat", sum(V["lines r1"][q]==V["lines r2"][q] for q in Q), "/213")
for lab in ("1","F","B"):
    print("\nchanged", lab); [print(" ", t["topic_id"], t["judge_kind"], [V["before"][q] for q in t["questions"]], [V["lines r1"][q] for q in t["questions"]], [V["lines r2"][q] for q in t["questions"]], t["topic"][:95]) for t in T if t["label"]==lab and len({gone(P,t) for P in V.values()})>1]
print("\nforeign still in:", [(t["topic_id"], t["topic"][:80]) for t in T if t["label"]=="F" and not gone(V["lines r1"],t) and not gone(V["lines r2"],t)])
print("\nMAJORITY (ties stay in the round)")
maj = lambda P, t: 2*sum(OUT(P[q]) for q in t["questions"]) > len(t["questions"])
for n, P in V.items():
    b = [t for t in T if t["judge_kind"] in BL]
    print(f"{n:9}", {l: f"{sum(maj(P,t) for t in T if t['label']==l)}/{sum(t['label']==l for t in T)}" for l in "1FB"}, "blocking out", sum(maj(P,t) for t in b), "left by round", [sum(not maj(P,t) for t in b if t["round"]==r) for r in range(1,6)], "own lost", [t["topic_id"] for t in T if t["label"]=="1" and maj(P,t)])
