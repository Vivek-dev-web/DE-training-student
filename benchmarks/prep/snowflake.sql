-- Typed view over the raw VARIANT clickstream (bad lines were never loaded: ON_ERROR = CONTINUE on day 9).
CREATE OR REPLACE VIEW raw.cartwise.v_clickstream AS
SELECT v:event_id::STRING        AS event_id,
       v:event_ts::TIMESTAMP_NTZ AS event_ts,
       v:event_type::STRING      AS event_type,
       v:session_id::STRING      AS session_id,
       v:customer_id::STRING     AS customer_id,
       v:device::STRING          AS device,
       v:product_id::STRING      AS product_id
FROM raw.cartwise.clickstream;

-- 10x run: regenerate the data with  python data/generate_data.py --scale 10 --out data/cartwise_10x
-- then load it into a second database (raw_10x, analytics_10x) with the same scripts and point config.yaml at it.
