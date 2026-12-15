# Day 10: Snowflake data features

*Week 2 · Foundations and Snowflake core · Day 10* · [Slides (PDF)](../../slides/week02/day10-snowflake-data-features.pdf) · [Concept notes](../../notes/week02/day10-snowflake-data-features.md)

Time Travel, zero-copy cloning and secure views: the features that make Snowflake forgiving to work in.

## Objectives

- Query a table as it was in the past
- Recover dropped or damaged tables
- Create zero-copy clones for development
- Expose data safely with secure views

## Lab: Dev clone and recovery runbook

Time: about 2 hours.

1. Clone RAW into RAW_DEV and grant it to transformer
2. Delete cancelled orders in RAW_DEV and confirm RAW is unchanged
3. Drop stores, then UNDROP it
4. Damage orders with an UPDATE, then restore it with clone and SWAP
5. Create the v_store_sales secure view for reporter
6. Write recovery_runbook.md: the steps for each kind of accident

### Done when

- [ ] RAW_DEV exists and differs from RAW
- [ ] orders total back to 55,098,957.40
- [ ] Runbook committed

## Checkpoint: Checkpoint values

| Check | Expected |
| --- | --- |
| RAW orders after restore | 100,000 rows, total 55,098,957.40 |
| RAW_DEV orders after delete | 96,057 rows |
| Completed revenue in v_store_sales | 51,314,271.81 |
| Busiest day | 2026-08-15 (the planted sale) |

Amounts are in INR.

## Reference: today's demo (Break it, then fix it)

```
UPDATE raw.cartwise.orders SET order_total = 0;   -- oops: no WHERE
SELECT LAST_QUERY_ID();                               -- note this id

CREATE TABLE raw.cartwise.orders_restored CLONE raw.cartwise.orders
  BEFORE (STATEMENT => '<that id>');
ALTER TABLE raw.cartwise.orders SWAP WITH raw.cartwise.orders_restored;
SELECT SUM(order_total) FROM raw.cartwise.orders;    -- 55,098,957.40
```

## Code in this repo

- [`setup/snowflake_bootstrap.sql`](../../setup/snowflake_bootstrap.sql)
- [`snowflake/`](../../snowflake/)

## Quiz

Quiz 2 runs at the end of today: [`quizzes/quiz02.md`](../../quizzes/quiz02.md).

Previous: [Day 9](../day09/README.md) · Next: [Day 11](../day11/README.md)
