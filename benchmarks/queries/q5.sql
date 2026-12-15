-- q5 tier_at_order_time: range join against the SCD2 customer dimension
SELECT c.loyalty_tier, COUNT(DISTINCT f.order_id) AS orders, SUM(f.line_total) AS sales
FROM {fct_sales} f
JOIN {dim_customer} c
  ON c.customer_id = f.customer_id
 AND f.order_date >= CAST(c.valid_from AS DATE)
 AND (c.valid_to IS NULL OR f.order_date < CAST(c.valid_to AS DATE))
GROUP BY c.loyalty_tier
ORDER BY sales DESC
