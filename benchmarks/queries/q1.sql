-- q1 daily_sales_by_channel: scan + aggregate
SELECT CAST(order_ts AS DATE) AS order_date, channel, COUNT(*) AS orders, SUM(order_total) AS sales
FROM {orders}
WHERE order_status = 'Completed'
GROUP BY CAST(order_ts AS DATE), channel
ORDER BY order_date, channel
