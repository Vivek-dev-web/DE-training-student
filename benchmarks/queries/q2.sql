-- q2 top_products_by_margin: join + sort
SELECT p.product_id, p.product_name, p.category, SUM(f.gross_margin) AS margin, SUM(f.line_total) AS sales
FROM {fct_sales} f
JOIN {dim_product} p ON p.product_id = f.product_id
GROUP BY p.product_id, p.product_name, p.category
ORDER BY margin DESC
LIMIT 20
