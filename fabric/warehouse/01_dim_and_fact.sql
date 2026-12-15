-- Day 49: warehouse wh_cartwise. Lakehouse tables are readable by three-part name from the warehouse.
CREATE TABLE dbo.dim_store AS
SELECT store_id, store_name, city, region, store_format
FROM lh_cartwise.dbo.stores;

CREATE TABLE dbo.fct_daily_sales AS
SELECT order_date,
       store_id,
       COUNT(DISTINCT order_id) AS orders,
       SUM(line_total)          AS sales
FROM lh_cartwise.dbo.fct_sales
GROUP BY order_date, store_id;

-- Checkpoint: total 51,314,271.81, busiest day 2026-08-15
SELECT CAST(SUM(sales) AS DECIMAL(18, 2)) AS total FROM dbo.fct_daily_sales;

SELECT TOP (1) order_date, SUM(sales) AS sales
FROM dbo.fct_daily_sales
GROUP BY order_date
ORDER BY sales DESC;
