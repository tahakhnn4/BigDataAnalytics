"""Loads dashboard/data/*.csv. Connection from MYSQL_HOST/MYSQL_SOCKET, MYSQL_USER, MYSQL_PASSWORD."""
import os, re
from pathlib import Path
import mysql.connector, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
kw = dict(user=os.environ.get("MYSQL_USER", "root"), password=os.environ.get("MYSQL_PASSWORD", "")); kw |= dict(unix_socket=os.environ["MYSQL_SOCKET"]) if os.environ.get("MYSQL_SOCKET") else dict(host=os.environ.get("MYSQL_HOST", "localhost"))
c = mysql.connector.connect(**kw); k = c.cursor()
for s in re.sub(r"--[^\n]*", "", (ROOT / "sql/mysql/01_schema.sql").read_text()).split(";"):
    if s.strip(): k.execute(s)
for t in ("dim_date", "dim_station", "fact_hourly", "fact_station_daily", "fact_feeder_daily"):
    d = pd.read_csv(ROOT / f"dashboard/data/{t}.csv"); rows = d.astype(object).values.tolist(); q = f"REPLACE INTO {t} ({','.join(d.columns)}) VALUES ({','.join(['%s'] * d.shape[1])})"
    for i in range(0, len(rows), 5000): k.executemany(q, rows[i:i + 5000])
    c.commit(); k.execute(f"SELECT COUNT(*) FROM {t}"); n = k.fetchone()[0]; assert n == len(d), (t, n, len(d)); print(t, n, "rows loaded and counted")
for s in (ROOT / "sql/mysql/03_queries.sql").read_text().split(";"):
    if s.strip(): k.execute(s); print([x[0] for x in k.description]); [print("  ", *r) for r in k.fetchall()]
