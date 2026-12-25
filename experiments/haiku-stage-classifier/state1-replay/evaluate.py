import json
from collections import Counter
from pathlib import Path
H = Path(__file__).resolve().parent
L = lambda p: [json.loads(l) for l in open(H/p)]
Q = {q["statement_id"]: q for q in L("questions.jsonl")}; T = L("topics.jsonl"); P = {}
for b in (1, 2, 3):
    for x in json.load(open(H/f"predictions/q{b}.r1.json")): assert x["statement_id"] not in P; P[x["statement_id"]] = x
assert set(P) == set(Q)
st = lambda q: P[q]["owning_state"]
gone = lambda q: st(q) == "outside_method" or (isinstance(st(q), int) and st(q) > 1)
print("states", Counter(str(st(q)) for q in Q), "conf", Counter(P[q]["confidence"] for q in Q))
BLOCK = ("consequential_gap", "contradiction", "standard_violation")
def rep(name, f):
    J = [t for t in T if t["label"]]; allg = lambda t: all(f(q) for q in t["questions"]); anyg = lambda t: any(f(q) for q in t["questions"])
    print(f"\n== {name}: questions removed {sum(map(f,Q))}/213")
    print(" topics fully removed", sum(map(allg,T)), "/117; judged", sum(map(allg,J)), "/92; partly", sum(anyg(t) and not allg(t) for t in J))
    bl = [t for t in J if t["judge_kind"] in BLOCK]; print(" blocking topics removed", sum(map(allg, bl)), "/", len(bl), {r: f"{sum(allg(t) for t in bl if t['round']==r)}/{sum(t['round']==r for t in bl)}" for r in range(1,6)})
    for lab in "1FBO": I = [t for t in J if t["label"]==lab]; print(f" label {lab}: removed {sum(map(allg,I))}/{len(I)}")
    I = [t for t in J if t["carried_to"] or t["judge_later_state"]]; print(" carried/later by history: removed", sum(map(allg,I)), "/", len(I))
    I = [t for t in J if t["disposition"]=="fixed"]; print(" fixed by author in State 1: removed", sum(map(allg,I)), "/", len(I), Counter(t["label"] for t in I if allg(t)))
    return allg
A = rep("any later state", gone)
rep("later and high confidence", lambda q: gone(q) and P[q]["confidence"]=="high")
print("\nLOST label 1:"); [print(" ", t["topic_id"], t["judge_kind"], t["disposition"], [(st(q),P[q]["confidence"]) for q in t["questions"]], t["topic"]) for t in T if t["label"]=="1" and A(t)]
print("LEFT label F:"); [print(" ", t["topic_id"], t["judge_kind"], t["disposition"], [st(q) for q in t["questions"]], t["topic"]) for t in T if t["label"]=="F" and not A(t)]
m = [t for t in T if len(t["questions"])>1]; print("topics with mixed verdicts", sum(len({gone(q) for q in t["questions"]})>1 for t in m), "/", len(m))
out = lambda q: st(q) not in (1, "ambiguous", "insufficient_context")
A2 = rep("FORWARD + RETURN + OUTSIDE", out)
print("LOST label 1:", [(t["topic_id"], t["topic"]) for t in T if t["label"]=="1" and A2(t)])
print("questions of label-1 topics removed:", [(q, st(q), Q[q]["statement"][:110]) for t in T if t["label"]=="1" for q in t["questions"] if out(q)], "of", sum(len(t["questions"]) for t in T if t["label"]=="1"))
bl = [t for t in T if t["judge_kind"] in BLOCK]
print("ceiling, blocking by label", Counter(t["label"] for t in bl), "by round", {r: dict(Counter(t["label"] for t in bl if t["round"]==r)) for r in range(1,6)})
print("left after filter by round", {r: sum(not A2(t) for t in bl if t["round"]==r) for r in range(1,6)})
print("left topics by label", Counter(t["label"] for t in bl if not A2(t)))
print("judged_later by judge on label F:", sum(t["judge_kind"]=="later_state" for t in T if t["label"]=="F"), "/", sum(t["label"]=="F" for t in T))
