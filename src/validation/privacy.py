"""Part 6: masking and salted SHA-2 on the retail customer IDs. BRT data is aggregated and has no personal data."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from pyspark.sql import functions as F
from src.utilities.spark_env import get, path
salt = os.environ.get("BDA_SALT")
if not salt or len(salt) < 16: raise SystemExit("Set BDA_SALT (16+ characters) in the environment. It is never written to disk.")
s = get("privacy"); R = s.read.parquet(path("data/processed/parquet/retail_sales")).where("CustomerID IS NOT NULL"); cid = F.col("CustomerID").cast("string")
P = R.withColumn("customer_masked", F.concat(F.lit("***"), F.substring(cid, -2, 2))).withColumn("customer_key", F.sha2(F.concat(F.lit(salt), F.lit("|"), cid), 256)).drop("CustomerID")
n0, n1 = R.select("CustomerID").distinct().count(), P.select("customer_key").distinct().count(); assert n0 == n1
P.write.mode("overwrite").parquet(path("data/processed/parquet/retail_sales_private"))
unsalted = R.select("CustomerID").distinct().withColumn("h", F.sha2(cid, 256)); guess = s.range(10000, 20000).withColumn("h", F.sha2(F.col("id").cast("string"), 256))
print(f"customers {n0}, distinct salted keys {n1}"); print("unsalted hashes reversed by brute force over 5-digit ids:", unsalted.join(guess, "h").count(), "of", n0)
salted = P.select(F.col("customer_key").alias("h")).distinct(); print("salted hashes reversed by the same attack:", salted.join(guess, "h").count())
g = P.groupBy("Country").agg(F.countDistinct("customer_key").alias("customers")); print("country groups with fewer than 5 customers (suppressed in reports):", g.where("customers < 5").count(), "of", g.count())
P.select("customer_masked", "customer_key", "Country", "amount").limit(5).show(truncate=20); s.stop()
