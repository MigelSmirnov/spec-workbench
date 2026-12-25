import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from evaluate import *
def lf(r):
    o = {x["statement_id"]: x["fits"] if isinstance(x["fits"], list) else [x["fits"]] for b in (1,2) for x in json.load(open(H/f"predictions/f{b}.{r}.json"))}; assert set(o)==set(R)
    return o
F = {r: lf(r) for r in ("r1","r2")}
own = lambda r, i: max((x for x in F[r][i] if isinstance(x, int)), default=F[r][i][0])
fw = lambda v, i: isinstance(v, int) and D[i]["source_state"] is not None and v > D[i]["source_state"]
S = [i for i in R if D[i]["source_state"] is not None]
def line(n, g):
    for r in ("r1","r2"):
        tp = sum(fw(g(r,i),i) and fw(R[i]["with_rule"],i) for i in S); p = sum(fw(g(r,i),i) for i in S); t = sum(fw(R[i]["with_rule"],i) for i in S)
        print(f"{n:16}", r, "clear", sum(g(r,i)==R[i]["before"] for i in C), "/59 | borderline", sum(g(r,i)==R[i]["with_rule"] for i in Q), "/41 | all", sum(g(r,i)==R[i]["with_rule"] for i in R), f"| FORWARD P {tp}/{p}={tp/p:.0%} R {tp}/{t}={tp/t:.0%}")
    print(f"{'':16} repeat all", sum(g("r1",i)==g("r2",i) for i in R), "borderline", sum(g("r1",i)==g("r2",i) for i in Q))
line("no rule", lambda r,i: s(B,r,i)); line("rule in prompt", lambda r,i: s(N,r,i)); line("list + code", own)
for r in F: print(r, "listed 2+: clear", sum(len(F[r][i])>1 for i in C), "/59 borderline", sum(len(F[r][i])>1 for i in Q), "/41; ref+alts all covered in borderline", sum(set([R[i]["before"]]+D[i]["acceptable_alternatives"])<=set(F[r][i]) for i in Q))
print("same list both runs", sum(sorted(map(str,F["r1"][i]))==sorted(map(str,F["r2"][i])) for i in R))
fl = lambda r,i: len(F[r][i])>1; print("2+ flag = REVIEW: accuracy where one state listed", {r: f"{sum(own(r,i)==R[i]['with_rule'] for i in R if not fl(r,i))}/{sum(not fl(r,i) for i in R)}" for r in F})
print("CLEAR errors"); [print(" ", i, R[i]["before"], F["r1"][i], F["r2"][i], D[i]["statement"][:100]) for i in C if any(own(r,i)!=R[i]["before"] for r in F)]
print("BORDERLINE misses both runs"); [print(" ", i, "later", R[i]["with_rule"], F["r1"][i], F["r2"][i], D[i]["statement"][:100]) for i in Q if all(own(r,i)!=R[i]["with_rule"] for r in F)]
print("no rule, missed violations:"); [print(" ", i, "src", D[i]["source_state"], "later", R[i]["with_rule"], s(B,"r1",i), s(B,"r2",i), D[i]["statement"][:110]) for i in S if fw(R[i]["with_rule"],i) and not all(fw(s(B,r,i),i) for r in B)]
print("false flags:", [(i, D[i]["statement"][:90]) for i in S if any(fw(s(B,r,i),i) for r in B) and not fw(R[i]["with_rule"],i)])
print("route correct State0-2 docs, old answers:", {r: sum((fw(s(B,r,i),i))==fw(R[i]["with_rule"],i) for i in S) for r in B}, "/", len(S))
