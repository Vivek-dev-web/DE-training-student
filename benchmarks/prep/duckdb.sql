-- Local dry run: point {data} at data/cartwise_data. Run after `dbt build` on the DuckDB target.
CREATE SCHEMA IF NOT EXISTS bench_raw;
CREATE OR REPLACE TABLE bench_raw.orders AS SELECT * FROM read_csv_auto('{data}/orders/*.csv', union_by_name = true);
CREATE OR REPLACE TABLE bench_raw.events AS
SELECT * FROM read_json('{data}/clickstream/*.jsonl', format = 'newline_delimited', ignore_errors = true,
                        columns = {event_id: 'VARCHAR', event_ts: 'TIMESTAMP', event_type: 'VARCHAR',
                                   session_id: 'VARCHAR', customer_id: 'VARCHAR', device: 'VARCHAR',
                                   product_id: 'VARCHAR'});
CREATE OR REPLACE TABLE bench_raw.payments AS
SELECT * FROM read_json('{data}/payments.jsonl', format = 'newline_delimited', union_by_name = true);
CREATE OR REPLACE TABLE bench_raw.inventory AS SELECT * FROM read_parquet('{data}/inventory/*.parquet');
