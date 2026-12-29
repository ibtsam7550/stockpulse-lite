import numpy as np, pandas as pd
def matrices(items):
    last = sorted(items.Month.unique())[:-1]          # final month is partial: drop it
    p = lambda c: items.pivot_table(index="StockCode", columns="Month", values=c, aggfunc="sum").reindex(columns=last).fillna(0)
    return p("revenue"), p("units")
def features(R, U, t):
    """Inputs for target month number t, using ONLY months before t (no leakage)."""
    v, tot = R.values, R.values.sum(0); h = v[:, t-6:t]
    month = (int(R.columns[0][5:]) - 1 + t) % 12 + 1
    f = pd.DataFrame({"lag1": v[:, t-1], "lag2": v[:, t-2], "lag3": v[:, t-3], "lag6": v[:, t-6],
        "lag12": v[:, t-12] if t >= 12 else 0, "mean3": v[:, t-3:t].mean(1), "mean6": h.mean(1),
        "median6": np.median(h, 1), "max6": h.max(1), "std6": h.std(1), "active6": (h > 0).sum(1),
        "units1": U.values[:, t-1]}, index=R.index)
    f["trend"] = tot[t-1] / max(tot[t-2], 1)
    f["season"] = tot[t-12] / max(tot[t-13], 1) if t >= 13 else 1
    f["sin"], f["cos"] = np.sin(2*np.pi*month/12), np.cos(2*np.pi*month/12)
    f["is_q4"] = int(month >= 10)
    return f[h.sum(1) > 0]
def symlog(x): return np.sign(x) * np.log1p(np.abs(x))
