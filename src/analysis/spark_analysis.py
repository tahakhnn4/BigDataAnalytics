"""Parts 1-2: cleaning, transformations, aggregation, pivot, UDFs, Spark SQL, windows, joins, sentiment case study."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
import pandas as pd
from pyspark.sql import functions as F, types as T, Window
from pyspark.sql.utils import AnalysisException
from src.utilities.spark_env import get, path
spark = get("brt-analysis"); TAB = ROOT / "outputs/tables"

def out(df, name, n=8):
    """Small results: one CSV for people, Parquet for Spark."""
    df.write.mode("overwrite").parquet(path(f"data/processed/parquet/{name}")); p = df.toPandas(); p.to_csv(TAB / f"{name}.csv", index=False)
    print(f"\n== {name} ({len(p)} rows)\n{p.head(n).to_string(index=False)}"); return p

# --- load with explicit schemas
H = (spark.read.csv(path("data/processed/brt_hourly.csv"), header=True, schema="date DATE, hour INT, hour_band STRING, ridership DOUBLE, operational INT, copy_error INT")
     .where("operational = 1 AND copy_error = 0"))
S = spark.read.csv(path("data/processed/brt_station_daily.csv"), header=True, schema="date DATE, station STRING, ridership DOUBLE, method STRING").where("ridership > 0")
FE = spark.read.csv(path("data/processed/brt_feeder_daily.csv"), header=True, schema="date DATE, route STRING, stop STRING, ridership DOUBLE, method STRING, source_issue STRING").where("ridership > 0")

@F.udf(T.StringType())
def period(h):                                   # user-defined function
    return None if h is None else "Morning peak" if 7 <= h <= 9 else "Afternoon peak" if 13 <= h <= 17 else "Midday" if 10 <= h <= 12 else "Early/late"
H = (H.withColumn("year", F.year("date")).withColumn("month", F.month("date")).withColumn("dow", F.date_format("date", "E"))
      .withColumn("day_type", F.when(F.col("dow") == "Sun", "Sunday").when(F.col("dow") == "Sat", "Saturday").otherwise("Weekday")).withColumn("period", period("hour"))).cache()
for n, d in (("hourly", H), ("station", S), ("feeder", FE)): d.createOrReplaceTempView(n)

out(H.groupBy("year").agg(F.sum("ridership").alias("riders"), F.countDistinct("date").alias("days")).withColumn("avg_daily", F.round(F.col("riders") / F.col("days"))).orderBy("year"), "spark_yearly_summary")
out(H.groupBy("hour").pivot("day_type", ["Weekday", "Saturday", "Sunday"]).agg(F.round(F.avg("ridership"))).orderBy("hour"), "spark_pivot_hour_daytype", 17)
out(H.groupBy("year", "period").agg(F.sum("ridership").alias("riders")).withColumn("share_pct", F.round(100 * F.col("riders") / F.sum("riders").over(Window.partitionBy("year")), 1)).orderBy("year", F.desc("riders")), "spark_period_share", 12)
# windows: rank stations within a year, year-on-year change, 7-day moving average
out(spark.sql("""
  WITH y AS (SELECT station, year(date) yr, avg(ridership) avg_daily FROM station GROUP BY station, year(date))
  SELECT station, yr, round(avg_daily) avg_daily, rank() OVER (PARTITION BY yr ORDER BY avg_daily DESC) rnk,
         round(100*(avg_daily / lag(avg_daily) OVER (PARTITION BY station ORDER BY yr) - 1), 1) yoy_pct
  FROM y ORDER BY yr DESC, rnk"""), "sql_station_rank_yoy", 10)
out(spark.sql("""
  WITH d AS (SELECT date, sum(ridership) riders FROM hourly GROUP BY date)
  SELECT date, riders, round(avg(riders) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)) ma7,
         riders - lag(riders, 7) OVER (ORDER BY date) diff_vs_7_rows_back FROM d ORDER BY date"""), "sql_daily_moving_average", 3)
# joins: system vs corridor vs feeder on the same day (left join keeps days without a feeder table)
out(spark.sql("""
  SELECT year(h.date) yr, count(*) days, round(avg(h.r)) system_avg, round(avg(s.r)) corridor_avg, round(avg(f.r)) feeder_avg, round(corr(h.r, s.r), 4) corr_system_corridor
  FROM (SELECT date, sum(ridership) r FROM hourly GROUP BY date) h JOIN (SELECT date, sum(ridership) r FROM station GROUP BY date) s USING (date)
  LEFT JOIN (SELECT date, sum(ridership) r FROM feeder GROUP BY date) f USING (date) GROUP BY year(h.date) ORDER BY yr"""), "sql_join_system_corridor_feeder")
out(FE.groupBy("route").pivot("year", [2021, 2022, 2023]).agg(F.sum("ridership")).orderBy("route") if "year" in FE.columns else FE.withColumn("year", F.year("date")).groupBy("route").pivot("year", [2021, 2022, 2023]).agg(F.sum("ridership")).orderBy("route"), "spark_route_by_year", 11)

# --- retail transactions: cleaning + dimension join (separate dataset, never mixed with BRT)
R0 = spark.read.csv(path("data/raw/public_datasets/online_retail.csv"), header=True, schema="InvoiceNo STRING, StockCode STRING, Description STRING, Quantity INT, InvoiceDate STRING, UnitPrice DOUBLE, CustomerID INT, Country STRING")
R = (R0.withColumn("ts", F.to_timestamp("InvoiceDate", "M/d/yyyy H:mm")).withColumn("is_cancel", F.col("InvoiceNo").startswith("C")).dropDuplicates()
       .withColumn("Description", F.trim(F.regexp_replace("Description", r"\s+", " "))))
sales = R.where("NOT is_cancel AND Quantity > 0 AND UnitPrice > 0").withColumn("amount", F.round(F.col("Quantity") * F.col("UnitPrice"), 2)).cache()
out(spark.createDataFrame([("raw", R0.count()), ("after exact de-duplication", R.count()), ("valid sales", sales.count())], "stage STRING, n_rows LONG"), "retail_cleaning_counts")
prod = R.groupBy("StockCode").agg(F.max_by("Description", F.length("Description")).alias("product"))
sales.createOrReplaceTempView("sales"); prod.createOrReplaceTempView("product")
out(spark.sql("""SELECT * FROM (SELECT s.Country, p.product, round(sum(amount), 2) revenue, row_number() OVER (PARTITION BY s.Country ORDER BY sum(amount) DESC) rn
  FROM sales s JOIN product p USING (StockCode) GROUP BY s.Country, p.product) WHERE rn <= 3 ORDER BY revenue DESC"""), "sql_top_products_by_country", 6)
sales.withColumn("month", F.date_format("ts", "yyyy-MM")).write.mode("overwrite").partitionBy("month").parquet(path("data/processed/parquet/retail_sales"))

# --- sentiment case study: real airline passenger reviews (Skytrax)
@F.pandas_udf("double")
def polarity(s: pd.Series) -> pd.Series:
    from textblob import TextBlob
    return s.fillna("").map(lambda t: TextBlob(t).sentiment.polarity)
A = (spark.read.csv(path("data/raw/public_datasets/skytrax_airline_reviews.csv"), header=True, multiLine=True, escape='"', inferSchema=False)
     .select("airline_name", "author_country", F.to_date("date").alias("date"), "content", "type_traveller", "cabin_flown",
             *[F.col(c).cast("double") for c in ("overall_rating", "seat_comfort_rating", "cabin_staff_rating", "food_beverages_rating", "inflight_entertainment_rating", "ground_service_rating", "wifi_connectivity_rating", "value_money_rating", "recommended")])
     .where("content IS NOT NULL AND recommended IS NOT NULL").dropDuplicates(["airline_name", "date", "content"]).withColumn("polarity", polarity("content"))
     .withColumn("sentiment", F.when(F.col("polarity") > .05, "positive").when(F.col("polarity") < -.05, "negative").otherwise("neutral")))
A.repartition(4).write.mode("overwrite").parquet(path("data/processed/parquet/airline_reviews"))
A = spark.read.parquet(path("data/processed/parquet/airline_reviews"))
out(A.groupBy("sentiment").agg(F.count("*").alias("reviews"), F.round(F.avg("overall_rating"), 2).alias("avg_rating"), F.round(100 * F.avg("recommended"), 1).alias("recommended_pct")).orderBy("sentiment"), "sentiment_vs_rating")
print("corr(polarity, overall_rating) =", round(A.stat.corr("polarity", "overall_rating") if A.where("overall_rating IS NULL").count() == 0 else A.dropna(subset=["overall_rating"]).stat.corr("polarity", "overall_rating"), 3))

# --- error handling: failures are caught by type and explained, not swallowed
for what, job in (("missing column", lambda: H.select("passengers")), ("missing file", lambda: spark.read.parquet(path("data/processed/parquet/nope")))):
    try: job(); raise SystemExit("expected a failure")
    except AnalysisException as e: print(f"caught {what}: {type(e).__name__}: {str(e).splitlines()[0][:110]}")
back = spark.read.parquet(path("data/processed/parquet/spark_yearly_summary")); assert back.agg(F.sum("riders")).first()[0] == H.agg(F.sum("ridership")).first()[0]
spark.stop()
