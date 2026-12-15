-- Day 32. Replace <tenant> and <you>. After creating each integration run DESC INTEGRATION,
-- open the consent URL and grant Snowflake's app the role it lists on the storage account
-- (Storage Blob Data Reader for the stage, Storage Queue Data Contributor for the queue).
USE ROLE ACCOUNTADMIN;

CREATE STORAGE INTEGRATION IF NOT EXISTS si_adls
  TYPE = EXTERNAL_STAGE STORAGE_PROVIDER = 'AZURE' ENABLED = TRUE
  AZURE_TENANT_ID = '<tenant>'
  STORAGE_ALLOWED_LOCATIONS = ('azure://st<you>devcartwise.blob.core.windows.net/landing/');

CREATE NOTIFICATION INTEGRATION IF NOT EXISTS ni_adls
  ENABLED = TRUE TYPE = QUEUE NOTIFICATION_PROVIDER = AZURE_STORAGE_QUEUE
  AZURE_STORAGE_QUEUE_PRIMARY_URI = 'https://st<you>devcartwise.queue.core.windows.net/snowpipe'
  AZURE_TENANT_ID = '<tenant>';

GRANT USAGE ON INTEGRATION si_adls TO ROLE sysadmin;
GRANT USAGE ON INTEGRATION ni_adls TO ROLE sysadmin;

USE ROLE SYSADMIN;
USE SCHEMA raw.cartwise;
CREATE STAGE IF NOT EXISTS stg_adls
  URL = 'azure://st<you>devcartwise.blob.core.windows.net/landing/'
  STORAGE_INTEGRATION = si_adls;

CREATE PIPE IF NOT EXISTS p_clickstream AUTO_INGEST = TRUE INTEGRATION = 'NI_ADLS' AS
  COPY INTO clickstream (v, _source_file)
  FROM (SELECT $1, METADATA$FILENAME FROM @stg_adls/clickstream/)
  FILE_FORMAT = (TYPE = JSON);
-- An Event Grid subscription on the storage account must send BlobCreated events to the queue.
