"""Рабочие фильтры и разбор ошибок маршрутизации (ретроспективно, на той же выборке)."""
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from evaluate import *
st = lambda m, r, i: P[m, r][i]["owning_state"]; hi = lambda m, r, i: P[m, r][i]["confidence"] == "high"
F = {"C r1 high": lambda i: hi("c","r1",i),
     "C r1=r2": lambda i: st("c","r1",i)==st("c","r2",i),
     "C r1=r2, both high": lambda i: st("c","r1",i)==st("c","r2",i) and hi("c","r1",i) and hi("c","r2",i),
     "B r1=C r1": lambda i: st("b","r1",i)==st("c","r1",i),
     "B=C in all 4 runs": lambda i: len({st(m,r,i) for m in "bc" for r in ("r1","r2")})==1}
for n, f in F.items():
    I = [i for i in ids if f(i)]; J = [i for i in S if f(i)]; fw = [i for i in J if prem(i, st("c","r1",i))]
    print(f"{n}: coverage {len(I)}, strict {wilson(sum(ok(i,st('c','r1',i)) for i in I),len(I))}, soft {sum(soft(i,st('c','r1',i)) for i in I)}/{len(I)}; FORWARD {len(fw)}, true {sum(prem(i,G(i)) for i in fw)}, recall {sum(prem(i,G(i)) for i in fw)}/{sum(prem(i,G(i)) for i in S)}")
print("\nper reference state, C r1:", {str(s): f"{sum(ok(i,st('c','r1',i)) for i in ids if G(i)==s)}/{sum(G(i)==s for i in ids)}" for s in [0,1,2,3,4,5,6,7,"outside_method"]})
print("by origin C r1:", {o: f"{sum(ok(i,st('c','r1',i)) for i in ids if data[i]['origin']==o)}/{sum(data[i]['origin']==o for i in ids)}" for o in ("document","reviewer_question")})
print("\nC r1 all disagreements")
for i in ids:
    if not ok(i, st("c","r1",i)): print(i, "src", data[i]["source_state"], "ref", G(i), "alt", ref[i]["acceptable_alternatives"], "B", st("b","r1",i), st("b","r2",i), "C", st("c","r1",i), st("c","r2",i), P["c","r1"][i]["confidence"], "|", data[i]["statement"][:120])
