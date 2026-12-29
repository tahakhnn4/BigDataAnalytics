"""Raw cells + OCR cells -> tidy tables, reconciliation report and day-level quality flags."""
import re, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/extraction"))
from manual_readings import M

FIX = {"Bab-e- Peshawar": "Bab-e-Peshawar", "Hayatabad Phase": "Hayatabad Phase 3", "Hayatabad Phase-3": "Hayatabad Phase 3",
       "AchinIi": "Achini", "Adhini": "Achini", "Govemment College": "Government College", "Y ousafzai Market": "Yousafzai Market",
       "Yousafzal Market": "Yousafzai Market", "Yousatzai Market": "Yousafzai Market", "ltwar Bazar": "Itwar Bazar",
       "Phase 6 terminal": "Phase 6 Terminal", "Phase 6Terminal": "Phase 6 Terminal", "Phase 6terminal": "Phase 6 Terminal",
       "Ring Road bridge": "Ring Road Bridge", "Ring road Bridge": "Ring Road Bridge", "Bakshu Pul": "Bakhshu Pul", "Khyber park": "Khyber Park"}
# hourly columns that repeat another date; proven by the independent station table (see docs)
CORRUPT = {"2021-01-10": "2021-01-09", "2023-01-09": "2022-12-31", "2023-01-14": "2023-02-14", "2023-12-22": "2023-12-21"}

def clean_label(l):
    l = re.sub(r"\s*\(\d+\)$", "", re.sub(r"\s*[.|]$", "", l.strip())); return FIX.get(l, l)

def image_cells():
    r = pd.read_csv(ROOT / "data/interim/image_tables_resolved.csv"); out = []
    def route(y, p): return {2021: {101: "DR-06"}, 2022: {62: "DR-3A", 75: "DR-3B", 79: "DR-3B"},
                             2023: {102: "DR-4B", 115: "DR-05", 116: "DR-05", 117: "DR-05", 119: "DR-05", 155: "ER-09", 156: "ER-09", 157: "ER-09"}}[y].get(p, "CORRIDOR")
    first = {"2021_p101-004": "2021-02-12", "2022_p045-002": "2022-06-04", "2022_p051-002": "2022-08-27", "2022_p053-002": "2022-09-24",
             "2022_p056-002": "2022-11-05", "2022_p062-002": "2022-01-01", "2022_p075-002": "2022-02-12", "2022_p079-002": "2022-04-09",
             "2023_p102-002": "2023-10-21", "2023_p115-002": "2023-07-16", "2023_p115-004": "2023-07-30", "2023_p116-002": "2023-08-27",
             "2023_p116-004": "2023-08-13", "2023_p117-002": "2023-09-10", "2023_p119-002": "2023-11-19", "2023_p155-002": "2023-08-27",
             "2023_p156-002": "2023-11-19", "2023_p156-004": "2023-10-22", "2023_p156-006": "2023-11-05", "2023_p157-002": "2023-12-17", "2023_p157-004": "2023-12-03"}
    for (im, c), g in r.sort_values("row").groupby(["image", "col"]):
        y, p = int(im[:4]), int(im[6:9]); vals = M.get((im, c), g.value.tolist())
        assert g.reconciled.all() or (im, c) in M, (im, c)
        dt = pd.Timestamp(first[im[:-4]]) + pd.Timedelta(days=c - 1)
        for lab, v in zip(g.label, vals):
            out.append((y, p, route(y, p), clean_label(lab), dt, np.nan if v in (None, 0) else float(v), "manual" if (im, c) in M else "ocr"))
    return pd.DataFrame(out, columns=["report_year", "page", "section", "label", "date", "value", "method"])

