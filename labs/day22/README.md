# Day 22: Delta Lake

*Week 5 · Azure Databricks · Day 22* · [Slides (PDF)](../../slides/week05/day22-delta-lake.pdf) · [Concept notes](../../notes/week05/day22-delta-lake.md)

Make the lake reliable: ACID tables, MERGE, Time Travel and schema rules on Cartwise data.

## Objectives

- Explain how the Delta transaction log gives ACID
- Upsert with MERGE
- Query and restore old versions
- Control schema enforcement and evolution
- Maintain tables with OPTIMIZE, liquid clustering and VACUUM

## Lab: Silver tables with history

Time: about 2 hours.

1. Load bronze tables from landing/ for customers, orders, items, payments, CDC
2. Create silver.customers and MERGE the 7 CDC files one day at a time
3. Append payments in two loads, before and after 2026-08-30, with mergeSchema
4. Create silver.orders with liquid clustering on order_date
5. Break a table on purpose and RESTORE it
6. Run OPTIMIZE and read the metrics it returns

### Done when

- [ ] silver.customers matches day 11
- [ ] History shows 7 MERGE commits
- [ ] Payments schema includes the new field

## Checkpoint: Expected values

| Check | Value |
| --- | --- |
| silver.customers after 7 merges | 20,738 (same as Snowflake on day 11) |
| bronze.payments rows | 100,000 |
| Rows with loyalty_points_redeemed | 36,207 |

## Reference: today's demo (Merge a day of CDC, roll back a mistake)

```
%sql
MERGE INTO cartwise.silver.customers ...      -- day 2026-09-29
DESCRIBE HISTORY cartwise.silver.customers;   -- version 1: MERGE, numTargetRowsUpdated ...
UPDATE cartwise.silver.customers SET loyalty_tier = 'Platinum';
RESTORE TABLE cartwise.silver.customers TO VERSION AS OF 1;
```

## Code in this repo

- [`databricks/notebooks/02_delta_merge_cdc.sql`](../../databricks/notebooks/02_delta_merge_cdc.sql)

Previous: [Day 21](../day21/README.md) · Next: [Day 23](../day23/README.md)
