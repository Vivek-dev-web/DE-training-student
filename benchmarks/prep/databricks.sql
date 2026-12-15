-- Tables the medallion pipeline does not build. Replace <storage> with your account.
CREATE TABLE IF NOT EXISTS cartwise.bronze.payments AS
SELECT * FROM read_files('abfss://landing@<storage>.dfs.core.windows.net/payments.jsonl', format => 'json');

CREATE TABLE IF NOT EXISTS cartwise.bronze.inventory AS
SELECT * FROM read_files('abfss://landing@<storage>.dfs.core.windows.net/inventory/', format => 'parquet');

-- 10x run: upload the 10x pack to landing_10x/ and run the pipeline into catalog cartwise_10x.
