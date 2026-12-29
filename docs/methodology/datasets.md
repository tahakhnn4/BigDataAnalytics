# Datasets

The BRT data is never merged with the other datasets. Each one serves separate exercises.

| Dataset | Source used | Rows x columns | Period | Used for | Licence |
|---|---|---|---|---|---|
| Zu Peshawar Ridership Data Books 2021, 2022, 2023 | [TransPeshawar downloads](https://transpeshawar.pk/resource-center/downloads/ridership-statistics/) (PDF) | 18,283 hourly, 32,849 station-day and 89,477 stop-day values | Jan 2021 - Dec 2023 | Main project | TransPeshawar copyright and disclaimer, on page 2 of each book |
| Online Retail (UCI) | [Copy in Databricks' Spark guide repository](https://github.com/databricks/Spark-The-Definitive-Guide/tree/master/data/retail-data/all) | 541,909 x 8 | Dec 2010 - Dec 2011 | Cleaning, joins, warehouse, privacy | Check UCI's page before reuse |
| Skytrax airline reviews | [quankiquanki/skytrax-reviews-dataset](https://github.com/quankiquanki/skytrax-reviews-dataset) | 41,390 reviews after cleaning x 20 | to 2015 | Sentiment, classification, bias | Not confirmed; use for coursework only |
| Great American Coffee Taste Test | [TidyTuesday, 14 May 2024](https://github.com/rfordatascience/tidytuesday/tree/main/data/2024/2024-05-14) | see file x 57 | 2023 | Multi-answer survey fields | See the TidyTuesday repository |
| NYC yellow taxi, March 2018 | TLC data, excerpt from [ammar1y's research repository](https://github.com/ammar1y/Data-Science-Research-Project) | 25,000 x 17 | 28 Feb - 1 Mar 2018 | Local test of the taxi SQL | TLC public trip records |
| Taxi zones | same repository | 265 x 4 | - | Join | TLC |

**Taxi limit:** the excerpt covers little more than one night. Use the full BigQuery public table for real 2018 findings.

**Sensitive fields:** the coffee survey also holds gender, ethnicity and political affiliation. They are removed from the processed file because no task needs them.

**Simulated material:** the error-injected BRT copy (`*_error_injected_seed7.csv`) and the file arrivals in the streaming task. Neither is used in any BRT result.
