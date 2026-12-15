-- Removes everything snowflake_bootstrap.sql and the labs created. Irreversible after Time Travel.
USE ROLE ACCOUNTADMIN;
DROP DATABASE IF EXISTS raw_dev;
DROP DATABASE IF EXISTS raw;
DROP DATABASE IF EXISTS analytics;
DROP DATABASE IF EXISTS gov;
DROP WAREHOUSE IF EXISTS wh_load;
DROP WAREHOUSE IF EXISTS wh_transform;
DROP WAREHOUSE IF EXISTS wh_report;
DROP RESOURCE MONITOR IF EXISTS rm_weekly;
DROP ROLE IF EXISTS reporter;
DROP ROLE IF EXISTS transformer;
DROP ROLE IF EXISTS loader;
