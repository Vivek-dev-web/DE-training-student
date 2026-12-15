# Day 23: Auto Loader and Structured Streaming

*Week 5 · Azure Databricks · Day 23* · [Slides (PDF)](../../slides/week05/day23-auto-loader-and-structured-streaming.pdf) · [Concept notes](../../notes/week05/day23-auto-loader-and-structured-streaming.md)

Load only new files, incrementally and exactly once, then de-duplicate a stream with a watermark.

## Objectives

- Ingest files incrementally with Auto Loader
- Let Auto Loader track and evolve schemas
- Use checkpoints and availableNow triggers
- De-duplicate a stream with a watermark

## Lab: Incremental bronze clickstream

Time: about 2 hours.

1. Move days 81–90 of clickstream out of landing/ before you start
2. Build bronze with Auto Loader, source file and load time columns
3. Run it, then copy the 10 held-back files in and run again
4. Count rows in _rescued_data and compare with day 17
5. Build silver with a watermark and de-duplication
6. Record each run’s numInputRows from the stream progress

### Done when

- [ ] Second run reads only new files
- [ ] Third run reads 0 rows
- [ ] Silver unique events match day 17

## Checkpoint: Expected after all 90 days

| Table | Rows |
| --- | --- |
| bronze.clickstream | 200,975 lines (385 with _rescued_data) |
| silver.clickstream | 199,615 unique valid events |

If silver differs, check that duplicates fall within your watermark.

## Reference: today's demo (Drop new files in and watch them load)

```
# landing/clickstream holds days 1–80 only
run_bronze()      # numInputRows: ~178,000
# copy days 81–90 into landing/clickstream, then
run_bronze()      # numInputRows: ~22,000 (only the 10 new files)
run_bronze()      # numInputRows: 0
```

## Code in this repo

- [`databricks/pipelines/`](../../databricks/pipelines/)
- [`databricks/resources/medallion.yml`](../../databricks/resources/medallion.yml)

Previous: [Day 22](../day22/README.md) · Next: [Day 24](../day24/README.md)
