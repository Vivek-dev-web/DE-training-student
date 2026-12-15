# Day 6: Modern data platforms

*Week 2 · Foundations and Snowflake core · Day 6* · [Slides (PDF)](../../slides/week02/day06-modern-data-platforms.pdf) · [Concept notes](../../notes/week02/day06-modern-data-platforms.md)

Warehouse, lake or lakehouse? Map every Cartwise dataset to where it should land and how it should load.

## Objectives

- Explain the difference between a warehouse, a lake and a lakehouse
- Compare ETL and ELT and say when each fits
- Place Snowflake, Databricks, dbt and ADF in one architecture
- Choose a landing zone and load pattern for each Cartwise dataset

## Lab: Build the Cartwise source inventory

Time: about 2 hours.

1. List all 11 datasets from the data README
2. For each: format, size, grain and key column
3. Pick its load pattern: full, incremental, CDC or streaming
4. Pick its landing zone and its first platform (Snowflake or Databricks)
5. Note the planted issues from your week 1 profiling report
6. Write it up as source_inventory.md and commit it

### Done when

- [ ] 11 rows, one per dataset
- [ ] Every row has a load pattern and a reason
- [ ] Committed to your repo

## Checkpoint: Compare with the reference answer

| Dataset | Pattern | Why |
| --- | --- | --- |
| stores, products | Full | Small reference data that changes rarely |
| orders, order_items | Incremental | Append-heavy, with updated_at and late arrivals |
| customers_cdc | CDC | Has an op column: I, U, D |
| clickstream | Streaming / micro-batch | Files land all day |
| inventory | Daily snapshot | One full Parquet file per day |

Disagreements are fine if the reason is sound.

## Reference: today's demo (One dataset, end to end)

```
landing/clickstream/events_2026-07-01.jsonl     # raw file, as delivered
   -> bronze.clickstream_events                  # loaded as-is, plus file name and load time
   -> silver.clickstream_events                  # parsed, typed, duplicates and bad lines removed
   -> gold.fct_sessions                           # one row per session, ready for reports
   -> Power BI / Snowsight dashboard
```

## Code in this repo

- No code today: a design exercise. Commit your notes to `labs/day06/notes.md`.

Previous: [Day 5](../day05/README.md) · Next: [Day 7](../day07/README.md)
