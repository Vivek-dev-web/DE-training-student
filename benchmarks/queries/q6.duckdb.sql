-- q6 payment_attempts_flattened: semi-structured (DuckDB struct + unnest), for the local dry run
SELECT method.type AS method, a.result AS result, COUNT(*) AS attempts
FROM (SELECT method, unnest(attempts) AS a FROM {payments})
GROUP BY ALL
ORDER BY 1, 2
