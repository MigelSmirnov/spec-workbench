"""Есть ли сигнал: (1) только правила этапов, без обучения; (2) обучение на примерах. Метки предварительные, не от Haiku."""
import json, re, warnings; warnings.filterwarnings("ignore")
import numpy as np
from collections import Counter
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline, make_union
X = Path(__file__).resolve().parent.parent; L = lambda p: [json.loads(l) for l in open(X/p)]
A = L("dataset_labeled.jsonl"); Q = {q["statement_id"]: q for q in L("state1-replay/questions.jsonl")}
P = {x["statement_id"]: x["owning_state"] for b in (1,2,3) for x in json.load(open(X/f"state1-replay/predictions/q{b}.r1.json"))}
lat = lambda s: not re.search("[а-яё]", s.lower())
brief = re.search(r"BRIEF:START -->\n(.*?)<!-- BRIEF:END", (X/"STAGE_BOUNDARIES.md").read_text(), re.S)[1]
secs = {int(m[1]): re.search(r"- Owns:(.*)", m[2])[1] for m in re.finditer(r"STATE (\d)[^\n]*\n(.*?)(?=\nSTATE \d|\nBOUNDARY)", brief, re.S)}
E = [a for a in A if lat(a["statement"]) and isinstance(a["reference_state"], int)]
v = TfidfVectorizer(sublinear_tf=True, stop_words="english").fit(list(secs.values())+[e["statement"] for e in E])
S = (v.transform([e["statement"] for e in E]) @ v.transform([secs[i] for i in range(8)]).T).toarray()
y = np.array([e["reference_state"] for e in E]); p = S.argmax(1); clear = np.array([e["difficulty"]=="clear" for e in E])
h = np.array([str(e["predictions"]["haiku_b"]["owning_state"])==str(e["reference_state"]) for e in E])
print("1. RULES ONLY, English n", len(y), "word match", round((p==y).mean(),2), "clear", round((p==y)[clear].mean(),2), "| Haiku reading same rules", round(h.mean(),2), "clear", round(h[clear].mean(),2), "borderline", round(h[~clear].mean(),2), "| most common class", round(max(Counter(y).values())/len(y),2), "| zero overlap", int((S.max(1)==0).sum()))
def model(): return make_pipeline(make_union(TfidfVectorizer(sublinear_tf=True, ngram_range=(1,2)), TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5), sublinear_tf=True)), LogisticRegression(C=10, class_weight="balanced", max_iter=3000))
def cv(t, y, g, n=5):
    r = []; votes = np.zeros(len(y))
    for s in range(10):
        o = np.empty(len(y), y.dtype)
        for a, b in StratifiedGroupKFold(n, shuffle=True, random_state=s).split(t, y, g): o[b] = model().fit(t[a], y[a]).predict(t[b])
        r.append(((o==y).mean(), balanced_accuracy_score(y, o))); votes += o==y
    return np.mean(r, 0).round(2), votes/10
n8 = [a for a in A if isinstance(a["reference_state"], int) and a["reference_state"] in (0,1,2)]
t = np.array([a["statement"] for a in n8]); y = np.array([a["reference_state"] for a in n8])
print("\n2. TRAINED 0/1/2, statements n", len(y), Counter(y), "acc/balanced", cv(t, y, np.arange(len(y)))[0], "Haiku B", round(np.mean([a["predictions"]["haiku_b"]["owning_state"]==a["reference_state"] for a in n8]),2))
T = [x for x in L("state1-replay/topics.jsonl") if x["label"] in ("1","F")]
rows = [(Q[q]["statement"], int(x["label"]=="1"), x["topic_id"], x["round"], P[q]==1) for x in T for q in x["questions"]]
t, y, g, r, hk = map(np.array, zip(*rows))
print("\n3. REVIEWER QUESTIONS State 1 vs not, n", len(y), Counter(y), "topics", len(T), "majority", round(max(y.mean(),1-y.mean()),2))
print(" trained, folds by topic: acc/balanced", cv(t, y, g)[0])
o = np.empty(len(y), int)
for k in range(1,6): o[r==k] = model().fit(t[r!=k], y[r!=k]).predict(t[r==k])
print(" trained, leave one round out:", round((o==y).mean(),2), round(balanced_accuracy_score(y,o),2), confusion_matrix(y,o).tolist())
print(" Haiku:", round((hk==y).mean(),2), round(balanced_accuracy_score(y,hk),2), confusion_matrix(y,hk).tolist())
rng=np.random.default_rng(0); null=[cv(t, np.array([dict(zip(sorted(set(g)), z))[i] for i in g]), g)[0][1] for z in [rng.permutation([x["label"]=="1" for x in sorted(T,key=lambda x:x["topic_id"])]).astype(int) for _ in range(20)]]
print(" balanced on shuffled labels: mean", round(np.mean(null),2), "max", max(null))
s2 = [a for a in A if a["reference_state"] in (0,1,2)]
tt = np.array([a["statement"] for a in s2]); ty = np.array([int(a["reference_state"]==1) for a in s2])
o = model().fit(t,y).predict(tt); print(" questions -> statements transfer:", round(balanced_accuracy_score(ty,o),2))
for m in (0.25,0.5,0.75,1.0):
    b=[]
    for s in range(10):
        for a, c in StratifiedGroupKFold(5, shuffle=True, random_state=s).split(t,y,g):
            gs=np.random.default_rng(s).permutation(np.unique(g[a])); k=np.isin(g[a],gs[:int(len(gs)*m)]); 
            if len(set(y[a][k]))>1: b.append(balanced_accuracy_score(y[c], model().fit(t[a][k],y[a][k]).predict(t[c])))
    print("  learning curve", m, round(np.mean(b),2))
