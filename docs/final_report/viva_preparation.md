# Viva preparation

**Why did the strict model fail?** It used a straight-line trend. In 2021-22 ridership was recovering from COVID, so the line pointed steeply up and the model expected about 280,000 riders a day in 2023. The real average was about 205,000. Two years cannot separate recovery from lasting growth.

**Why not switch to gradient boosting, which scored better on 2023?** Because I would be choosing a model by its test score. Then 2023 is no longer unseen data. The model was chosen by cross-validation inside 2021-22, and I report what happened.

**Is the day-ahead model leaking?** No. Its weights are frozen on 2021-22. For each day it uses only totals from earlier days, which an operator would have that evening. A test checks this. It is still a different question from forecasting the whole year in advance, so the two are reported separately.

**Does it beat a simple rule?** On RMSE yes: 30,807 against 44,417. On mean absolute error no: 22,600 against 22,347. Large misses shrink, but on a typical day "same as last week" is just as good. On Sundays the simple rule is better.

**Why is MAPE 23% when WAPE is 11%?** MAPE divides by each day's riders. On 11 May 2023 only 5,057 riders were recorded, so one miss gives an error of several thousand percent. WAPE divides total error by total riders.

**How do you know the extraction is right?** Every hourly column adds up to its printed total, and the 2022 and 2023 totals match the official figures exactly.

**How did you find the copied columns?** Two dates should never have the same 17 hourly values. Four pairs do. The station table is recorded separately, and it shows which date in each pair is wrong.

**Was Spark distributed?** No. It ran in local mode with two threads. The same code reads HDFS or a cluster by changing `BDA_BASE` and `BDA_MASTER`.

**What does the watermark do?** It is the latest event time seen minus two days. Spark can drop state older than that. The five events dated 1 November were dropped for this reason.

**How does recovery work?** The checkpoint stores which files were read and the deduplication state. After a stop halfway, the restart read only the new files: 391 events in, 391 out, none repeated.

**Why add a salt?** Customer numbers have five digits, so anyone can hash all of them. That attack recovered 4,338 of 4,338 unsalted IDs and none of the salted ones. This is pseudonymisation, not anonymisation.

**Why leave out overall_rating in classification?** It is nearly the same thing as "recommended", so including it would make the score meaningless.

**Is the classifier fair across cabins?** Accuracy is similar (0.92 to 0.98), but false positives are higher in Business Class (0.147) than Economy (0.083) for logistic regression. Base rates differ too: 69% of Business reviewers recommend, against 54% in Economy.
