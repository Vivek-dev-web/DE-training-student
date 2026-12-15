# Day 17: DataFrame API and file reads

*Week 4 · PySpark · Day 17* · [Slides (PDF)](../../slides/week04/day17-dataframe-api-and-file-reads.pdf) · [Concept notes](../../notes/week04/day17-dataframe-api-and-file-reads.md)

Read every Cartwise format with an explicit schema, quarantine the bad lines and write clean Parquet.

## Objectives

- Define explicit schemas with StructType
- Use select, withColumn, filter and the functions module
- Handle nulls, dates and strings
- Choose a read mode and capture corrupt records
- Write Parquet

## Lab: Clean clickstream to Parquet

Time: about 2 hours.

1. Write the explicit schema for clickstream
2. Read all 90 files in PERMISSIVE mode and cache them
3. Write malformed lines to a quarantine folder
4. Drop duplicate events, add event_date, tidy device names
5. Write Parquet partitioned by event_date
6. Repeat for orders with a DDL-string schema

### Done when

- [ ] Counts match the checkpoint
- [ ] Quarantine holds 385 lines
- [ ] Parquet has 90 date folders

## Checkpoint: Expected counts

| Step | Rows |
| --- | --- |
| Lines read | 200,975 |
| Malformed | 385 |
| Valid lines | 200,590 |
| Unique events | 199,615 |

## Reference: today's demo (Load clickstream, catch malformed lines)

```
events.count()                       # 200,975 lines read
bad.count()                          # 385 malformed
good.count()                         # 200,590
good.dropDuplicates(["event_id"]).count()   # 199,615 unique events
```

## Code in this repo

- [`python/cartwise_transforms/`](../../python/cartwise_transforms/)

Previous: [Day 16](../day16/README.md) · Next: [Day 18](../day18/README.md)
