-- q3 rolling_7d_sales_per_store: window functions
WITH daily AS (
    SELECT store_id, order_date, SUM(line_total) AS sales
    FROM {fct_sales}
    GROUP BY store_id, order_date
)
SELECT store_id, order_date, sales,
       SUM(sales) OVER (PARTITION BY store_id ORDER BY order_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS sales_7d
FROM daily
ORDER BY store_id, order_date
