-- Databricks notebook source
-- Day 21: run as a metastore or catalog admin. Replace <storage>.
-- The storage credential is easiest to create in Catalog Explorer (External data > Credentials)
-- using the access connector created by setup/azure_main.bicep.

CREATE EXTERNAL LOCATION IF NOT EXISTS loc_landing
  URL 'abfss://landing@<storage>.dfs.core.windows.net/'
  WITH (STORAGE CREDENTIAL cred_cartwise);

CREATE CATALOG IF NOT EXISTS cartwise;
CREATE SCHEMA IF NOT EXISTS cartwise.bronze;
CREATE SCHEMA IF NOT EXISTS cartwise.silver;
CREATE SCHEMA IF NOT EXISTS cartwise.gold;
CREATE SCHEMA IF NOT EXISTS cartwise.gov;
CREATE VOLUME IF NOT EXISTS cartwise.bronze.files;

GRANT USE CATALOG ON CATALOG cartwise TO `account users`;
GRANT READ FILES ON EXTERNAL LOCATION loc_landing TO `account users`;

-- COMMAND ----------
LIST 'abfss://landing@<storage>.dfs.core.windows.net/';
