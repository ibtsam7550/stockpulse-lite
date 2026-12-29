import joblib, numpy as np, pandas as pd
from sklearn.linear_model import LinearRegression, Ridge, HuberRegressor
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor, VotingRegressor
from sklearn.compose import TransformedTargetRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import ml, store

R, U = ml.matrices(store.items); T = R.shape[1]
def table(ts):
    parts = [ml.features(R, U, t) for t in ts]
    return pd.concat(parts), np.concatenate([R.iloc[:, t].loc[p.index].values for t, p in zip(ts, parts)])
def models():
    log = lambda m: TransformedTargetRegressor(make_pipeline(FunctionTransformer(ml.symlog), StandardScaler(), m),
                                              func=np.log1p, inverse_func=np.expm1)
    huber = lambda: make_pipeline(StandardScaler(), HuberRegressor(max_iter=1000))
    rf = lambda: RandomForestRegressor(n_estimators=80, max_depth=12, min_samples_leaf=5, random_state=0, n_jobs=1)
    gb = lambda: HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.05, max_iter=300, random_state=0)
    return {"Linear Regression": LinearRegression(), "Ridge (log scale)": log(Ridge()),
            "Huber (robust linear)": huber(), "Random Forest": rf(), "Gradient Boosting": gb(),
            "Ensemble": VotingRegressor([("h", huber()), ("r", rf()), ("g", gb())])}
def score(y, p):
    return {"MAE": round(float(mean_absolute_error(y, p)), 2), "RMSE": round(float(mean_squared_error(y, p) ** .5), 2),
            "R2": round(float(r2_score(y, p)), 3)}
def bands(fitted, ts):
    """80th percentile of absolute error, per product-size group (group = 6-month average sales)."""
    X, y = table(ts); edges = [float(q) for q in X.mean6.quantile([.25, .5, .75, .9])]
    g = np.digitize(X.mean6, edges)
    half = {n: [float(np.quantile(np.abs(y - np.clip(m.predict(X), 0, None))[g == k], .8)) for k in range(5)] for n, m in fitted.items()}
    return edges, half
def coverage(fitted, ts, edges, half):
    X, y = table(ts); g = np.digitize(X.mean6, edges)
    return {n: round(float((np.abs(y - np.clip(m.predict(X), 0, None)) <= np.array(half[n])[g]).mean()) * 100, 1) for n, m in fitted.items()}
def run(train_end, ts):
    Xtr, ytr = table(range(6, train_end)); Xte, yte = table(ts)
    fitted, scores = {}, {"Naive baseline": score(yte, Xte.lag1)}
    for name, m in models().items():
        fitted[name] = m.fit(Xtr, ytr)
        scores[name] = score(yte, np.clip(m.predict(Xte), 0, None))
    return fitted, scores

if __name__ == "__main__":
    val_models, val = run(T - 6, range(T - 6, T - 3))   # choose the winner on VALIDATION months
    edges, half = bands(val_models, range(T - 6, T - 3))
    fitted, test = run(T - 3, range(T - 3, T))      # report on untouched TEST months
    best = min(fitted, key=lambda n: val[n]["MAE"])
    info = {"best": best, "validation": val, "test": test, "test_months": list(R.columns[-3:]),
            "edges": edges, "half": half, "coverage": coverage(fitted, range(T - 3, T), edges, half)}
    joblib.dump({"models": fitted, "info": info}, store.ROOT / "data/models.joblib", compress=3)
    print(pd.DataFrame(test).T, "\nBest (chosen on validation):", best)
