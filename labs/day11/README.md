# Day 11: Change processing: streams, tasks and dynamic tables

*Week 3 · Snowflake advanced and dbt · Day 11* · [Slides (PDF)](../../slides/week03/day11-change-processing-streams-tasks-and-dynamic-tables.pdf) · [Concept notes](../../notes/week03/day11-change-processing-streams-tasks-and-dynamic-tables.md)

Apply a week of customer changes in Snowflake, first with a stream and a task, then with a dynamic table.

## Objectives

- Capture changes with a stream
- Apply them with MERGE inside a scheduled task
- Chain tasks into a graph
- Replace hand-built pipelines with a dynamic table
- Pick the right tool for each case

## Lab: Keep customers in sync

Time: about 2 hours.

1. Create customers_current from customers.csv
2. Create the CDC table, its stream and the MERGE task
3. Load the 7 CDC files one day at a time and run the task after each
4. Count updates that hit deleted customers and log them
5. Build the latest change per customer as a dynamic table and check it refreshes
6. Write two lines on which approach you would ship and why

### Done when

- [ ] customers_current matches the checkpoint
- [ ] Task history shows 7 successful runs
- [ ] Dynamic table refreshes within its lag

## Checkpoint: Expected after all 7 files

| Measure | Value |
| --- | --- |
| CDC rows loaded | 4,200 (I 1,030 · U 2,871 · D 299) |
| Distinct customers deleted | 296 |
| customers_current rows (one MERGE per file) | 20,738 |

Why not 20,734 (20,000 + 1,030 − 296)? In 4 cases a later update in the same file hides a delete.

## Reference: today's demo (Watch a stream fill and empty)

```
COPY INTO raw.cartwise.customers_cdc FROM @stg_cartwise/customers_cdc/
  PATTERN = '.*2026-09-29.*';
SELECT COUNT(*) FROM raw.cartwise.s_customers_cdc;   -- 600
EXECUTE TASK raw.cartwise.t_apply_customers;
SELECT COUNT(*) FROM raw.cartwise.s_customers_cdc;   -- 0 after the task commits
```

## Code in this repo

- [`setup/snowflake_bootstrap.sql`](../../setup/snowflake_bootstrap.sql)
- [`snowflake/`](../../snowflake/)

Previous: [Day 10](../day10/README.md) · Next: [Day 12](../day12/README.md)
