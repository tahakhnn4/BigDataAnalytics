# Build the Power BI dashboard (about 30 minutes)

Power BI Desktop was not available where this project was built, so there is no .pbix file yet. The data, DAX, Power Query code and theme are ready.

1. **Get data > Text/CSV** for `dim_date`, `fact_hourly`, `fact_station_daily`, `fact_feeder_daily` and `fact_forecast_2023`. Load `dim_station` from the JSON file and `brt_monthly_summary` from Excel. The queries are in `dashboard/power_query.m`.
2. **Model view:** make these relationships one-to-many, single direction.
   - `dim_date[date_key]` to `date_key` in all four fact tables
   - `dim_station[station_id]` to `fact_station_daily[station_id]`
   - Mark `dim_date` as the date table.
3. **View > Themes > Browse** and choose `dashboard/theme.json`. Add the measures, columns and tables from `dashboard/measures.dax`.
4. In Power Query, turn on **Column quality**, **Column distribution** and **Column profile** for the profiling exercise, and set profiling to the entire dataset.
5. Build four pages, each with slicers for year and day type.

| Page | Visuals |
|---|---|
| Overview | Cards (Total Riders, Average Daily Riders, Operating Days, YoY %), daily line, monthly columns by year |
| Demand | Matrix of hour by weekday with colour scale, line by hour with day type as legend, area chart by period |
| Stations and routes | Bar of station averages, treemap of feeder routes, table with Station Rank |
| Forecast 2023 | Line of actual and forecast, scatter of actual against forecast, cards for MAE and WAPE |

**Checks:** with no filter on copy errors, Total Riders must show 69,632,642 for 2022 and 74,370,949 for 2023. Forecast MAE must be about 22,600.

Do not add corridor and feeder totals together. Some stops appear in both tables, so the sum is larger than system ridership.
