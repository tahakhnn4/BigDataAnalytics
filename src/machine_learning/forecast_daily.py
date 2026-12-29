"""Daily system ridership. FIT + TUNE: 2021-2022 only. TEST: 2023. 2024 is never read.

Protocol A (strict, headline): calendar features only; nothing observed in 2023 is used.
Protocol B (operational): the model stays frozen on 2021-22, but predicts one day ahead
from ridership lags that would be known the evening before. Model choice is by
expanding-window CV inside 2021-2022 for both.
"""
import json, sys, warnings
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import TransformedTargetRegressor
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.utilities.calendar_pk import features
CAL = ["dow", "month", "is_sat", "is_sun", "is_fri", "sin1", "cos1", "sin2", "cos2", "trend", "ramadan", "eid_fitr_day", "eid_fitr_after",
       "eid_fitr_eve", "eid_adha_day", "eid_adha_after", "eid_adha_eve", "holiday"]
LAGS = ["lag1", "lag7", "lag14", "roll7", "roll28"]
MIN_OPEN = 1000      # 25 Apr & 2 May 2021 print 1-2 riders; treating them as closed gives the official 352 days

def load():
    D = pd.read_csv(ROOT / "data/processed/brt_daily.csv", parse_dates=["date"]).set_index("date")
    assert D.index.year.max() == 2023
    y = D.ridership_published.where(D.ridership_published >= MIN_OPEN)
    clean = y.where(D.copy_error == 0)
    X = features(D.index)
    s = clean                                    # lags skip closed and copy-error days
    X["lag1"] = s.ffill().shift(1); X["lag7"] = s.shift(7); X["lag14"] = s.shift(14)
    X["roll7"] = s.shift(1).rolling(7, min_periods=3).mean(); X["roll28"] = s.shift(1).rolling(28, min_periods=10).mean()
    X["lag7"] = X.lag7.fillna(X.roll7); X["lag14"] = X.lag14.fillna(X.roll28); X["roll7"] = X.roll7.fillna(X.roll28)
    return D, y, clean, X

def folds(idx):
    """Expanding window: each validation block lies strictly after its training rows."""
    cuts = pd.to_datetime(["2021-09-01", "2022-01-01", "2022-05-01", "2022-09-01", "2023-01-01"])
    return [(np.flatnonzero(idx < a), np.flatnonzero((idx >= a) & (idx < b))) for a, b in zip(cuts, cuts[1:])]

def scores(y, p):
    e = np.asarray(y) - np.asarray(p)
    return dict(n=len(e), RMSE=float(np.sqrt((e**2).mean())), MAE=float(np.abs(e).mean()), MAPE=float((np.abs(e) / np.asarray(y)).mean() * 100), WAPE=float(np.abs(e).sum() / np.asarray(y).sum() * 100), R2=float(r2_score(y, p)), bias=float(-e.mean()))

def linear(est, num):
    return make_pipeline(ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), ["dow", "month"]),
                                            ("num", StandardScaler(), [c for c in num if c not in ("dow", "month")])]), est)

def logy(m): return TransformedTargetRegressor(m, func=np.log, inverse_func=np.exp)

def candidates(cols):
    r = "regressor__"
    return {
        "Ridge (log)": (logy(linear(Ridge(), cols)), {r + "ridge__alpha": [.1, 1, 10, 100]}),
        "ElasticNet (log)": (logy(linear(ElasticNet(max_iter=20000), cols)), {r + "elasticnet__alpha": [.0005, .002, .01, .03], r + "elasticnet__l1_ratio": [.2, .5, .9]}),
        "Random Forest": (RandomForestRegressor(300, random_state=7, n_jobs=2), {"max_depth": [6, 12, None], "min_samples_leaf": [2, 5]}),
        "Gradient Boosting": (HistGradientBoostingRegressor(random_state=7), {"learning_rate": [.03, .08], "max_leaf_nodes": [7, 15], "max_iter": [200, 400], "l2_regularization": [0, 5]}),
    }

