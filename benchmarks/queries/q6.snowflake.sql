-- q6 payment_attempts_flattened: semi-structured (Snowflake VARIANT + FLATTEN)
SELECT p.v:method.type::STRING AS method, a.value:result::STRING AS result, COUNT(*) AS attempts
FROM {payments} p,
     LATERAL FLATTEN(input => p.v:attempts) a
GROUP BY 1, 2
ORDER BY 1, 2
