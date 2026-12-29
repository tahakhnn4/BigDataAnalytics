"""Part 6: 12 rules, errors injected into a COPY with seed 7, detection scored against the known injections."""
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "data/processed"
base = pd.read_csv(P / "brt_hourly.csv", parse_dates=["date"]).query("operational==1 and copy_error==0 and ridership==ridership")[["date", "hour", "ridership"]].reset_index(drop=True)
base["day_name"] = base.date.dt.day_name(); base["date"] = base.date.dt.strftime("%Y-%m-%d"); base["hour"] = base.hour.astype(float)
med = base.groupby("hour").ridership.median()

def rules(d, ref_profiles=True):
    dt = pd.to_datetime(d.date, errors="coerce", format="%Y-%m-%d"); r = pd.to_numeric(d.ridership, errors="coerce"); key = d.date.astype(str) + "|" + d.hour.astype(str)
    prof = d.assign(r=r).groupby("date").r.transform(lambda s: hash(tuple(s)) if len(s) > 5 else np.nan)
    first = d.assign(p=prof).drop_duplicates("date").p; twins = set(first[first.duplicated(keep=False)].dropna())
    return pd.DataFrame({
        "R01 date present": d.date.isna(), "R02 date valid ISO format": d.date.notna() & dt.isna(), "R03 date in 2021-2023 (2024 excluded)": dt.notna() & ~dt.dt.year.between(2021, 2023),
        "R04 hour present": d.hour.isna(), "R05 hour within service 6-22": d.hour.notna() & ~d.hour.between(6, 22), "R06 ridership present": d.ridership.isna(),
        "R07 ridership numeric": d.ridership.notna() & r.isna(), "R08 ridership not negative": r < 0, "R09 ridership is a whole number": r.notna() & (r % 1 != 0),
        "R10 date-hour unique": key.duplicated(keep="first") & d.date.notna() & d.hour.notna(), "R11 weekday matches date": dt.notna() & d.day_name.notna() & (dt.dt.day_name() != d.day_name),
        "R12 below 5x hourly median": r > 5 * d.hour.map(med), "R13 day profile not copied from another date": prof.isin(twins)})

rng = np.random.default_rng(7); bad = base.copy().astype({"ridership": object}); idx = rng.permutation(len(bad)); inj, k = [], 0
def put(rule, col, fn, n=40):
    global k
    for i in idx[k:k + n]: bad.at[i, col] = fn(bad.loc[i]); inj.append((i, rule))
    k += n
put("R01", "date", lambda r: None); put("R02", "date", lambda r: pd.Timestamp(r.date).strftime("%d/%m/%Y")); put("R03", "date", lambda r: "2024" + r.date[4:] if r.date[5:] != "02-29" else "2024-03-01")
put("R04", "hour", lambda r: np.nan); put("R05", "hour", lambda r: 25.0); put("R06", "ridership", lambda r: np.nan); put("R07", "ridership", lambda r: "n/a"); put("R08", "ridership", lambda r: -abs(r.ridership) - 1)
put("R09", "ridership", lambda r: r.ridership + .5); put("R11", "day_name", lambda r: "Monday" if r.day_name != "Monday" else "Friday"); put("R12", "ridership", lambda r: float(int(med[r.hour] * 9)))
dup = bad.loc[idx[k:k + 40]].copy(); dup.index = range(len(bad), len(bad) + 40); inj += [(i, "R10") for i in dup.index]; bad = pd.concat([bad, dup])
bad.to_csv(ROOT / "data/interim/brt_hourly_error_injected_seed7.csv", index=False)
F_ = rules(bad); C = rules(base); I = pd.DataFrame(inj, columns=["i", "r"]); out = []
for c in F_:
    want = set(I[I.r == c[:3]].i); got = set(F_.index[F_[c]]); out.append(dict(rule=c, flagged_in_clean=int(C[c].sum()), injected=len(want), flagged_in_injected=len(got), injected_caught=len(want & got)))
T = pd.DataFrame(out); T.to_csv(ROOT / "outputs/tables/dq_rules.csv", index=False); print(T.to_string())
any_ = F_.any(axis=1); print("rows injected", len(set(I.i)), "caught", len(set(I.i) & set(any_.index[any_])), "other rows flagged", len(set(any_.index[any_]) - set(I.i)))
pub = pd.read_csv(P / "brt_hourly.csv", parse_dates=["date"]).query("operational==1"); w = pub.pivot(index="date", columns="hour", values="ridership"); print("R13 on published data finds:", [str(x.date()) for x in w[w.duplicated(keep=False)].index])
