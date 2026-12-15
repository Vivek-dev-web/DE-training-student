USE ROLE SYSADMIN;
USE SCHEMA raw.cartwise;

-- seed the current table once from the base customer file
INSERT INTO customers_current SELECT * FROM customers
WHERE NOT EXISTS (SELECT 1 FROM customers_current);

CREATE STREAM IF NOT EXISTS s_customers_cdc ON TABLE customers_cdc APPEND_ONLY = TRUE;

CREATE OR REPLACE TASK t_apply_customers
  WAREHOUSE = wh_transform
  SCHEDULE = '5 MINUTE'
WHEN SYSTEM$STREAM_HAS_DATA('raw.cartwise.s_customers_cdc')
AS
MERGE INTO customers_current t
USING (
  SELECT * FROM s_customers_cdc
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED AND s.op = 'U' THEN UPDATE SET
  first_name = COALESCE(s.first_name, t.first_name),
  last_name = COALESCE(s.last_name, t.last_name),
  email = COALESCE(s.email, t.email),
  phone = COALESCE(s.phone, t.phone),
  city = COALESCE(s.city, t.city),
  state = COALESCE(s.state, t.state),
  loyalty_tier = COALESCE(s.loyalty_tier, t.loyalty_tier),
  marketing_opt_in = COALESCE(s.marketing_opt_in, t.marketing_opt_in),
  updated_at = s.change_ts
WHEN NOT MATCHED AND s.op = 'I' THEN INSERT
  (customer_id, first_name, last_name, email, phone, city, state, loyalty_tier, marketing_opt_in, updated_at)
  VALUES (s.customer_id, s.first_name, s.last_name, s.email, s.phone, s.city, s.state,
          s.loyalty_tier, s.marketing_opt_in, s.change_ts);

-- Tasks are created suspended. Resume in class, suspend afterwards to save credits:
-- ALTER TASK t_apply_customers RESUME;

CREATE OR REPLACE DYNAMIC TABLE customers_latest_change
  TARGET_LAG = '10 minutes'
  WAREHOUSE = wh_transform
AS
SELECT * FROM customers_cdc
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1;
