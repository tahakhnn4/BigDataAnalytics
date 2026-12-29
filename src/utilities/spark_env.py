"""One Spark session factory. BDA_BASE chooses storage: a local folder (default) or hdfs://localhost:9000/user/<you>/brt"""
import os, re, subprocess, sys
from pathlib import Path
from pyspark.sql import SparkSession
ROOT = Path(__file__).resolve().parents[2]
BASE = os.environ.get("BDA_BASE", ROOT.as_uri())
os.environ.setdefault("PYSPARK_PYTHON", sys.executable); os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)

def path(rel): return f"{BASE}/{rel}"

def check_java():
    j = Path(os.environ["JAVA_HOME"]) / "bin/java" if os.environ.get("JAVA_HOME") else "java"
    v = subprocess.run([str(j), "-version"], capture_output=True, text=True).stderr
    m = re.search(r'version "(\d+)', v)
    if not m or int(m.group(1)) not in (11, 17): raise SystemExit(f"Spark 3.5 needs Java 11 or 17; set JAVA_HOME. Found: {v.splitlines()[-1] if v else 'no java'}")
    return m.group(1)

def get(app):
    check_java()
    s = (SparkSession.builder.appName(app).master(os.environ.get("BDA_MASTER", "local[2]")).config("spark.driver.memory", "3g")
         .config("spark.sql.shuffle.partitions", "8").config("spark.ui.showConsoleProgress", "false").config("spark.sql.session.timeZone", "UTC")
         .config("spark.driver.extraJavaOptions", "-Dio.netty.tryReflectionSetAccessible=true")     # Arrow needs this on Java 9+
         .config("spark.sql.legacy.timeParserPolicy", "CORRECTED").getOrCreate())
    s.sparkContext.setLogLevel("ERROR"); return s
