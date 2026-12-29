"""Classification: will a product sell next month? (1 = yes, 0 = no). Same features and time split as train.py."""
import joblib, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.metrics import precision_recall_fscore_support, accuracy_score, confusion_matrix
import ml, store
from train import table, T

def score(y, p):
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, average="macro", zero_division=0)
    cls = precision_recall_fscore_support(y, p, labels=[0, 1], average=None, zero_division=0)
    return {"accuracy": float(accuracy_score(y, p)), "precision": float(pr), "recall": float(rc), "f1": float(f1),
            "matrix": confusion_matrix(y, p, labels=[0, 1]).tolist(),
            "report": [{"class": n, "precision": round(float(cls[0][k]), 2), "recall": round(float(cls[1][k]), 2),
                        "f1": round(float(cls[2][k]), 2), "support": int(cls[3][k])} for k, n in enumerate(["No sale", "Sale"])]}
def run(end, ts):
    (Xtr, rtr), (Xte, rte) = table(range(6, end)), table(ts)
    prep = lambda m: make_pipeline(FunctionTransformer(ml.symlog), StandardScaler(), m)
    models = {"Decision Tree": DecisionTreeClassifier(max_depth=6, random_state=42), "KNN": prep(KNeighborsClassifier(25)),
              "Logistic Regression": prep(LogisticRegression(max_iter=500)),
              "Random Forest": RandomForestClassifier(80, max_depth=10, min_samples_leaf=5, random_state=42)}
    scores = {"Baseline (same as last month)": score(rte > 0, Xte.lag1 > 0)}
    for n, m in models.items():
        scores[n] = score(rte > 0, m.fit(Xtr, rtr > 0).predict(Xte))
    return models, scores, len(Xtr), len(Xte)

_, val, *_ = run(T - 6, range(T - 6, T - 3))
models, test, n_train, n_test = run(T - 3, range(T - 3, T))
info = {"best": max(models, key=lambda n: val[n]["f1"]), "test": test, "train_rows": n_train, "test_rows": n_test}
joblib.dump({"models": models, "info": info}, store.ROOT / "data/clf.joblib", compress=3)
for n, s in test.items(): print(f"{n:32} accuracy {s['accuracy']:.3f}  f1 {s['f1']:.3f}")
