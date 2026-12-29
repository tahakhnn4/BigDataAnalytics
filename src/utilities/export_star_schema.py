"""One star schema for MySQL and Power BI, plus the CSV / Excel / JSON import exercises."""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from src.utilities.calendar_pk import features
P, O = ROOT / "data/processed", ROOT / "dashboard/data"; O.mkdir(parents=True, exist_ok=True)
D = pd.read_csv(P / "brt_daily.csv", parse_dates=["date"]); c = features(D.date).reset_index(names="date")
dd = pd.DataFrame(dict(date_key=D.date, year=D.date.dt.year, month=D.date.dt.month, month_name=D.date.dt.month_name(), day_name=D.date.dt.day_name(), day_type=c.day_type,
     is_holiday=((c.holiday + c.eid_fitr_day + c.eid_adha_day + c.eid_fitr_after + c.eid_adha_after) > 0).astype(int), is_ramadan=c.ramadan, operational=D.operational, copy_error=D.copy_error))
S = pd.read_csv(P / "brt_station_daily.csv", parse_dates=["date"]); F = pd.read_csv(P / "brt_feeder_daily.csv", parse_dates=["date"]); H = pd.read_csv(P / "brt_hourly.csv", parse_dates=["date"])
order = ["Chamkani", "Sardar Garhi", "Chughal Pura", "Faisal Colony", "Old Haji Camp", "Lahore Adda", "Gulbahar Chowk", "Hashtnagri", "Malik Saad Shaheed", "Khyber Bazar", "Shoba Bazar", "Dabgari Gardens", "Railway Station", "FC Chowk", "Saddar Bazar", "Mall Road", "Tehkal Payyan", "Tehkal Bala", "Abdara Road", "University Town", "University of Peshawar", "Islamia College", "Board Bazar", "Mall of Hayatabad", "Bab-e-Peshawar", "Hayatabad Phase 3", "Tatara Park", "PDA", "Hospital Chowk", "Karkhano Market"]
assert set(order) == set(S.station); ds = pd.DataFrame(dict(station_id=range(1, 31), station=order, corridor_order=range(1, 31)))
fh = H[H.ridership.notna()][["date", "hour", "ridership"]]; fs = S[S.ridership.notna()].merge(ds)[["date", "station_id", "ridership"]]; ff = F[F.ridership.notna()][["date", "route", "stop", "ridership"]]
fp = pd.read_csv(ROOT / "outputs/evaluation/daily_forecast_predictions_2023.csv", parse_dates=["date"]); sel = "B day-ahead | Ridge (log)"; fp = fp.assign(date_key=fp.date, actual=fp.actual_published, forecast=fp[sel].round())[["date_key", "actual", "forecast", "copy_error"]]
T = dict(dim_date=dd, dim_station=ds, fact_hourly=fh.rename(columns={"date": "date_key"}), fact_station_daily=fs.rename(columns={"date": "date_key"}), fact_feeder_daily=ff.rename(columns={"date": "date_key"}), fact_forecast_2023=fp)
for n, t in T.items():
    for k in ("ridership",):
        if k in t: t[k] = t[k].round().astype(int)
    t.to_csv(O / f"{n}.csv", index=False, date_format="%Y-%m-%d"); print(n, t.shape)
ds.to_json(O / "dim_station.json", orient="records", indent=1)
with pd.ExcelWriter(O / "brt_monthly_summary.xlsx") as x:
    m = fh.merge(dd[["date_key", "copy_error"]], left_on="date", right_on="date_key").query("copy_error==0"); m.assign(month=m.date.dt.strftime("%Y-%m")).groupby("month", as_index=False).ridership.sum().to_excel(x, sheet_name="Monthly", index=False)
