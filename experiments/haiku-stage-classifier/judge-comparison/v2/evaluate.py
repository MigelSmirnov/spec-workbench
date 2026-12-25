import contextlib, io, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
with contextlib.redirect_stdout(io.StringIO()): from evaluate import *
V = Path(__file__).resolve().parent; D = json.load(open(V/"verdicts.json"))["verdicts"]
A["v2"] = {f"R{r}.{j['id']}": j for r in range(1,6) for j in json.load(open(V/f"answers/v{r}.json"))["judgements"]}; assert set(A["v2"]) == set(T)
b2 = lambda t: A["v2"][t]["kind"] in BL["new"]; J = {"old": blk["old"], "new": blk["new"], "v2": b2, "filter+v2": lambda t: b2(t) and not filt(t)}
for n, f in J.items(): print(f"{n:10} blocking", sum(map(f,T)), "own/foreign/disputed", [sum(f(t) for t in T if T[t]["label"]==l) for l in "1FB"], "by round", [sum(f(t) for t in T if T[t]["round"]==r) for r in range(1,6)], "| real gaps caught", f"{sum(f(t) for t in D if D[t]['real_gap'])}/5", "false", f"{sum(f(t) for t in D if not D[t]['real_gap'])}/6")
print("v2 kinds", Counter(j["kind"] for j in A["v2"].values()), "answers", Counter(j["answers"] for t,j in A["v2"].items() if b2(t)))
for t in D: print(t, "real" if D[t]["real_gap"] else "answered", "| old", A["old"][t]["kind"], "| new", A["new"][t]["kind"], "| v2", A["v2"][t]["kind"], A["v2"][t].get("answers"), "|", A["v2"][t]["why"][:150])
print("own, history blocking, v2 not:", [(t, A["v2"][t]["kind"]) for t in T if T[t]["label"]=="1" and hist(t) and not b2(t)])
print("own sent away v2:", [(t, T[t]["topic"][:60]) for t in T if T[t]["label"]=="1" and A["v2"][t]["kind"]=="not_ours"])
print("changed new->v2:", [(t, T[t]["label"], A["new"][t]["kind"], A["v2"][t]["kind"]) for t in T if blk["new"](t)!=b2(t)])
print("foreign blocking v2:", [(t, T[t]["topic"][:70], "FILTERED" if filt(t) else "") for t in T if T[t]["label"]=="F" and b2(t)])
for n, f in (("all", b2), ("after filter", J["filter+v2"])):
    k = lambda t: "contradiction" if A["v2"][t]["kind"]=="contradiction" else A["v2"][t]["answers"]
    print("v2", n, dict(Counter(k(t) for t in T if f(t))), "| hold the round (contradiction+owner) by round", [sum(f(t) and k(t)!="author" for t in T if T[t]["round"]==r) for r in range(1,6)], "labels", dict(Counter(T[t]["label"] for t in T if f(t) and k(t)!="author")))
