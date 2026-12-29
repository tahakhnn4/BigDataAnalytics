# Requirements matrix

**Source of the requirements:** Section 7 of the project prompt. The original lab document was not available, so any extra detail in it is not covered here. Compare the two before you submit.

Status: **Done** = ran here with saved output. **Local only** = ran, but not on the platform named. **Ready** = code or files written, not run. 

| Part | Task | Data | Code | Output | Status |
|---|---|---|---|---|---|
| 1 | Environment and pinned versions | - | `requirements.txt`, `src/utilities/spark_env.py` | Java 11, Python 3.11, all pinned packages | Done (Ubuntu 24.04, not 22.04) |
| 1 | Hadoop 3.4.1 and HDFS | BRT | `src/hadoop/01`, `02` | - | **Ready** (Hadoop download was blocked) |
| 1 | Download and extract data | BRT PDFs, public CSVs | `src/extraction/` | `data/processed/` | Done |
| 1 | pandas EDA | BRT | `notebooks/01`, `src/analysis/figures.py` | `outputs/figures/` | Done |
| 1 | PySpark cleaning, transforms, aggregation | BRT, retail | `src/analysis/spark_analysis.py` | `outputs/tables/spark_*` | Local only (Spark local mode) |
| 2 | Pivot, UDF, Spark SQL, windows, joins | BRT, retail | same | `outputs/tables/sql_*` | Local only |
| 2 | Text sentiment case study | Airline reviews | same | `sentiment_vs_rating.csv` | Done |
| 2 | CSV and Parquet, error handling | all | same | `data/processed/parquet/` | Done |
| 3 | Datasets `sales_dw`, `survey` in US | Retail, coffee survey | `sql/bigquery/01`, `src/bigquery/etl.py` | - | **Ready** (needs your Google Cloud project) |
| 3 | Import from Google Sheets | Retail | `sql/bigquery/02` | `retail_transactions_for_sheets.csv` | **Ready** |
| 3 | Normalisation, multi-answer survey | Retail, survey | `sql/bigquery/03`-`05` | `bq_local_*.csv` | Local only (DuckDB) |
| 3 | Python client and pandas-gbq | all | `src/bigquery/etl.py` | - | **Ready** |
| 3 | 2018 taxi queries | NYC TLC | `sql/bigquery/06` | `bq_local_06*` | Local only (25,000-trip excerpt) |
| 3 | Extra project query | BRT | `sql/bigquery/07` | `bq_local_07*` | Local only |
| 4 | MLlib regression pipeline with CV | BRT hourly | `src/machine_learning/spark_ml.py` | `spark_hourly_regression_metrics.csv` | Done |
| 4 | Logistic regression, random forest (100, depth 5) | Airline reviews | same | `classification_metrics.csv` | Done |
| 4 | BRT forecast, train 2021-22, test 2023 | BRT daily | `src/machine_learning/forecast_daily.py` | `daily_forecast_metrics.csv` | Done |
| 4 | Save and reload models | - | both | `models/` | Done |
| 4 | Gradio app with validation | - | `gradio_app/app.py` | - | Done (run locally) |
| 5 | 24 CSV files, simulated arrival | BRT Dec 2023 | `src/streaming/` | `streaming_run_log.txt` | Local only (folder, not HDFS) |
| 5 | Watermark, windows, 3 output modes, dedup, enrichment, scoring | same | same | `streaming_scored.csv` | Done |
| 5 | Checkpoint, restart, recovery | same | same | `streaming_run_log.txt` | Done |
| 6 | 13 quality rules, seed 7 injection | BRT copy | `src/validation/data_quality.py` | `dq_rules.csv` | Done |
| 6 | Masking, salted SHA-2 | Retail | `src/validation/privacy.py` | `privacy_run_log.txt` | Done |
| 6 | Grouping and bias analysis | Airline reviews | `spark_ml.py` | `bias_by_cabin_*.csv` | Done |
| 6 | HDFS permissions | - | `src/hadoop/03` | - | **Ready** |
| 6 | Restricted access | BRT | `sql/mysql/02` | `mysql_run_log.txt` | Done in MySQL |
| 7 | MySQL load and queries | BRT | `src/utilities/load_mysql.py` | `mysql_run_log.txt` | Done (MySQL 9.7) |
| 7 | Power BI imports, Power Query, DAX, dashboard | BRT | `dashboard/` | - | **Ready** (needs Power BI Desktop) |
| 7 | Live Google Sheets connection | - | `dashboard/power_query.m` | - | **Ready** (needs your sheet) |
| 7 | YouTube collection, sentiment, snapshots, 20 labels | YouTube | `src/api/youtube_collect.py` | - | **Ready** (needs API key and your labels) |
| 8 | Report, slides, poster, viva notes, dictionary | - | `docs/` | - | Done |
