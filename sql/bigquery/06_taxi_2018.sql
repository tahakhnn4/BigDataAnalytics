-- Case study on bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018 (public, US). Dates limit nothing on an unpartitioned table: check the dry-run bytes first.
-- Q1 trips, distance and fare by hour
SELECT EXTRACT(HOUR FROM pickup_datetime) AS pickup_hour, COUNT(*) AS trips, ROUND(AVG(trip_distance), 2) AS avg_miles, ROUND(AVG(fare_amount), 2) AS avg_fare
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` WHERE trip_distance > 0 AND fare_amount > 0 GROUP BY pickup_hour ORDER BY pickup_hour;
-- Q2 payment type and tipping (cash tips are not recorded by TLC, so compare card trips only)
SELECT payment_type, COUNT(*) AS trips, ROUND(AVG(total_amount), 2) AS avg_total, ROUND(100 * SUM(tip_amount) / SUM(fare_amount), 1) AS tip_pct
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` WHERE fare_amount > 0 GROUP BY payment_type ORDER BY trips DESC;
-- Q3 ten busiest pickup zones
SELECT z.zone_name, z.borough, COUNT(*) AS trips, ROUND(AVG(t.total_amount), 2) AS avg_total
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` AS t JOIN `bigquery-public-data.new_york_taxi_trips.taxi_zone_geom` AS z ON t.pickup_location_id = z.zone_id
GROUP BY z.zone_name, z.borough ORDER BY trips DESC LIMIT 10;
-- Q4 average speed by hour
SELECT EXTRACT(HOUR FROM pickup_datetime) AS pickup_hour, ROUND(SUM(trip_distance) / (SUM(TIMESTAMP_DIFF(dropoff_datetime, pickup_datetime, SECOND)) / 3600), 1) AS avg_mph
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE trip_distance > 0 AND TIMESTAMP_DIFF(dropoff_datetime, pickup_datetime, SECOND) BETWEEN 60 AND 10800 GROUP BY pickup_hour ORDER BY pickup_hour;