def main():
    D, y, clean, X = load()
    tr = clean.index[(clean.index.year <= 2022) & clean.notna()]; te = clean.index[(clean.index.year == 2023) & clean.notna()]
    te_pub = y.index[(y.index.year == 2023) & y.notna()]
    assert tr.max() < pd.Timestamp("2023-01-01") <= te.min()
    rows, preds, cvrows = [], pd.DataFrame({"actual_published": y[te_pub], "copy_error": D.copy_error[te_pub], "day_type": X.day_type[te_pub]}), []
    fold_base = lambda f: np.mean([np.sqrt(((clean[tr].values[v] - f(tr[t], tr[v]))**2).mean()) for t, v in folds(tr)])
    def dow_mean(a, b): m = clean[a[-364:]].groupby(a[-364:].dayofweek).mean(); return m.reindex(b.dayofweek).values
    base = {("A strict", "Baseline: weekday mean, last 12 months"): (dow_mean(tr, te_pub), fold_base(dow_mean)),
            ("B day-ahead", "Baseline: same weekday last week"): (X.lag7[te_pub].values, fold_base(lambda a, b: X.lag7[b].values))}
    best = {}
    for (proto, name), (p, cv) in base.items():
        preds[f"{proto} | {name}"] = p; cvrows.append((proto, name, cv, ""))
    for proto, cols in (("A strict", CAL), ("B day-ahead", CAL + LAGS)):
        use = tr if proto[0] == "A" else tr[X.loc[tr, LAGS].notna().all(axis=1)]
        for name, (est, gridp) in candidates(cols).items():
            g = GridSearchCV(est, gridp, cv=folds(use), scoring="neg_root_mean_squared_error", n_jobs=1).fit(X.loc[use, cols], clean[use])
            preds[f"{proto} | {name}"] = g.predict(X.loc[te_pub, cols]); cvrows.append((proto, name, -g.best_score_, json.dumps(g.best_params_)))
            if proto not in best or -g.best_score_ < best[proto][1]: best[proto] = (name, -g.best_score_, g.best_estimator_, cols)
    # POST-HOC diagnostic, added after the 2023 scores were seen. Explains the failure of the
    # selected strict model; it is never eligible for selection.
    nt = [c for c in CAL if c != "trend"]
    g = GridSearchCV(logy(linear(ElasticNet(max_iter=20000), nt)), candidates(CAL)["ElasticNet (log)"][1], cv=folds(tr), scoring="neg_root_mean_squared_error").fit(X.loc[tr, nt], clean[tr])
    n = "ElasticNet (log), trend removed [POST-HOC]"; preds[f"A strict | {n}"] = g.predict(X.loc[te_pub, nt]); cvrows.append(("A strict", n, -g.best_score_, json.dumps(g.best_params_)))
    cvt = pd.DataFrame(cvrows, columns=["protocol", "model", "cv_rmse_2021_22", "params"])
    for c in [c for c in preds if " | " in c]:
        proto, name = c.split(" | "); cv = cvt[(cvt.protocol == proto) & (cvt.model == name)].cv_rmse_2021_22.iloc[0]
        ok = preds.copy_error == 0
        for subset, m in [("All verified days", ok), ("All published days", ok | True)] + [(t, ok & (preds.day_type == t)) for t in ("Weekday", "Saturday", "Sunday")]:
            rows.append(dict(protocol=proto, model=name, subset=subset, cv_rmse_2021_22=cv, selected=name == best[proto][0], **scores(preds.actual_published[m], preds.loc[m, c])))
    R = pd.DataFrame(rows); R.to_csv(ROOT / "outputs/evaluation/daily_forecast_metrics.csv", index=False)
    cvt.to_csv(ROOT / "outputs/evaluation/daily_forecast_cv.csv", index=False); preds.to_csv(ROOT / "outputs/evaluation/daily_forecast_predictions_2023.csv")
    for proto, (name, cv, est, cols) in best.items():
        f = ROOT / f"models/daily_{proto[0]}.joblib"; joblib.dump(dict(model=est, columns=cols, name=name, protocol=proto, trained_on="2021-01-01..2022-12-31", n_train=len(tr)), f)
        assert np.allclose(joblib.load(f)["model"].predict(X.loc[te_pub, cols]), preds[f"{proto} | {name}"])
    (ROOT / "outputs/evaluation/split_audit.json").write_text(json.dumps(dict(train_first=str(tr.min().date()), train_last=str(tr.max().date()), n_train=len(tr), test_first=str(te.min().date()), test_last=str(te.max().date()), n_test_verified=len(te), n_test_published=len(te_pub), year_2024_rows=0, selected={k: v[0] for k, v in best.items()}), indent=1))
    print(R[R.subset.isin(["All verified days", "All published days"])].round(3).to_string()); print(R[R.selected].round(3).to_string()); print(cvt.to_string())

if __name__ == "__main__": main()
