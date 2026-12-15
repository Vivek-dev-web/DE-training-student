-- Cartwise operational source database (Azure SQL Database)
-- Used from day 16: load orders_*.csv into dbo.orders (ADF copy or bcp), then practise
-- watermark and change-tracking loads against it.

IF OBJECT_ID('dbo.orders') IS NOT NULL DROP TABLE dbo.orders;
CREATE TABLE dbo.orders (
    order_id        VARCHAR(12)   NOT NULL PRIMARY KEY,
    order_ts        DATETIME2     NOT NULL,
    customer_id     VARCHAR(10)   NOT NULL,
    store_id        VARCHAR(5)    NOT NULL,
    channel         VARCHAR(10)   NOT NULL,
    order_status    VARCHAR(12)   NOT NULL,
    payment_method  VARCHAR(12)   NOT NULL,
    item_count      INT           NOT NULL,
    order_total     DECIMAL(12,2) NOT NULL,
    currency        CHAR(3)       NOT NULL,
    created_at      DATETIME2     NOT NULL,
    updated_at      DATETIME2     NOT NULL
);
CREATE INDEX ix_orders_updated_at ON dbo.orders(updated_at);

-- Day 21: enable change tracking for the CDC-style incremental lab
ALTER DATABASE CURRENT SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 7 DAYS, AUTO_CLEANUP = ON);
ALTER TABLE dbo.orders ENABLE CHANGE_TRACKING WITH (TRACK_COLUMNS_UPDATED = OFF);

-- Day 21: simulate source changes after the first load
-- UPDATE TOP (500) dbo.orders SET order_status = 'Returned', updated_at = SYSUTCDATETIME()
--   WHERE order_status = 'Completed';
