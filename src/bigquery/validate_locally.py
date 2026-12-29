"""Runs the same .sql files without a Google account: sqlglot parses them as BigQuery SQL, translates to DuckDB, and DuckDB executes them.
Taxi queries run on a genuine 25,000-row TLC excerpt (28 Feb - 1 Mar 2018), so their numbers are NOT full-year results."""
import re
from pathlib import Path
import duckdb, pandas as pd, sqlglot
ROOT = Path(__file__).resolve().parents[2]; PR = ROOT / "data/processed"; RAW = ROOT / "data/raw/public_datasets"
r = pd.read_csv(RAW / "online_retail.csv", dtype={"InvoiceNo": str, "StockCode": str}); inv = r.InvoiceNo.drop_duplicates().sample(600, random_state=7); r[r.InvoiceNo.isin(inv)].astype({"CustomerID": "Int64"}).to_csv(PR / "retail_transactions_for_sheets.csv", index=False)
c = pd.read_csv(RAW / "coffee_survey.csv"); c[["submission_id", "age", "cups", "where_drink", "brew", "purchase", "additions", "why_drink", "expertise", "prefer_overall", "total_spend"]].to_csv(PR / "coffee_survey_reduced.csv", index=False)   # gender, ethnicity and political fields left out on purpose
db = duckdb.connect(); db.execute("CREATE SCHEMA sales_dw; CREATE SCHEMA survey")
db.execute(f"CREATE TABLE sales_dw.stg_transactions AS SELECT * FROM read_csv('{PR}/retail_transactions_for_sheets.csv', types={{'InvoiceNo':'VARCHAR','StockCode':'VARCHAR','InvoiceDate':'VARCHAR'}})")
db.execute(f"CREATE TABLE survey.responses AS SELECT * FROM read_csv('{PR}/coffee_survey_reduced.csv')"); db.execute(f"CREATE TABLE sales_dw.brt_hourly AS SELECT * FROM read_csv('{PR}/brt_hourly.csv')")
db.execute(f"""CREATE TABLE taxi AS SELECT tpep_pickup_datetime pickup_datetime, tpep_dropoff_datetime dropoff_datetime, trip_distance, fare_amount, tip_amount, total_amount, payment_type, PULocationID pickup_location_id FROM read_csv('{RAW}/yellow_tripdata_2018-03_excerpt.csv')""")
db.execute(f"CREATE TABLE zones AS SELECT LocationID zone_id, Zone zone_name, Borough borough FROM read_csv('{RAW}/taxi_zone_lookup.csv')")
n = 0
for f in sorted((ROOT / "sql/bigquery").glob("*.sql")):
    q = f.read_text(); parsed = sqlglot.parse(q, read="bigquery"); print(f"\n### {f.name}: {len([p for p in parsed if p])} statements parse as BigQuery SQL")
    if f.name[:2] in ("01", "02"): continue
    q = re.sub(r"`bigquery-public-data\.new_york_taxi_trips\.tlc_yellow_trips_2018`", "taxi", q); q = re.sub(r"`bigquery-public-data\.new_york_taxi_trips\.taxi_zone_geom`", "zones", q)
    for s in sqlglot.transpile(q, read="bigquery", write="duckdb"):
        x = db.execute(s); n += 1
        if re.match(r"\s*(/\*.*?\*/\s*)*(SELECT|WITH)", s, re.S): d = x.df(); print(d.head(10).to_string(index=False)); d.to_csv(ROOT / f"outputs/tables/bq_local_{f.stem}_{n}.csv", index=False)
print("\nfact rows", db.execute("select count(*) from sales_dw.fact_sales").fetchone()[0], "| orphan products", db.execute("select count(*) from sales_dw.fact_sales f left join sales_dw.dim_product p using(product_id) where p.product_id is null").fetchone()[0])
