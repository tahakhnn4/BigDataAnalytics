-- Import data/processed/retail_transactions_for_sheets.csv into Google Sheets, share it with your account, then paste its URL.
CREATE OR REPLACE EXTERNAL TABLE sales_dw.stg_transactions_sheet (
  InvoiceNo STRING, StockCode STRING, Description STRING, Quantity INT64, InvoiceDate STRING, UnitPrice FLOAT64, CustomerID INT64, Country STRING)
OPTIONS (format = 'GOOGLE_SHEETS', uris = ['PASTE_YOUR_SHEET_URL'], skip_leading_rows = 1);
CREATE OR REPLACE TABLE sales_dw.stg_transactions AS SELECT * FROM sales_dw.stg_transactions_sheet;
