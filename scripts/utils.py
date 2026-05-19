import numpy as np
import pandas as pd
import statsmodels.api as sm
from pathlib import Path


def ensure_dir(path):
    Path(path).mkdir(parents=True, exist_ok=True)


def resolve_col(df, candidates, required=True):
    cols = list(df.columns)
    lower = {c.lower(): c for c in cols}
    for cand in candidates:
        if cand in cols:
            return cand
        if cand.lower() in lower:
            return lower[cand.lower()]
    for cand in candidates:
        key = cand.lower()
        for col in cols:
            if key in col.lower():
                return col
    if required:
        raise ValueError(f"Column not found: {candidates}")
    return None


def to_numeric(df, cols):
    for c in cols:
        if c is not None and c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")


def two_way_demean(df, cols, unit_col, year_col, max_iter=50, tol=1e-9):
    out = pd.DataFrame(index=df.index)
    for c in cols:
        z = pd.to_numeric(df[c], errors="coerce").astype(float).copy()
        for _ in range(max_iter):
            old = z.copy()
            z = z - z.groupby(df[unit_col]).transform("mean")
            z = z - z.groupby(df[year_col]).transform("mean")
            diff = np.nanmax(np.abs(z - old))
            if pd.isna(diff) or diff < tol:
                break
        out[c] = z
    return out


def fit_twfe(df, y_col, x_cols, controls, unit_col, year_col, cluster_col, weight_col=None):
    x_cols = [c for c in x_cols if c is not None]
    controls = [c for c in controls if c is not None]
    use_cols = list(dict.fromkeys([y_col] + x_cols + controls + [unit_col, year_col, cluster_col]))
    if weight_col:
        use_cols.append(weight_col)
    d = df[use_cols].dropna().copy()
    if weight_col:
        d = d[d[weight_col] > 0].copy()
    dm = two_way_demean(d, [y_col] + x_cols + controls, unit_col, year_col)
    y = dm[y_col]
    X = dm[x_cols + controls].copy()
    keep = [c for c in X.columns if X[c].notna().sum() > 0 and X[c].std() > 1e-12]
    X = X[keep]
    if weight_col:
        w = pd.to_numeric(d[weight_col], errors="coerce").astype(float)
        w = w / w.mean()
        model = sm.WLS(y, X, weights=w, missing="drop")
    else:
        model = sm.OLS(y, X, missing="drop")
    return model.fit(cov_type="cluster", cov_kwds={"groups": d[cluster_col].values}), d


def coef_table(res, terms, labels, model=None, n=None, clusters=None):
    rows = []
    for term, label in zip(terms, labels):
        if term in res.params.index:
            b = res.params[term]
            se = res.bse[term]
            p = res.pvalues[term]
            lo = b - 1.96 * se
            hi = b + 1.96 * se
        else:
            b = se = p = lo = hi = np.nan
        rows.append({"model": model, "component": label, "term": term, "coef": b, "std_err": se, "ci_low": lo, "ci_high": hi, "p_value": p, "n": n, "clusters": clusters})
    return pd.DataFrame(rows)
