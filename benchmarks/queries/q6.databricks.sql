-- q6 payment_attempts_flattened: semi-structured (Databricks struct + explode)
SELECT method.type AS method, a.result AS result, COUNT(*) AS attempts
FROM {payments}
LATERAL VIEW explode(attempts) t AS a
GROUP BY method.type, a.result
ORDER BY 1, 2
