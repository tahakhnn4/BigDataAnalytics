"""Downloads any source file that is missing and records SHA-256 hashes in data/raw/manifest.csv."""
import csv, hashlib, urllib.request
from pathlib import Path
RAW = Path(__file__).resolve().parents[2] / "data/raw"; T = "https://transpeshawar.pk/wp-content/uploads"; G = "https://raw.githubusercontent.com"
FILES = {
 "brt_reports/zu_peshawar_ridership_2021.pdf": f"{T}/2023/09/Annual-Ridership-Book-2021.pdf", "brt_reports/zu_peshawar_ridership_2022.pdf": f"{T}/2023/08/BRT-Annual-Ridership-Book-2022.pdf", "brt_reports/zu_peshawar_ridership_2023.pdf": f"{T}/2025/07/Ridership-Book-Report-2023.pdf",
 "public_datasets/online_retail.csv": f"{G}/databricks/Spark-The-Definitive-Guide/master/data/retail-data/all/online-retail-dataset.csv", "public_datasets/skytrax_airline_reviews.csv": f"{G}/quankiquanki/skytrax-reviews-dataset/master/data/airline.csv",
 "public_datasets/coffee_survey.csv": f"{G}/rfordatascience/tidytuesday/main/data/2024/2024-05-14/coffee_survey.csv",
 "public_datasets/yellow_tripdata_2018-03_excerpt.csv": f"{G}/ammar1y/Data-Science-Research-Project/master/Code%20Notebooks/NYC_taxi_data/yellow_tripdata_2018-03.csv", "public_datasets/taxi_zone_lookup.csv": f"{G}/ammar1y/Data-Science-Research-Project/master/Code%20Notebooks/NYC_taxi_data/additional_files/taxi_zone_lookup.csv"}
rows = []
for rel, url in FILES.items():
    f = RAW / rel; f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists(): print("downloading", rel); urllib.request.urlretrieve(url, f)
    rows.append((rel, f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest(), url))
with open(RAW / "manifest.csv", "w", newline="") as o: csv.writer(o).writerows([("file", "bytes", "sha256", "url"), *rows])
print(len(rows), "files present; manifest written")
