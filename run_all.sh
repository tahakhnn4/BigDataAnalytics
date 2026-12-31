#!/usr/bin/env bash
# Rebuilds every local result from the three PDFs and the public CSVs. Keep the project on a normal local disk (not a synced or network folder).
# Needs Python 3.11 with requirements.txt, Java 11, poppler-utils, tesseract-ocr. OCR takes about 15 minutes; its saved result is reused unless you pass --ocr.
set -euo pipefail; cd "$(dirname "$0")"; export PYTHONPATH=.
if [ "${1:-}" = "--ocr" ]; then python src/extraction/ocr_image_tables.py; python src/extraction/resolve_ocr.py; fi
rm -rf data/processed/parquet data/streaming/{input,staging,output,checkpoints} models/spark_*
python src/extraction/extract_brt.py; python src/preprocessing/build_clean.py; python src/machine_learning/forecast_daily.py > outputs/reports/forecast_log.txt
python src/analysis/spark_analysis.py > outputs/reports/spark_analysis_log.txt 2> /tmp/spark_err.log || { tail -30 /tmp/spark_err.log; exit 1; }
python src/machine_learning/spark_ml.py > outputs/reports/spark_ml_log.txt 2> /tmp/spark_err.log || { tail -30 /tmp/spark_err.log; exit 1; }
{ python src/streaming/simulate_arrivals.py --last 12; python src/streaming/stream_job.py; echo "--- stopped, restarted ---"; python src/streaming/simulate_arrivals.py --first 13; python src/streaming/stream_job.py; echo "--- restarted, no new files ---"; python src/streaming/stream_job.py; } > outputs/reports/streaming_run_log.txt 2> /tmp/spark_err.log
python src/validation/data_quality.py | tee outputs/reports/data_quality_log.txt
BDA_SALT="${BDA_SALT:-$(python -c 'import secrets;print(secrets.token_hex(16))')}" python src/validation/privacy.py > outputs/reports/privacy_run_log.txt 2> /tmp/spark_err.log
python src/bigquery/validate_locally.py > outputs/reports/bigquery_local_validation.txt; python src/utilities/export_star_schema.py; python src/analysis/figures.py
python -m pytest -q tests
