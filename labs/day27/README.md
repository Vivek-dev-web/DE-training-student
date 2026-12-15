# Day 27: Copy activity in depth

*Week 6 · Azure Data Factory and Azure Functions · Day 27* · [Slides (PDF)](../../slides/week06/day27-copy-activity-in-depth.pdf) · [Concept notes](../../notes/week06/day27-copy-activity-in-depth.md)

Copy a database table and a paged REST API into the lake, with parameters, partitions and fault tolerance.

## Objectives

- Parameterise datasets and pipelines
- Copy SQL to Parquet partitioned by date
- Page through a REST API with pagination rules
- Skip and log bad rows
- Tune copy performance

## Lab: Two reusable copy pipelines

Time: about 2 hours.

1. Load the 90 order CSVs into Azure SQL dbo.orders (Copy from landing/)
2. Build pl_copy_sql_to_parquet with a run_date parameter
3. Run it for 2026-07-01 and check the row count
4. Build pl_copy_suppliers with pagination
5. Turn on fault tolerance and a session log for the SQL copy
6. Commit both pipelines through a pull request

### Done when

- [ ] dbo.orders holds 100,000 rows
- [ ] 2026-07-01 Parquet holds the checkpoint count
- [ ] 80 suppliers copied

## Checkpoint: Expected values

| Run | Rows |
| --- | --- |
| CSV → dbo.orders (all 90 files) | 100,000 |
| SQL → Parquet for 2026-07-01 (by order date) | 857 (848 in that day’s file, 9 arrived late) |
| REST suppliers | 80 from 4 pages |

## Reference: today's demo (Copy the supplier API)

```
Pipeline: pl_copy_suppliers
  Copy  REST (page_1.json ... page_4.json)  ->  landing/suppliers/suppliers.json

Run output:
  rowsRead      : 80
  rowsCopied    : 80
  pages followed: 4
```

## Code in this repo

- [`adf/`](../../adf/)
- [`data/control/`](../../data/control/)

Previous: [Day 26](../day26/README.md) · Next: [Day 28](../day28/README.md)
