-- Both datasets must be in the US region, like bigquery-public-data.
CREATE SCHEMA IF NOT EXISTS sales_dw OPTIONS (location = 'US');
CREATE SCHEMA IF NOT EXISTS survey   OPTIONS (location = 'US');
