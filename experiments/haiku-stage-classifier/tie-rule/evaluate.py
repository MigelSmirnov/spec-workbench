import json
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent; X = H.parent
R = {r["id"]: r for r in map(json.loads, open(H/"reference.jsonl"))}; D = {d["id"]: d for d in map(json.loads, open(X/"dataset_labeled.jsonl"))}
def load(d, k, r):
    o = {x["statement_id"]: x for b in (1, 2) for x in json.load(open(d/f"{k}{b}.{r}.json"))}; assert set(o) == set(R); return o
B = {r: load(X/"predictions", "c", r) for r in ("r1", "r2")}; N = {r: load(H/"predictions", "t", r) for r in ("r1", "r2")}
s = lambda P, r, i: P[r][i]["owning_state"]
C = [i for i in R if R[i]["difficulty"] == "clear"]; Q = [i for i in R if i not in C]
for name, P in (("C without rule", B), ("C with rule", N)):
    print("\n"+name, "repeat all", sum(s(P,"r1",i)==s(P,"r2",i) for i in R), "borderline", sum(s(P,"r1",i)==s(P,"r2",i) for i in Q), "/", len(Q), "conf", [Counter(P[r][i]["confidence"] for i in R) for r in P])
    for r in P: print(r, "clear", sum(s(P,r,i)==R[i]["before"] for i in C), "/", len(C), "| borderline vs later-owner", sum(s(P,r,i)==R[i]["with_rule"] for i in Q), "/", len(Q), "| vs old ref", sum(s(P,r,i)==R[i]["before"] for i in Q), "| all", sum(s(P,r,i)==R[i]["with_rule"] for i in R))
print("\nCLEAR errors with rule:"); [print(" ", i, "ref", R[i]["before"], "was", s(B,"r1",i), s(B,"r2",i), "now", s(N,"r1",i), s(N,"r2",i), D[i]["statement"][:110]) for i in C if any(s(N,r,i)!=R[i]["before"] for r in N)]
print("\nBORDERLINE not at later owner:"); [print(" ", i, "later", R[i]["with_rule"], "old", R[i]["before"], "alt", D[i]["acceptable_alternatives"], "was", s(B,"r1",i), s(B,"r2",i), "now", s(N,"r1",i), s(N,"r2",i), D[i]["statement"][:110]) for i in Q if any(s(N,r,i)!=R[i]["with_rule"] for r in N)]
print("\nmoved (both runs stable):", [(i, s(B,"r1",i), "->", s(N,"r1",i), R[i]["difficulty"]) for i in R if s(B,"r1",i)==s(B,"r2",i)!=s(N,"r1",i)==s(N,"r2",i)])
print("direction, borderline r1", Counter("same" if s(B,"r1",i)==s(N,"r1",i) else "later" if s(N,"r1",i)>s(B,"r1",i) else "earlier" for i in Q if isinstance(s(B,"r1",i),int) and isinstance(s(N,"r1",i),int)))
