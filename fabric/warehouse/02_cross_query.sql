-- Day 49: one statement across the warehouse and the lakehouse.
SELECT s.region,
       SUM(f.sales)  AS sales,
       COUNT(DISTINCT c.customer_id) AS customers
FROM dbo.fct_daily_sales AS f
JOIN dbo.dim_store AS s ON s.store_id = f.store_id
JOIN lh_cartwise.dbo.fct_sales AS l ON l.store_id = f.store_id AND l.order_date = f.order_date
JOIN lh_cartwise.dbo.dim_customer AS c ON c.customer_id = l.customer_id
GROUP BY s.region
ORDER BY sales DESC;
