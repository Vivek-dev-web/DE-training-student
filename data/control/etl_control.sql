-- Cartwise metadata-driven ingestion control table (Azure SQL Database)
-- Used on day 18: one generic ADF pipeline loops over the active rows of this table.

IF OBJECT_ID('dbo.etl_control') IS NOT NULL DROP TABLE dbo.etl_control;
CREATE TABLE dbo.etl_control (
    source_id          INT IDENTITY(1,1) PRIMARY KEY,
    source_name        VARCHAR(100)  NOT NULL,
    source_type        VARCHAR(20)   NOT NULL,   -- FILE | SQL | REST
    source_container   VARCHAR(100)  NULL,
    source_path        VARCHAR(400)  NULL,        -- folder / file pattern / relative URL
    source_query       VARCHAR(2000) NULL,        -- for SQL sources
    file_format        VARCHAR(20)   NULL,        -- CSV | JSON | JSONL | PARQUET
    sink_container     VARCHAR(100)  NOT NULL,
    sink_path          VARCHAR(400)  NOT NULL,
    load_type          VARCHAR(20)   NOT NULL,    -- FULL | INCREMENTAL
    watermark_column   VARCHAR(100)  NULL,
    last_watermark     DATETIME2     NULL,
    priority           INT           NOT NULL DEFAULT 100,
    is_active          BIT           NOT NULL DEFAULT 1,
    updated_at         DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);

INSERT INTO dbo.etl_control
 (source_name, source_type, source_container, source_path, source_query, file_format,
  sink_container, sink_path, load_type, watermark_column, last_watermark, priority)
VALUES
 ('stores',        'FILE', 'landing', 'stores.csv',                 NULL, 'CSV',     'bronze', 'stores/',        'FULL',        NULL,         NULL, 10),
 ('products',      'FILE', 'landing', 'products.csv',               NULL, 'CSV',     'bronze', 'products/',      'FULL',        NULL,         NULL, 10),
 ('customers',     'FILE', 'landing', 'customers.csv',              NULL, 'CSV',     'bronze', 'customers/',     'FULL',        NULL,         NULL, 20),
 ('customers_cdc', 'FILE', 'landing', 'customers_cdc/*.csv',        NULL, 'CSV',     'bronze', 'customers_cdc/', 'INCREMENTAL', 'change_ts',  '1900-01-01', 30),
 ('orders_sql',    'SQL',  NULL,      NULL,
     'SELECT * FROM dbo.orders WHERE updated_at > ''@{watermark}'' AND updated_at <= ''@{new_watermark}''',
                                                                          'PARQUET', 'bronze', 'orders/',        'INCREMENTAL', 'updated_at', '1900-01-01', 40),
 ('order_items',   'FILE', 'landing', 'order_items/*.csv',          NULL, 'CSV',     'bronze', 'order_items/',   'INCREMENTAL', NULL,         NULL, 40),
 ('payments',      'FILE', 'landing', 'payments.jsonl',             NULL, 'JSONL',   'bronze', 'payments/',      'FULL',        NULL,         NULL, 50),
 ('clickstream',   'FILE', 'landing', 'clickstream/*.jsonl',        NULL, 'JSONL',   'bronze', 'clickstream/',   'INCREMENTAL', NULL,         NULL, 60),
 ('inventory',     'FILE', 'landing', 'inventory/*.parquet',        NULL, 'PARQUET', 'bronze', 'inventory/',     'INCREMENTAL', NULL,         NULL, 60),
 ('suppliers_api', 'REST', NULL,      'suppliers/page_1.json',      NULL, 'JSON',    'bronze', 'suppliers/',     'FULL',        NULL,         NULL, 70);

-- Audit table written by every pipeline run
IF OBJECT_ID('dbo.etl_audit') IS NOT NULL DROP TABLE dbo.etl_audit;
CREATE TABLE dbo.etl_audit (
    audit_id        BIGINT IDENTITY(1,1) PRIMARY KEY,
    pipeline_run_id VARCHAR(100),
    source_name     VARCHAR(100),
    status          VARCHAR(20),       -- SUCCEEDED | FAILED | SKIPPED
    rows_read       BIGINT,
    rows_written    BIGINT,
    error_message   VARCHAR(4000),
    started_at      DATETIME2,
    ended_at        DATETIME2
);
