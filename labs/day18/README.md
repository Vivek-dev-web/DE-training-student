# Day 18: Joins, aggregations and windows

*Week 4 · PySpark · Day 18* · [Slides (PDF)](../../slides/week04/day18-joins-aggregations-and-windows.pdf) · [Concept notes](../../notes/week04/day18-joins-aggregations-and-windows.md)

Answer real Cartwise questions with joins, aggregations, window functions and nested data.

## Objectives

- Pick the right join type and broadcast small tables
- Aggregate and pivot
- Use window functions for ranking, lag and rolling totals
- Flatten nested JSON with explode
- Mix Spark SQL and DataFrames

## Lab: Silver payments, sessions and sales

Time: about 2 hours.

1. Flatten payments: one row per payment and one per attempt
2. Build sessions from clean clickstream: start, end, events, converted
3. Join items, orders and stores (broadcast stores) into sales lines
4. Compute 7-day rolling sales per store
5. Build the current customer table from CDC with row_number
6. Write each result as Parquet under out/silver/

### Done when

- [ ] Five silver outputs
- [ ] Orphans counted with left_anti
- [ ] Window results checked against the checkpoint

## Checkpoint: Expected values

| Check | Value |
| --- | --- |
| Orders with unknown customer (left_anti) | 280 |
| Payments by CARD | 20,013 |
| Distinct sessions | 30,309 |
| City with highest sales (all statuses) | Kochi |

## Reference: today's demo (Rolling 7-day sales per store)

```
store_daily = (sales.groupBy("store_id", F.to_date("order_ts").alias("day"))
                    .agg(F.sum("line_total").alias("sales")))
w7 = Window.partitionBy("store_id").orderBy("day").rowsBetween(-6, 0)
store_daily.withColumn("sales_7d", F.sum("sales").over(w7)) \
           .orderBy(F.desc("sales_7d")).show(5)
```

## Code in this repo

- [`python/cartwise_transforms/`](../../python/cartwise_transforms/)

Previous: [Day 17](../day17/README.md) · Next: [Day 19](../day19/README.md)
