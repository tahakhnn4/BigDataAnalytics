-- Project query: share of each day's riders carried in the busiest three hours
WITH ranked AS (SELECT date, hour, ridership, ROW_NUMBER() OVER (PARTITION BY date ORDER BY ridership DESC) AS rn, SUM(ridership) OVER (PARTITION BY date) AS day_total
  FROM sales_dw.brt_hourly WHERE operational = 1 AND copy_error = 0 AND ridership IS NOT NULL)
SELECT EXTRACT(YEAR FROM date) AS year, ROUND(100 * SUM(ridership) / SUM(day_total / 3), 1) AS top3_hour_share_pct FROM ranked WHERE rn <= 3 GROUP BY year ORDER BY year;
