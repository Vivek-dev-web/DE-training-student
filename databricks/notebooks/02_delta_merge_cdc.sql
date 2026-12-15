-- Databricks notebook source
-- Day 22: MERGE one CDC file at a time into silver.customers, then Time Travel and RESTORE.

CREATE TABLE IF NOT EXISTS cartwise.silver.customers AS
SELECT * FROM read_files('abfss://landing@<storage>.dfs.core.windows.net/customers.csv',
                         format => 'csv', header => true);

-- COMMAND ----------
-- Repeat for each file date 2026-09-29 .. 2026-10-05
CREATE OR REPLACE TEMP VIEW cdc_batch AS
SELECT * FROM read_files('abfss://landing@<storage>.dfs.core.windows.net/customers_cdc/customers_cdc_2026-09-29.csv',
                         format => 'csv', header => true);

MERGE INTO cartwise.silver.customers t
USING (SELECT * FROM cdc_batch
       QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED AND s.op = 'U' THEN UPDATE SET
  t.city = coalesce(s.city, t.city), t.state = coalesce(s.state, t.state),
  t.loyalty_tier = coalesce(s.loyalty_tier, t.loyalty_tier), t.email = coalesce(s.email, t.email)
WHEN NOT MATCHED AND s.op = 'I' THEN INSERT
  (customer_id, first_name, last_name, email, phone, city, state, loyalty_tier, marketing_opt_in)
  VALUES (s.customer_id, s.first_name, s.last_name, s.email, s.phone, s.city, s.state,
          s.loyalty_tier, s.marketing_opt_in);

-- COMMAND ----------
DESCRIBE HISTORY cartwise.silver.customers;
-- after all 7 files: SELECT COUNT(*) FROM cartwise.silver.customers;  -- 20,738
