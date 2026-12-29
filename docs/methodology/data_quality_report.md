# Data quality report

## How far the extraction can be trusted
- 154,249 cells were extracted: 149,416 from text, 4,100 by OCR and 733 read by eye. 21 tables were pictures with no text, which a normal PDF parser skips silently.
- All 1,095 hourly columns add up to their printed totals.
- 2022 (69,632,642) and 2023 (74,370,949) match the official annual totals exactly. 2021 comes to 48,007,936, which is 9,007 (0.02%) below the official figure. The cause is not known.
- Operating days match the official 352, 363 and 363.
- OCR columns were accepted only if they added up to the printed total. A wrong pair of digits that cancels out could still remain in a station or stop value. The hourly forecast target uses no OCR.

## Errors found in the official books
| Issue | Evidence | Treatment |
|---|---|---|
| Hourly column for 10 Jan 2021 repeats 9 Jan 2021 | Station total 79,098 against 96,126 the day before | Flagged; left out of training |
| 9 Jan 2023 repeats 31 Dec 2022 | Stations alone counted 222,255 riders, yet the system total says 162,115 | Flagged; reported separately in testing |
| 14 Jan 2023 repeats 14 Feb 2023 | Saturday station total 167,000 against a system total of 275,452 | Same |
| 22 Dec 2023 repeats 21 Dec 2023 | Station total fell to 167,943, system total did not move | Same |
| DR-05 on 319 of 361 days in 2023: "Phase 6 Terminal" holds the sum of the other stops | The row equals that sum exactly. 8 Oct to 18 Nov is printed correctly | Row blanked; otherwise the route is counted twice |
| Station columns around 17-25 Jul 2023 are out of step with their dates | Saturday 22 July looks like a Sunday; 24 and 25 July have equal totals | Kept as printed; not used in forecasting |
| Station totals from 2022 are up to 11 below the sum of their rows | Every page | Row values used |
| DR-3A (90 days), DR-11 (5) and ER-12 (55) totals differ from their rows | Reconciliation table | Row values used |

The annual totals published by TransPeshawar include the copied columns, so the true totals are likely to differ slightly.

## Rules and test
13 rules in `src/validation/data_quality.py`. 480 errors were injected with seed 7, 40 for each of rules 1 to 12. All were caught, and no other row was flagged. Rule 13 finds the copied days in the published data by itself.
