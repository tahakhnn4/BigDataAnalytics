"""Part 5: explicit schema, event time, watermark, dedup, enrichment, model scoring, windows, 3 output modes, checkpoint."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
import pandas as pd
from pyspark.ml import PipelineModel
from pyspark.sql import functions as F
from src.utilities.calendar_pk import features
from src.utilities.spark_env import get, path
spark = get("brt-stream"); S = "data/streaming"
raw = (spark.readStream.schema("event_id STRING, event_time TIMESTAMP, hour INT, ridership DOUBLE").option("header", True).option("maxFilesPerTrigger", 2).csv(path(f"{S}/input")))
ev = raw.withWatermark("event_time", "2 days").dropDuplicates(["event_id", "event_time"])
# lookup enrichment: static calendar table (stream-static join)
cal = features(pd.date_range("2023-10-01", "2023-12-31")).reset_index(names="d"); cal["dow"] = cal.dow.astype(str); cal["month"] = cal.month.astype(str); cal["d"] = cal.d.dt.date
en = ev.withColumn("d", F.to_date("event_time")).join(F.broadcast(spark.createDataFrame(cal)), "d", "left").withColumn("hour_type", F.concat_ws("_", "hour", "day_type"))
sc = (PipelineModel.load(path("models/spark_hourly_elasticnet")).transform(en).withColumn("prediction", F.greatest(F.col("prediction"), F.lit(0.0)))
      .select("event_id", "event_time", "hour", "day_type", "ridership", F.round("prediction").alias("expected"), F.round(F.col("ridership") - F.col("prediction")).alias("gap")))
def run(df, name, mode, fmt):
    w = df.writeStream.queryName(name).outputMode(mode).option("checkpointLocation", path(f"{S}/checkpoints/{name}")).trigger(availableNow=True)
    q = (w.format("parquet").option("path", path(f"{S}/output/{name}")) if fmt == "parquet" else w.foreachBatch(lambda b, i: b.write.mode("overwrite").parquet(path(f"{S}/output/{name}")) if mode == "complete" else b.write.mode("append").parquet(path(f"{S}/output/{name}")))).start()
    q.awaitTermination(); p = q.recentProgress; drop = sum(o.get("numRowsDroppedByWatermark", 0) for x in p for o in x["stateOperators"])
    print(f"{name:16s} mode={mode:8s} batches={len(p)} input_rows={sum(x['numInputRows'] for x in p)} late_rows_dropped={drop} last_batch_id={p[-1]['batchId'] if p else None}")
run(sc, "scored", "append", "parquet")                                                                      # append -> Parquet
win = lambda s: s.groupBy(F.window("event_time", "6 hours", "3 hours")).agg(F.sum("ridership").alias("riders"), F.count("*").alias("events"))
W = raw.withWatermark("event_time", "2 days")
run(win(W), "window_update", "update", "each")                                                              # sliding window, update
run(raw.groupBy(F.window("event_time", "1 day")).agg(F.sum("ridership").alias("riders_with_duplicates")), "daily_complete", "complete", "each")   # tumbling, complete
o = spark.read.parquet(path(f"{S}/output/scored")); print("scored rows:", o.count(), "distinct ids:", o.select("event_id").distinct().count(), "late ids:", o.where("event_id LIKE 'LATE%'").count())
o.orderBy("event_time").toPandas().to_csv(ROOT / "outputs/tables/streaming_scored.csv", index=False); spark.stop()
