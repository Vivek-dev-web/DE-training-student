CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_channel  EXPECT (channel IN ('Store', 'Online', 'App')) ON VIOLATION DROP ROW,
  CONSTRAINT positive_total EXPECT (order_total >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT known_customer EXPECT (customer_id IS NOT NULL)
)
AS SELECT * EXCEPT (_rescued_data), to_date(order_ts) AS order_date
FROM STREAM(bronze_orders);

CREATE OR REFRESH STREAMING TABLE silver_clickstream (
  CONSTRAINT parsed EXPECT (_rescued_data IS NULL AND event_id IS NOT NULL) ON VIOLATION DROP ROW
)
AS SELECT * FROM STREAM(bronze_clickstream)
   WATERMARK event_ts DELAY OF INTERVAL 2 HOURS;

-- SCD type 2 customers with AUTO CDC (older docs: APPLY CHANGES INTO).
CREATE OR REFRESH STREAMING TABLE dim_customer;

CREATE FLOW customers_cdc_flow AS AUTO CDC INTO dim_customer
FROM STREAM(bronze_customers_cdc)
KEYS (customer_id)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY change_ts
COLUMNS * EXCEPT (op, source_file, _rescued_data)
STORED AS SCD TYPE 2;
