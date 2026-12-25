import json, math
from collections import Counter
from pathlib import Path
from route import route
H = Path(__file__).resolve().parent.parent
L = lambda p: [json.loads(l) for l in open(H/p)]
data = {r["id"]: r for r in L("dataset.jsonl")}; ref = {r["id"]: r for r in L("reference.jsonl")}
runs = json.load(open(H/"predictions/runs.json"))["runs"]
def load(m, r):
    out = {}
    for b in (1, 2):
        for x in json.load(open(H/f"predictions/{m}{b}.{r}.json")):
            v = x["owning_state"]
            if isinstance(v, str) and v.isdigit(): x = {**x, "owning_state": int(v)}
            assert x["statement_id"] not in out; out[x["statement_id"]] = x
    assert set(out) == set(data), (m, r, set(data) ^ set(out)); return out
P = {(m, r): load(m, r) for m in "abc" for r in ("r1", "r2")}
def wilson(k, n):
    p, z = k/n, 1.96; c = p+z*z/2/n; h = z*math.sqrt(p*(1-p)/n+z*z/4/n/n); d = 1+z*z/n
    return f"{k}/{n} = {k/n:.0%} [{(c-h)/d:.0%}–{(c+h)/d:.0%}]"
G = lambda i: ref[i]["reference_state"]
ok = lambda i, v: v == G(i); soft = lambda i, v: v == G(i) or v in ref[i]["acceptable_alternatives"]
ids = list(data); clear = [i for i in ids if ref[i]["difficulty"] == "clear"]; bord = [i for i in ids if i not in clear]
S = [i for i in ids if data[i]["source_state"] is not None]
def prem(i, v): return isinstance(v, int) and v > data[i]["source_state"]
def pr(I, p):
    tp = sum(prem(i, G(i)) and prem(i, p[i]["owning_state"]) for i in I); fp = sum(not prem(i, G(i)) and prem(i, p[i]["owning_state"]) for i in I)
    fn = sum(prem(i, G(i)) and not prem(i, p[i]["owning_state"]) for i in I)
    return f"P={tp/(tp+fp):.0%} R={tp/(tp+fn):.0%} tp={tp} fp={fp} fn={fn} n={len(I)}"
for (m, r), p in P.items():
    v = {i: p[i]["owning_state"] for i in ids}
    print(f"\n=== {m.upper()} {r}")
    print("strict all  ", wilson(sum(ok(i, v[i]) for i in ids), 100), "| soft", wilson(sum(soft(i, v[i]) for i in ids), 100))
    print("strict clear", wilson(sum(ok(i, v[i]) for i in clear), len(clear)), "| borderline strict", wilson(sum(ok(i, v[i]) for i in bord), len(bord)))
    print("premature all  ", pr(S, p)); print("premature clear", pr([i for i in S if i in clear], p))
    rt = lambda i, x: route(x, data[i]["source_state"])
    print("route", wilson(sum(rt(i, v[i]) == rt(i, G(i)) for i in S), len(S)))
    ab = [i for i in ids if v[i] in ("ambiguous", "insufficient_context")]; print("ambiguous/insufficient", len(ab), ab)
    s12 = [i for i in ids if G(i) in (1, 2)]; print("S1/S2:", Counter((G(i), v[i]) for i in s12 if True).most_common())
    s12c = [i for i in s12 if i in clear]; print("S1/S2 clear", wilson(sum(ok(i, v[i]) for i in s12c), len(s12c)))
    print("conf", {c: f"{sum(ok(i,v[i]) for i in I)}/{len(I)}" for c in ("high","medium","low") if (I := [i for i in ids if p[i]["confidence"] == c])})
    print("tokens", sum(runs[f"{m}{b}.{r}"]["tokens"] for b in (1,2)), "sec", sum(runs[f"{m}{b}.{r}"]["ms"] for b in (1,2))/1000)
print("\nreproducibility", {m: f"state {sum(P[m,'r1'][i]['owning_state']==P[m,'r2'][i]['owning_state'] for i in ids)}/100, state+kind {sum((P[m,'r1'][i]['owning_state'],P[m,'r1'][i]['kind'])==(P[m,'r2'][i]['owning_state'],P[m,'r2'][i]['kind']) for i in ids)}/100" for m in "abc"})
print("baseline always-2", sum(G(i)==2 for i in ids), "; premature base rate", sum(prem(i,G(i)) for i in S), "/", len(S))
print("\nCLEAR errors (any run of B/C)")
for i in clear:
    row = [P[m, r][i]["owning_state"] for m in "abc" for r in ("r1", "r2")]
    if any(x != G(i) for x in row[2:]): print(i, "src", data[i]["source_state"], "ref", G(i), "A/B/C", row, "|", data[i]["statement"][:110])
with open(H/"dataset_labeled.jsonl", "w") as f:
    for i in ids:
        g = ref[i]; f.write(json.dumps({**data[i], "reference_state": g["reference_state"], "reference_status": g["reference_status"], "reference_basis": g["reference_basis"],
            "difficulty": g["difficulty"], "acceptable_alternatives": g["acceptable_alternatives"],
            "predictions": {f"haiku_{m}": P[m, "r1"][i] for m in "abc"}, "predictions_repeat": {f"haiku_{m}": P[m, "r2"][i] for m in "abc"}}, ensure_ascii=False)+"\n")
