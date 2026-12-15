-- Lakeflow Spark Declarative Pipelines (formerly DLT), day 24.
-- landing_path is set in the pipeline configuration by the bundle.

CREATE OR REFRESH STREAMING TABLE bronze_orders
COMMENT 'Orders as delivered, one row per CSV line'
AS SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('${landing_path}/orders/', format => 'csv', header => true,
                       schemaHints => 'order_total DECIMAL(12,2), item_count INT');

CREATE OR REFRESH STREAMING TABLE bronze_customers_cdc
AS SELECT *, _metadata.file_path AS source_file
FROM STREAM read_files('${landing_path}/customers_cdc/', format => 'csv', header => true,
                       schemaHints => 'change_ts TIMESTAMP, marketing_opt_in BOOLEAN');

CREATE OR REFRESH STREAMING TABLE bronze_clickstream
AS SELECT *, _metadata.file_path AS source_file
FROM STREAM read_files('${landing_path}/clickstream/', format => 'json',
                       rescuedDataColumn => '_rescued_data');
