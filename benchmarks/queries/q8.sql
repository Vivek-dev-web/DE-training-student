-- q8 distinct_customers_per_city_month: distinct count
SELECT s.city, DATE_TRUNC('month', f.order_date) AS month, COUNT(DISTINCT f.customer_id) AS customers
FROM {fct_sales} f
JOIN {dim_store} s ON s.store_id = f.store_id
GROUP BY s.city, DATE_TRUNC('month', f.order_date)
ORDER BY s.city, month
