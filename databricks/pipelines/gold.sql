CREATE OR REFRESH MATERIALIZED VIEW gold_daily_sales
COMMENT 'Completed sales by day, city and channel'
AS SELECT o.order_date, s.city, o.channel,
          SUM(o.order_total) AS sales, COUNT(*) AS orders
FROM silver_orders o
JOIN ${catalog}.silver.stores s USING (store_id)
WHERE o.order_status = 'Completed'
GROUP BY ALL;
