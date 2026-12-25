"""Выучила границу или темы проекта? Признаки и разбиение по крупным темам."""
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from check import *
from sklearn.cluster import AgglomerativeClustering
w = make_pipeline(TfidfVectorizer(sublinear_tf=True, stop_words="english", min_df=3), LogisticRegression(C=10, class_weight="balanced", max_iter=3000)).fit(t, y)
f = w[0].get_feature_names_out(); c = w[1].coef_[0]; i = c.argsort()
print("-> not State 1:", list(f[i[:14]])); print("-> State 1:", list(f[i[::-1][:14]]))
names = {x["topic_id"]: x["topic"] for x in T}; ids = sorted(names); Z = TfidfVectorizer(sublinear_tf=True, stop_words="english").fit_transform([names[k]+" "+" ".join(t[g==k]) for k in ids]).toarray()
for k in (30, 20, 12):
    lab = dict(zip(ids, AgglomerativeClustering(k, metric="cosine", linkage="average").fit_predict(Z))); G2 = np.array([lab[a] for a in g])
    o = np.empty(len(y), int)
    for z in set(G2): o[G2==z] = model().fit(t[G2!=z], y[G2!=z]).predict(t[G2==z])
    print("themes", k, "largest", max(Counter(G2).values()), "leave-one-theme-out balanced", round(balanced_accuracy_score(y, o), 2), "acc", round((o==y).mean(), 2))
o = model().fit(tt, ty).predict(t); print("statements -> questions", round(balanced_accuracy_score(y, o), 2))
m = model().fit(t, y); mig = np.array([bool(re.search(r"mov(e|ed|ing)\b|migrat|legacy", s.lower())) for s in t]); print("migration questions", mig.sum(), "native share", round(y[mig].mean(), 2), "others", round(y[~mig].mean(), 2))
