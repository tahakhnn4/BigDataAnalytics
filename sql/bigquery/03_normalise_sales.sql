-- Staging -> star schema
CREATE OR REPLACE TABLE sales_dw.dim_product AS
SELECT StockCode AS product_id, COALESCE(MAX(IF(UPPER(Description) = Description, TRIM(Description), NULL)), MAX(TRIM(Description))) AS product_name FROM sales_dw.stg_transactions WHERE StockCode IS NOT NULL GROUP BY StockCode;
CREATE OR REPLACE TABLE sales_dw.dim_customer AS
SELECT CustomerID AS customer_id, MIN(Country) AS country FROM sales_dw.stg_transactions WHERE CustomerID IS NOT NULL GROUP BY CustomerID;
CREATE OR REPLACE TABLE sales_dw.fact_sales AS
SELECT DISTINCT InvoiceNo AS invoice_no, StockCode AS product_id, CustomerID AS customer_id, PARSE_TIMESTAMP('%m/%d/%Y %H:%M', InvoiceDate) AS invoice_ts,
       Quantity AS quantity, UnitPrice AS unit_price, ROUND(Quantity * UnitPrice, 2) AS amount
FROM sales_dw.stg_transactions WHERE NOT STARTS_WITH(InvoiceNo, 'C') AND Quantity > 0 AND UnitPrice > 0;
