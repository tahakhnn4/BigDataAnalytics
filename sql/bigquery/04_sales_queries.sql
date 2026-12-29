SELECT c.country, COUNT(DISTINCT f.invoice_no) AS invoices, ROUND(SUM(f.amount), 2) AS revenue
FROM sales_dw.fact_sales AS f JOIN sales_dw.dim_customer AS c USING (customer_id) GROUP BY c.country ORDER BY revenue DESC LIMIT 10;
SELECT p.product_name, SUM(f.quantity) AS units, ROUND(SUM(f.amount), 2) AS revenue
FROM sales_dw.fact_sales AS f JOIN sales_dw.dim_product AS p USING (product_id) GROUP BY p.product_name ORDER BY revenue DESC LIMIT 10;