def main():
    d = pd.read_csv(ROOT / "data/interim/brt_cells_raw.csv"); d = d[d.label.notna()].copy()
    d["date"] = pd.to_datetime(d.date_raw, format="%d-%b-%y"); d["label"] = d.label.map(clean_label)
    r = d.title.str.extract(r"\b(X?[DE]R)\s*[-–]\s*(\d+[AB]?)")
    d["section"] = np.where(d.title.str.contains("HOURLY"), "HOURLY", np.where(d.title.str.contains("CORRIDOR"), "CORRIDOR", r[0] + "-" + r[1]))
    d["method"] = "text"
    a = pd.concat([d[["report_year", "page", "section", "label", "date", "value", "method"]], image_cells()], ignore_index=True)
    a = a.sort_values("value", na_position="last").drop_duplicates(["section", "label", "date"]).sort_values(["section", "date", "label"])
    assert a.date.dt.year.isin([2021, 2022, 2023]).all() and (a.date.dt.year == a.report_year).all()
    is_tot = a.label.isin(["Total", "Total Hourly"])
    rec = a[~is_tot].groupby(["section", "date"]).agg(row_sum=("value", "sum"), method=("method", "first"), page=("page", "first"))
    rec["printed_total"] = a[is_tot].groupby(["section", "date"]).value.first(); rec["difference"] = rec.row_sum - rec.printed_total.fillna(0)
    rec.reset_index().to_csv(ROOT / "outputs/tables/reconciliation_by_column.csv", index=False)

    h = a[(a.section == "HOURLY") & ~is_tot].copy(); h["hour"] = h.label.str.split("-").str[0].astype(int)
    h = h[["date", "hour", "label", "value"]].rename(columns={"label": "hour_band", "value": "ridership"}).sort_values(["date", "hour"])
    tot = h.groupby("date").ridership.sum(); h["operational"] = h.date.map(tot >= 1000).astype(int)   # 1-2 riders printed = closed
    h["copy_error"] = h.date.dt.strftime("%Y-%m-%d").isin(CORRUPT).astype(int)
    h.to_csv(ROOT / "data/processed/brt_hourly.csv", index=False)

    s = a[(a.section == "CORRIDOR") & ~is_tot][["date", "label", "value", "method"]].rename(columns={"label": "station", "value": "ridership"})
    s.to_csv(ROOT / "data/processed/brt_station_daily.csv", index=False)

    f = a[~a.section.isin(["HOURLY", "CORRIDOR"]) & ~is_tot].rename(columns={"section": "route", "label": "stop", "value": "ridership"})
    # DR-05 2023: the 'Phase 6 Terminal' row holds the sum of the other stops -> blank it, so routes are not doubled
    w = f[f.route == "DR-05"].pivot_table(index="date", columns="stop", values="ridership", aggfunc="first")
    oth = w.drop(columns="Phase 6 Terminal").sum(axis=1); sub = oth[(oth > 0) & ((w["Phase 6 Terminal"] - oth).abs() <= 1)].index
    m = (f.route == "DR-05") & (f.stop == "Phase 6 Terminal") & f.date.isin(sub)
    f["source_issue"] = np.where(m, "row held subtotal; blanked", ""); f.loc[m, "ridership"] = np.nan
    f[["date", "route", "stop", "ridership", "method", "source_issue"]].to_csv(ROOT / "data/processed/brt_feeder_daily.csv", index=False)

    D = tot.rename("ridership_published").to_frame(); D["station_total"] = s.groupby("date").ridership.sum()
    D["feeder_total"] = f.groupby("date").ridership.sum(); D = D.reindex(pd.date_range("2021-01-01", "2023-12-31", name="date"))
    D["operational"] = (D.ridership_published >= 1000).astype(int)
    D["copy_error"] = D.index.strftime("%Y-%m-%d").isin(CORRUPT).astype(int)
    D["copied_from"] = D.index.strftime("%Y-%m-%d").map(CORRUPT)
    D["hours_reported"] = h[h.ridership.notna()].groupby("date").size().reindex(D.index).fillna(0).astype(int)
    D["split"] = np.where(D.index.year < 2023, "train", "test")
    D.to_csv(ROOT / "data/processed/brt_daily.csv")
    print("DR-05 subtotal rows blanked:", len(sub), sub.min().date(), sub.max().date())
    print(a.method.value_counts().to_dict()); print(rec.groupby("section").difference.describe()[["count", "min", "50%", "max"]])
    print(D.groupby(D.index.year)[["ridership_published", "station_total", "feeder_total", "operational"]].sum())

if __name__ == "__main__": main()
