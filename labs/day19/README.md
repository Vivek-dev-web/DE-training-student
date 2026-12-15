# Day 19: PySpark performance tuning

*Week 4 · PySpark · Day 19* · [Slides (PDF)](../../slides/week04/day19-pyspark-performance-tuning.pdf) · [Concept notes](../../notes/week04/day19-pyspark-performance-tuning.md)

Find what makes a Spark job slow, fix it, and prove the fix with plans and timings.

## Objectives

- Control partitions with repartition and coalesce
- Explain adaptive query execution
- Detect and fix data skew
- Cache only when it pays
- Pick built-in functions over Python UDFs

## Lab: Tune a slow job on 10x data

Time: about 2 hours.

1. Generate 10x orders with python data/generate_data.py --scale 10
2. Write the slow version: Python UDF, no broadcast, 200 shuffle partitions, many small output files
3. Time it and save the explain plan
4. Fix it step by step: built-ins, broadcast, fewer partitions, coalesce before write
5. Time each step
6. Write tuning_report.md with a table of steps and timings

### Done when

- [ ] At least three changes measured
- [ ] Plans saved before and after
- [ ] Report committed

## Checkpoint: Typical results (your times will differ)

| Change | Effect |
| --- | --- |
| Python UDF → built-in | Largest single gain |
| Broadcast stores | Removes one shuffle |
| 200 → 8 shuffle partitions on a laptop | Fewer tiny tasks |
| coalesce before write | Far fewer files |

Report your own numbers; the order of gains is what to compare.

## Reference: today's demo (Find and fix a skewed join)

```
spark.conf.set("spark.sql.adaptive.enabled", "false")
skewed.join(stores, "store_id").groupBy("city").count().collect()   # note time; one slow task

spark.conf.set("spark.sql.adaptive.enabled", "true")
skewed.join(broadcast(stores), "store_id").groupBy("city").count().collect()
# Stages tab: the long task is gone
```

## Code in this repo

- [`python/cartwise_transforms/`](../../python/cartwise_transforms/)

Previous: [Day 18](../day18/README.md) · Next: [Day 20](../day20/README.md)
