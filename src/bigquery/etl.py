"""Part 3 against real BigQuery. Needs: gcloud auth application-default login --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/drive.readonly
Usage: python src/bigquery/etl.py --project YOUR_PROJECT [--skip-sheet] [--run-taxi]"""
import argparse, re
from pathlib import Path
import pandas as pd, pandas_gbq
from google.cloud import bigquery
ROOT = Path(__file__).resolve().parents[2]; SQL = ROOT / "sql/bigquery"
a = argparse.ArgumentParser(); a.add_argument("--project", required=True); a.add_argument("--skip-sheet", action="store_true"); a.add_argument("--run-taxi", action="store_true"); a = a.parse_args()
bq = bigquery.Client(project=a.project, location="US")
def statements(f): return [s for s in (x.strip() for x in re.sub(r"--[^\n]*", "", (SQL / f).read_text()).split(";")) if s]
def run(f, cap_gb=30):
    for s in statements(f):
        if s.upper().startswith(("SELECT", "WITH")):
            gb = bq.query(s, bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)).total_bytes_processed / 1e9; print(f"{f}: dry run {gb:.2f} GB")
            if gb > cap_gb: print("  skipped: above cap"); continue
            print(bq.query(s, bigquery.QueryJobConfig(maximum_bytes_billed=int(cap_gb * 1e9))).to_dataframe().to_string())
        else: bq.query(s).result(); print(f"{f}: done")
run("01_create_datasets.sql")
if a.skip_sheet:
    pandas_gbq.to_gbq(pd.read_csv(ROOT / "data/processed/retail_transactions_for_sheets.csv", dtype={"InvoiceNo": str, "StockCode": str}).astype({"CustomerID": "Int64"}), "sales_dw.stg_transactions", project_id=a.project, location="US", if_exists="replace")
else: run("02_sheets_external_table.sql")
run("03_normalise_sales.sql"); run("04_sales_queries.sql")
pandas_gbq.to_gbq(pd.read_csv(ROOT / "data/processed/coffee_survey_reduced.csv"), "survey.responses", project_id=a.project, location="US", if_exists="replace"); run("05_survey_multi_answer.sql")
pandas_gbq.to_gbq(pd.read_csv(ROOT / "data/processed/brt_hourly.csv", parse_dates=["date"]).assign(date=lambda d: d.date.dt.date), "sales_dw.brt_hourly", project_id=a.project, location="US", if_exists="replace", table_schema=[{"name": "date", "type": "DATE"}]); run("07_brt_query.sql")
print(pandas_gbq.read_gbq("SELECT COUNT(*) n FROM sales_dw.fact_sales", project_id=a.project, location="US"))
if a.run_taxi: run("06_taxi_2018.sql")
