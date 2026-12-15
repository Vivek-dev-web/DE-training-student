USE ROLE SYSADMIN;
USE SCHEMA raw.cartwise;

CREATE TABLE IF NOT EXISTS stores (
  store_id STRING, store_name STRING, city STRING, state STRING, region STRING,
  store_format STRING, size_sqft INT, open_date DATE, manager_email STRING);

CREATE TABLE IF NOT EXISTS products (
  product_id STRING, product_name STRING, category STRING, sub_category STRING, brand STRING,
  unit_price NUMBER(12,2), cost_price NUMBER(12,2), pack_size STRING, is_active BOOLEAN, launched_date DATE);

CREATE TABLE IF NOT EXISTS customers (
  customer_id STRING, first_name STRING, last_name STRING, email STRING, phone STRING,
  city STRING, state STRING, loyalty_tier STRING, preferred_store_id STRING,
  marketing_opt_in BOOLEAN, signup_date DATE, updated_at TIMESTAMP_NTZ);

CREATE TABLE IF NOT EXISTS customers_cdc (
  op STRING, customer_id STRING, first_name STRING, last_name STRING, email STRING, phone STRING,
  city STRING, state STRING, loyalty_tier STRING, marketing_opt_in BOOLEAN, change_ts TIMESTAMP_NTZ);

CREATE TABLE IF NOT EXISTS orders (
  order_id STRING, order_ts TIMESTAMP_NTZ, customer_id STRING, store_id STRING, channel STRING,
  order_status STRING, payment_method STRING, item_count INT, order_total NUMBER(12,2),
  currency STRING, created_at TIMESTAMP_NTZ, updated_at TIMESTAMP_NTZ);

CREATE TABLE IF NOT EXISTS order_items (
  order_item_id STRING, order_id STRING, line_number INT, product_id STRING, quantity INT,
  unit_price NUMBER(12,2), discount_pct INT, line_total NUMBER(14,2));

CREATE TABLE IF NOT EXISTS payments (v VARIANT, _source_file STRING, _loaded_at TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP());
CREATE TABLE IF NOT EXISTS suppliers_raw (v VARIANT);
CREATE TABLE IF NOT EXISTS clickstream (v VARIANT, _source_file STRING, _loaded_at TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP());

CREATE TABLE IF NOT EXISTS inventory (
  snapshot_date DATE, store_id STRING, product_id STRING, on_hand_qty INT,
  reorder_point INT, on_order_qty INT, last_received_date DATE);

-- current-state customer table maintained by the day 11 task
CREATE TABLE IF NOT EXISTS customers_current LIKE customers;
