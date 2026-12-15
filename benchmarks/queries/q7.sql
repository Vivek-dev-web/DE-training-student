-- q7 stockouts_vs_sales: multi-table join
SELECT i.snapshot_date, s.region, COUNT(*) AS stockout_lines,
       SUM(CASE WHEN f.order_item_id IS NOT NULL THEN 1 ELSE 0 END) AS lines_sold_same_day
FROM {inventory} i
JOIN {dim_store} s ON s.store_id = i.store_id
LEFT JOIN {fct_sales} f
  ON f.store_id = i.store_id AND f.product_id = i.product_id AND f.order_date = i.snapshot_date
WHERE i.on_hand_qty = 0
GROUP BY i.snapshot_date, s.region
ORDER BY i.snapshot_date, s.region
