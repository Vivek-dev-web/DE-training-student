USE ROLE SYSADMIN;
USE SCHEMA gov.policies;

CREATE MASKING POLICY IF NOT EXISTS pii_email AS (val STRING) RETURNS STRING ->
  CASE WHEN IS_ROLE_IN_SESSION('TRANSFORMER') THEN val
       ELSE REGEXP_REPLACE(val, '.+@', '*****@') END;

CREATE MASKING POLICY IF NOT EXISTS pii_phone AS (val STRING) RETURNS STRING ->
  CASE WHEN IS_ROLE_IN_SESSION('TRANSFORMER') THEN val
       ELSE CONCAT('+91-XXXXX-', RIGHT(val, 5)) END;

CREATE TABLE IF NOT EXISTS store_access (role_name STRING, store_id STRING);

CREATE ROW ACCESS POLICY IF NOT EXISTS rap_store AS (sid STRING) RETURNS BOOLEAN ->
  IS_ROLE_IN_SESSION('TRANSFORMER')
  OR EXISTS (SELECT 1 FROM gov.policies.store_access a
             WHERE a.role_name = CURRENT_ROLE() AND a.store_id = sid);

ALTER TABLE raw.cartwise.customers_current MODIFY COLUMN email SET MASKING POLICY gov.policies.pii_email;
ALTER TABLE raw.cartwise.customers_current MODIFY COLUMN phone SET MASKING POLICY gov.policies.pii_phone;
ALTER TABLE raw.cartwise.orders ADD ROW ACCESS POLICY gov.policies.rap_store ON (store_id);

-- Day 12 lab: a role for Pune store managers
USE ROLE SECURITYADMIN;
CREATE ROLE IF NOT EXISTS store_mgr_pune;
GRANT ROLE store_mgr_pune TO ROLE sysadmin;
GRANT USAGE ON WAREHOUSE wh_report TO ROLE store_mgr_pune;
GRANT USAGE ON DATABASE raw TO ROLE store_mgr_pune;
GRANT USAGE ON SCHEMA raw.cartwise TO ROLE store_mgr_pune;
GRANT SELECT ON TABLE raw.cartwise.orders TO ROLE store_mgr_pune;
USE ROLE SYSADMIN;
INSERT INTO gov.policies.store_access
  SELECT 'STORE_MGR_PUNE', store_id FROM raw.cartwise.stores WHERE city = 'Pune';
