"""SIMULATION: replays published December 2023 hourly ridership as files. This is not a live feed.
24 CSVs. Deliberate faults: ~4% duplicate events, and file 24 holds events far older than the watermark."""
import argparse, os, shutil, subprocess, time
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("--first", type=int, default=1); ap.add_argument("--last", type=int, default=24)
ap.add_argument("--delay", type=float, default=0.3); ap.add_argument("--dest", default=str(ROOT / "data/streaming/input")); ap.add_argument("--hdfs", action="store_true")
a = ap.parse_args()
h = pd.read_csv(ROOT / "data/processed/brt_hourly.csv", parse_dates=["date"]); h = h[(h.date >= "2023-12-01") & (h.date <= "2023-12-24") & (h.copy_error == 0) & h.ridership.notna()]
h["event_time"] = (h.date + pd.to_timedelta(h.hour, unit="h")).dt.strftime("%Y-%m-%d %H:%M:%S"); h["event_id"] = h.date.dt.strftime("%Y%m%d") + h.hour.astype(str).str.zfill(2)
E_ = h[["event_id", "event_time", "hour", "ridership"]].reset_index(drop=True); size = -(-len(E_) // 23)
late = pd.DataFrame([dict(event_id=f"LATE{i:02d}", event_time=f"2023-11-01 {6 + i:02d}:00:00", hour=6 + i, ridership=1.0) for i in range(5)])
stage = ROOT / "data/streaming/staging"; stage.mkdir(parents=True, exist_ok=True); Path(a.dest).mkdir(parents=True, exist_ok=True) if not a.hdfs else None
for i in range(a.first, a.last + 1):
    if i <= 23:
        x = E_.iloc[(i - 1) * size: i * size]; x = pd.concat([x, x.sample(1, random_state=i)])      # one duplicate per file
    else: x = late
    f = stage / f"brt_{i:03d}.csv"; x.to_csv(f, index=False)
    if a.hdfs: subprocess.run(["hdfs", "dfs", "-put", "-f", str(f), f"{a.dest}/.{f.name}"], check=True); subprocess.run(["hdfs", "dfs", "-mv", f"{a.dest}/.{f.name}", f"{a.dest}/{f.name}"], check=True)
    else: shutil.copy(f, Path(a.dest) / f".{f.name}"); os.rename(Path(a.dest) / f".{f.name}", Path(a.dest) / f.name)   # atomic, so Spark never sees half a file
    time.sleep(a.delay)
print(f"files {a.first}-{a.last} delivered; unique December events {len(E_)}")
