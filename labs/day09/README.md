# Day 9: Loading data into Snowflake

*Week 2 · Foundations and Snowflake core · Day 9* · [Slides (PDF)](../../slides/week02/day09-loading-data-into-snowflake.pdf) · [Concept notes](../../notes/week02/day09-loading-data-into-snowflake.md)

Load Cartwise CSV and JSON files into Snowflake with stages, file formats and COPY INTO, and catch the bad rows.

## Objectives

- Create internal stages and file formats
- Load files with COPY INTO and read the load history
- Handle bad rows with ON_ERROR and VALIDATION_MODE
- Store and query JSON with VARIANT and FLATTEN

## Lab: Load every Cartwise file

Time: about 2 hours.

1. Create raw tables for customers, products, stores, orders and order_items
2. PUT all CSV files to the stage and COPY them in
3. Load payments.jsonl into a VARIANT table and flatten payment methods
4. Use VALIDATION_MODE on every file before the real load
5. Write a query comparing row counts with the week 1 profiling report
6. Save every statement in load_raw.sql and commit it

### Done when

- [ ] All five CSV tables and payments loaded
- [ ] Row counts match the checkpoint
- [ ] load_raw.sql reruns without duplicates

## Checkpoint: Expected row counts

| Table | Rows |
| --- | --- |
| stores | 60 |
| products | 1,500 |
| customers | 20,000 |
| orders | 100,000 |
| order_items | 249,850 |
| payments | 100,000 |

Payments by method: UPI 58,163 · CARD 20,013 · WALLET 8,055 · CASH 7,838 · NETBANKING 5,931.

## Reference: today's demo (Load orders and read the history)

```
PUT file://cartwise_data/orders/*.csv @stg_cartwise/orders/ AUTO_COMPRESS=TRUE;
COPY INTO raw.cartwise.orders FROM @stg_cartwise/orders/;
-- 90 files loaded, 100,000 rows

SELECT file_name, row_count, status
FROM information_schema.load_history
ORDER BY last_load_time DESC LIMIT 5;
```

## Code in this repo

- [`setup/snowflake_bootstrap.sql`](../../setup/snowflake_bootstrap.sql)
- [`snowflake/`](../../snowflake/)

Previous: [Day 8](../day08/README.md) · Next: [Day 10](../day10/README.md)
