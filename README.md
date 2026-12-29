# Smart Public Transport Analytics: Zu Peshawar BRT

A Big Data practice project on real ridership from TransPeshawar, 2021 to 2023. Training uses 2021 and 2022, testing uses 2023, and 2024 is excluded.

**Start with** `docs/final_report/final_report.docx`, then `docs/requirements_matrix.md` for what is done and what is not.

## Main results
| Result | Value |
|---|---|
| Extracted totals against official | 2022 and 2023 exact; 2021 within 0.02% |
| Copied hourly columns found in the official books | 4 |
| Strict yearly forecast (chosen by cross-validation) | Failed on 2023: RMSE 85,487, worse than the 44,062 baseline |
| Day-ahead forecast | RMSE 30,807 against 44,417 baseline; MAE about equal (22,600 against 22,347) |
| Airline review classifier | Accuracy 0.927 (majority class 0.541) |
| Streaming restart test | 391 events in, 391 out |

## Run it (Ubuntu or WSL)
```bash
sudo apt install openjdk-11-jdk-headless poppler-utils tesseract-ocr
python3.11 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
./run_all.sh              # about 5 minutes; add --ocr to repeat the OCR as well
python gradio_app/app.py  # http://127.0.0.1:7860
```
Keep the folder on a normal disk. Spark could not clear its output on a synced network folder.

## Steps that need you
1. **HDFS (WSL):** `bash src/hadoop/01_setup_hadoop_wsl.sh`, open a new terminal, then `02_load_hdfs.sh` and `03_permissions_demo.sh`.
2. **BigQuery:** sign in with `gcloud auth application-default login`, then `python src/bigquery/etl.py --project YOUR_PROJECT --skip-sheet --run-taxi`. Each query prints its size first and is skipped above 30 GB. For the Sheets exercise, paste your sheet URL into `sql/bigquery/02_sheets_external_table.sql` and leave out `--skip-sheet`.
3. **YouTube:** `export YOUTUBE_API_KEY=...`, then `python src/api/youtube_collect.py`. Fill in at least 20 labels in `manual_labels_TODO.csv` and run it again with `--evaluate PATH`.
4. **Power BI:** follow `docs/power_bi/build_guide.md`.
5. **MySQL:** `python src/utilities/load_mysql.py`, then `sql/mysql/02_access_control.sql` with your own password.

## Honest limits
- Spark ran in local mode, not on a cluster. Streaming replays historical data.
- HDFS, cloud BigQuery, YouTube and Power BI steps are written but have not been run.
- The taxi numbers come from a 25,000-trip excerpt, not all of 2018.
