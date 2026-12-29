#!/usr/bin/env bash
# Run from the project root after 01. Copies data to HDFS, checks it, then runs the same Spark jobs against HDFS.
set -euo pipefail
B=/user/$USER/brt; hdfs dfs -mkdir -p $B/data/raw/public_datasets $B/data/processed $B/data/streaming/input $B/models
hdfs dfs -put -f data/raw/public_datasets/*.csv $B/data/raw/public_datasets/; hdfs dfs -put -f data/processed/*.csv $B/data/processed/
hdfs dfs -ls -R $B | head -30; hdfs dfs -du -h $B; hdfs fsck $B -files -blocks | tail -20
export BDA_BASE=hdfs://localhost:9000$B
python src/analysis/spark_analysis.py; python src/machine_learning/spark_ml.py
python src/streaming/simulate_arrivals.py --hdfs --dest $B/data/streaming/input --last 12; python src/streaming/stream_job.py
python src/streaming/simulate_arrivals.py --hdfs --dest $B/data/streaming/input --first 13; python src/streaming/stream_job.py
