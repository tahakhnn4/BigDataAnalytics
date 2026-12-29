import json, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd, pytest
ROOT = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT), str(ROOT / "gradio_app"), str(ROOT / "src/extraction")]
P, EV = ROOT / "data/processed", ROOT / "outputs/evaluation"
D = pd.read_csv(P / "brt_daily.csv", parse_dates=["date"]).set_index("date"); H = pd.read_csv(P / "brt_hourly.csv", parse_dates=["date"])

def test_official_annual_totals():
    t = D.groupby(D.index.year).ridership_published.sum(); assert t[2022] == 69_632_642 and t[2023] == 74_370_949
    assert abs(t[2021] / 48_016_943 - 1) < 0.0002
def test_official_operating_days(): assert D.groupby(D.index.year).operational.sum().to_dict() == {2021: 352, 2022: 363, 2023: 363}
def test_official_peak_days(): assert D.ridership_published["2021-12-13"] == 214_419 and D.ridership_published["2022-02-21"] == 253_963
def test_no_2024_anywhere():
    for f in list(P.glob("brt_*.csv")) + list((ROOT / "dashboard/data").glob("*.csv")) + list(EV.glob("*predictions*.csv")):
        d = pd.read_csv(f)
        for c in ("date", "date_key"):
            if c in d: assert pd.to_datetime(d[c]).dt.year.max() <= 2023, f.name
def test_full_calendar_no_duplicates():
    assert len(D) == 1095 and D.index.is_unique and not H.duplicated(["date", "hour"]).any()
    s = pd.read_csv(P / "brt_station_daily.csv"); assert s.groupby("date").station.nunique().eq(30).all() and s.date.nunique() == 1095
def test_columns_reconcile():
    r = pd.read_csv(ROOT / "outputs/tables/reconciliation_by_column.csv"); assert r[r.section == "HOURLY"].difference.abs().max() == 0
    c = r[(r.section == "CORRIDOR")]; assert c.difference.between(-1, 14).all()
def test_manual_readings_have_checksums():
    from manual_readings import M
    for k, v in M.items(): assert -1 <= sum(x or 0 for x in v[:-1]) - v[-1] <= 14, k
def test_train_test_split():
    a = json.loads((EV / "split_audit.json").read_text()); assert a["train_last"] <= "2022-12-31" < a["test_first"] and a["year_2024_rows"] == 0
def test_folds_only_look_back():
    from src.machine_learning.forecast_daily import folds, load
    _, _, clean, _ = load(); ix = clean.index[(clean.index.year <= 2022) & clean.notna()]
    for t, v in folds(ix): assert ix[t].max() < ix[v].min()
def test_lags_never_see_the_target_day():
    from src.machine_learning.forecast_daily import load
    import src.machine_learning.forecast_daily as m
    _, _, clean, X = load(); d = pd.Timestamp("2023-06-14"); assert X.lag1[d] == clean[d - pd.Timedelta(days=1)] and X.lag7[d] == clean[d - pd.Timedelta(days=7)]
    assert X.roll7[d] == pytest.approx(clean[d - pd.Timedelta(days=7): d - pd.Timedelta(days=1)].mean())
def test_dq_catches_every_injection():
    t = pd.read_csv(ROOT / "outputs/tables/dq_rules.csv"); assert len(t) >= 10 and (t.injected == t.injected_caught).all() and t.flagged_in_clean.sum() == 0
def test_stream_exactly_once():
    s = pd.read_csv(ROOT / "outputs/tables/streaming_scored.csv"); assert s.event_id.is_unique and not s.event_id.astype(str).str.startswith("LATE").any()
    h = H[(H.date >= "2023-12-01") & (H.date <= "2023-12-24") & (H.copy_error == 0)]; assert s.ridership.sum() == h.ridership.sum() and len(s) == h.ridership.notna().sum()
@pytest.mark.parametrize("bad", [("16/10/2023", 1e5, 1e5, 1e5, 1e5, 1e5), ("2024-01-01", 1e5, 1e5, 1e5, 1e5, 1e5), ("2023-10-16", -1, 1e5, 1e5, 1e5, 1e5), ("2023-10-16", None, 1e5, 1e5, 1e5, 1e5)])
def test_app_rejects_bad_input(bad):
    from app import predict
    with pytest.raises(ValueError): predict(*bad)
def test_app_matches_saved_model():
    from app import predict
    from src.machine_learning.forecast_daily import load
    _, _, _, X = load(); d = pd.Timestamp("2023-10-16"); r = X.loc[d]; b = joblib.load(ROOT / "models/daily_B.joblib")
    assert predict("2023-10-16", r.lag1, r.lag7, r.lag14, r.roll7, r.roll28)[0] == pytest.approx(float(b["model"].predict(X.loc[[d], b["columns"]])[0]))
def test_youtube_helpers_on_made_up_items():      # invented comments: tests the code only, never reported as data
    from src.api.youtube_collect import agreement, label_sheet, parse_comments, score
    it = [dict(id=str(i), snippet=dict(topLevelComment=dict(snippet=dict(videoId="v", publishedAt="2026-01-01T00:00:00Z", likeCount=0, textDisplay=t, authorDisplayName="X")))) for i, t in enumerate(["excellent service", "terrible delay", "bus stop"] * 8)]
    c = score(pd.DataFrame(parse_comments(it))); assert set(c.sentiment) == {"positive", "negative", "neutral"} and not any("author" in x for x in c)
    s = label_sheet(c, 24)
    with pytest.raises(ValueError): agreement(s, c)
    s["manual_label"] = s.merge(c[["comment_id", "sentiment"]]).sentiment.values; assert agreement(s, c)[0] == 1
def test_secrets_not_committed():
    import re
    for f in ROOT.rglob("*.py"): assert not re.search(r"AIza[0-9A-Za-z_-]{30}", f.read_text(errors="ignore")), f
