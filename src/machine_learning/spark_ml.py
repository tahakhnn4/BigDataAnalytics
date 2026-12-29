"""Part 4 in PySpark MLlib. Regression: hourly BRT ridership (fit 2021-22, test 2023). Classification: airline 'recommended'."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
import pandas as pd
from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator, RegressionEvaluator
from pyspark.ml.feature import Imputer, OneHotEncoder, StandardScaler, StringIndexer, VectorAssembler
from pyspark.ml.regression import LinearRegression
from pyspark.ml.tuning import CrossValidator, ParamGridBuilder
from pyspark.sql import functions as F
from src.utilities.calendar_pk import features
from src.utilities.spark_env import get, path
spark = get("brt-ml"); EV = ROOT / "outputs/evaluation"

# ---------------- regression
h = pd.read_csv(ROOT / "data/processed/brt_hourly.csv", parse_dates=["date"]); h = h[(h.operational == 1) & (h.copy_error == 0) & h.ridership.notna()]
c = features(h.date.unique()).reset_index(names="date"); h = h.merge(c, on="date"); h["hour_type"] = h.hour.astype(str) + "_" + h.day_type; h["dow"] = h.dow.astype(str); h["month"] = h.month.astype(str)
h["year"] = h.date.dt.year
h["fold"] = pd.cut(h.date, pd.to_datetime(["2020-12-31", "2021-06-30", "2021-12-31", "2022-06-30", "2022-12-31", "2023-12-31"]), labels=[0, 1, 2, 3, 0]  , ordered=False).astype(int)   # contiguous half-year blocks
h["log_riders"] = __import__("numpy").log1p(h.ridership)
df = spark.createDataFrame(h.drop(columns=["date"]).assign(date=h.date.dt.strftime("%Y-%m-%d"))).cache()
train, test = df.where("year <= 2022"), df.where("year = 2023")
assert train.agg(F.max("date")).first()[0] < "2023-01-01" and df.where("year > 2023").count() == 0
cats, nums = ["hour_type", "dow", "month"], ["sin1", "cos1", "sin2", "cos2", "trend", "ramadan", "holiday", "eid_fitr_day", "eid_fitr_after", "eid_adha_day", "eid_adha_after"]
lr = LinearRegression(featuresCol="features", labelCol="ridership", maxIter=100)
pipe = Pipeline(stages=[StringIndexer(inputCols=cats, outputCols=[x + "_i" for x in cats], handleInvalid="keep"), OneHotEncoder(inputCols=[x + "_i" for x in cats], outputCols=[x + "_v" for x in cats]),
                        VectorAssembler(inputCols=nums, outputCol="num"), StandardScaler(inputCol="num", outputCol="num_s", withMean=True), VectorAssembler(inputCols=[x + "_v" for x in cats] + ["num_s"], outputCol="features"), lr])
grid = ParamGridBuilder().addGrid(lr.regParam, [.1, 10., 100.]).addGrid(lr.elasticNetParam, [0., .5, 1.]).build()
rmse = RegressionEvaluator(labelCol="ridership", metricName="rmse")
cv = CrossValidator(estimator=pipe, estimatorParamMaps=grid, evaluator=rmse, numFolds=4, foldCol="fold").fit(train)
best = cv.bestModel; best.write().overwrite().save(path("models/spark_hourly_elasticnet")); reload = PipelineModel.load(path("models/spark_hourly_elasticnet"))
pr = reload.transform(test).withColumn("prediction", F.greatest(F.col("prediction"), F.lit(0.0))).cache()
base = train.where("date >= '2022-01-01'").groupBy("hour_type").agg(F.avg("ridership").alias("prediction"))
bp = test.join(base, "hour_type")
def reg(d): return {m: RegressionEvaluator(labelCol="ridership", metricName=m).evaluate(d) for m in ("rmse", "mae", "r2")}
rows = [dict(model="Baseline: 2022 mean by hour x day type", subset="2023 all", **reg(bp)), dict(model="MLlib elastic net", subset="2023 all", **reg(pr)), dict(model="MLlib elastic net", subset="2021-22 (fit)", **reg(reload.transform(train)))]
rows += [dict(model="MLlib elastic net", subset="2023 " + t, **reg(pr.where(F.col("day_type") == t))) for t in ("Weekday", "Saturday", "Sunday")]
R = pd.DataFrame(rows); R["cv_rmse"] = min(cv.avgMetrics); bl = best.stages[-1]; R["regParam"], R["elasticNetParam"] = bl.getRegParam(), bl.getElasticNetParam()
R.to_csv(EV / "spark_hourly_regression_metrics.csv", index=False); print(R.round(3).to_string())
pr.select("date", "hour", "day_type", "ridership", F.round("prediction").alias("prediction")).toPandas().to_csv(EV / "spark_hourly_predictions_2023.csv", index=False)

# ---------------- classification: overall_rating is left out, it is nearly the label itself
A = spark.read.parquet(path("data/processed/parquet/airline_reviews")).withColumn("label", F.col("recommended").cast("double")).fillna("Unknown", ["cabin_flown", "type_traveller"])
A = A.withColumn("words", F.size(F.split("content", r"\s+")).cast("double"))
rat = ["seat_comfort_rating", "cabin_staff_rating", "food_beverages_rating", "inflight_entertainment_rating", "ground_service_rating", "wifi_connectivity_rating", "value_money_rating"]
for r in rat: A = A.withColumn(r + "_missing", F.col(r).isNull().cast("double"))
ctr, cte = A.randomSplit([.8, .2], seed=7); ctr = ctr.cache(); cte = cte.cache()
pre = [Imputer(inputCols=rat, outputCols=[r + "_f" for r in rat], strategy="median"), StringIndexer(inputCols=["cabin_flown", "type_traveller"], outputCols=["cab_i", "typ_i"], handleInvalid="keep"),
       OneHotEncoder(inputCols=["cab_i", "typ_i"], outputCols=["cab_v", "typ_v"]), VectorAssembler(inputCols=[r + "_f" for r in rat] + [r + "_missing" for r in rat] + ["polarity", "words"], outputCol="num"),
       StandardScaler(inputCol="num", outputCol="num_s"), VectorAssembler(inputCols=["num_s", "cab_v", "typ_v"], outputCol="features")]
rows, conf = [], []
maj = cte.groupBy("label").count().orderBy(F.desc("count")).first(); rows.append(dict(model="Majority class", accuracy=maj["count"] / cte.count()))
for name, est, f in (("Logistic Regression", LogisticRegression(maxIter=100), "spark_clf_logistic"), ("Random Forest (100 trees, depth 5)", RandomForestClassifier(numTrees=100, maxDepth=5, seed=7), "spark_clf_random_forest")):
    Pipeline(stages=pre + [est]).fit(ctr).write().overwrite().save(path("models/" + f)); p = PipelineModel.load(path("models/" + f)).transform(cte).cache()
    m = {k: MulticlassClassificationEvaluator(metricName=v, metricLabel=1.0).evaluate(p) for k, v in (("accuracy", "accuracy"), ("precision", "precisionByLabel"), ("recall", "recallByLabel"), ("f1", "fMeasureByLabel"))}
    m["roc_auc"] = BinaryClassificationEvaluator().evaluate(p); m["pr_auc"] = BinaryClassificationEvaluator(metricName="areaUnderPR").evaluate(p); rows.append(dict(model=name, **m))
    conf.append(p.groupBy("label", "prediction").count().toPandas().assign(model=name))
    # fairness: error rates by cabin
    g = p.groupBy("cabin_flown").agg(F.count("*").alias("n"), F.avg("label").alias("base_rate"), F.avg((F.col("label") == F.col("prediction")).cast("double")).alias("accuracy"),
        (F.sum(F.when((F.col("label") == 0) & (F.col("prediction") == 1), 1).otherwise(0)) / F.sum(F.when(F.col("label") == 0, 1))).alias("false_positive_rate"),
        (F.sum(F.when((F.col("label") == 1) & (F.col("prediction") == 0), 1).otherwise(0)) / F.sum(F.when(F.col("label") == 1, 1))).alias("false_negative_rate")).toPandas().assign(model=name)
    g.to_csv(EV / f"bias_by_cabin_{f}.csv", index=False); print(g.round(3).to_string())
C = pd.DataFrame(rows).assign(n_train=ctr.count(), n_test=cte.count()); C.to_csv(EV / "classification_metrics.csv", index=False); pd.concat(conf).to_csv(EV / "classification_confusion.csv", index=False)
print(C.round(4).to_string()); print(pd.concat(conf).to_string()); spark.stop()
