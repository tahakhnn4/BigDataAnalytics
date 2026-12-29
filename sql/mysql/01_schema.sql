CREATE DATABASE IF NOT EXISTS brt CHARACTER SET utf8mb4;
USE brt;
CREATE TABLE IF NOT EXISTS dim_date (date_key DATE PRIMARY KEY, year SMALLINT, month TINYINT, month_name VARCHAR(9), day_name VARCHAR(9), day_type VARCHAR(8), is_holiday TINYINT, is_ramadan TINYINT, operational TINYINT, copy_error TINYINT);
CREATE TABLE IF NOT EXISTS dim_station (station_id SMALLINT PRIMARY KEY, station VARCHAR(60) NOT NULL UNIQUE, corridor_order TINYINT);
CREATE TABLE IF NOT EXISTS fact_hourly (date_key DATE, hour TINYINT, ridership INT, PRIMARY KEY (date_key, hour), FOREIGN KEY (date_key) REFERENCES dim_date(date_key));
CREATE TABLE IF NOT EXISTS fact_station_daily (date_key DATE, station_id SMALLINT, ridership INT, PRIMARY KEY (date_key, station_id), FOREIGN KEY (date_key) REFERENCES dim_date(date_key), FOREIGN KEY (station_id) REFERENCES dim_station(station_id));
CREATE TABLE IF NOT EXISTS fact_feeder_daily (date_key DATE, route VARCHAR(8), stop VARCHAR(60), ridership INT, PRIMARY KEY (date_key, route, stop), FOREIGN KEY (date_key) REFERENCES dim_date(date_key));
CREATE OR REPLACE VIEW v_monthly AS SELECT d.year, d.month, SUM(f.ridership) riders FROM fact_hourly f JOIN dim_date d USING (date_key) WHERE d.copy_error = 0 GROUP BY d.year, d.month;
