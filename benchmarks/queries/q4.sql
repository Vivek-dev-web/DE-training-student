-- q4 session_conversion: large aggregate + join back to sessions
WITH s AS (
    SELECT session_id, MIN(event_ts) AS started_at,
           MAX(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS purchased
    FROM {events}
    GROUP BY session_id
),
e AS (
    SELECT session_id, device FROM {events} WHERE event_type = 'page_view' GROUP BY session_id, device
)
SELECT CAST(s.started_at AS DATE) AS session_date, e.device, COUNT(*) AS sessions,
       SUM(s.purchased) AS purchasing_sessions,
       ROUND(100.0 * SUM(s.purchased) / COUNT(*), 2) AS conversion_pct
FROM s
JOIN e ON e.session_id = s.session_id
GROUP BY CAST(s.started_at AS DATE), e.device
ORDER BY session_date, e.device
