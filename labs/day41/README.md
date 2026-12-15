# Day 41: Snowflake vs Azure Databricks

*Week 9 · Comparative study and capstone · Day 41* · [Slides (PDF)](../../slides/week09/day41-snowflake-vs-azure-databricks.pdf) · [Concept notes](../../notes/week09/day41-snowflake-vs-azure-databricks.md)

Compare the two platforms on your own numbers: the same queries, the same dbt build, at 1x and 10x.

## Objectives

- Compare the platforms on architecture and cost model
- Run a fair benchmark
- Turn timings into cost
- Recommend a platform per workload, with evidence

## Lab: Benchmark and recommendation

Time: about 2 hours.

1. Load the 10x dataset into Snowflake and Databricks
2. Run the 8 queries at 1x and 10x on the smallest size of each
3. Run dbt build on both and record time
4. Convert every timing to INR and USD with current list prices
5. Fill the comparison matrix row in the syllabus with your numbers
6. Write a one-page recommendation per workload type

### Done when

- [ ] 16 query results per platform
- [ ] Cost column filled
- [ ] Recommendation committed

## Checkpoint: Your results table

| Query | Snowflake 1x | Snowflake 10x | Databricks 1x | Databricks 10x |
| --- | --- | --- | --- | --- |
| q1 … q8 | s / ₹ | s / ₹ | s / ₹ | s / ₹ |
| dbt build | s / ₹ | s / ₹ | s / ₹ | s / ₹ |

Expect both platforms to be fast at this size; the 10x run is where differences start to show.

## Reference: today's demo (Run the benchmark kit once)

```
$ python benchmarks/run.py --platform snowflake --scale 1 --warehouse XSMALL
q1 daily_sales_by_channel      median 1.8 s
...
$ python benchmarks/run.py --platform databricks --scale 1 --warehouse 2X-Small
q1 daily_sales_by_channel      median 2.4 s
...
```

## Code in this repo

- [`benchmarks/`](../../benchmarks/)

Previous: [Day 40](../day40/README.md) · Next: [Day 42](../day42/README.md)
