# Day 31: Incremental and event-driven loads

*Week 7 · ADF advanced features and integration · Day 31* · [Slides (PDF)](../../slides/week07/day31-incremental-and-event-driven-loads.pdf) · [Concept notes](../../notes/week07/day31-incremental-and-event-driven-loads.md)

Load only what changed, on time windows or when files land, and make every run safe to repeat.

## Objectives

- Build a high-watermark incremental load
- Use SQL change tracking
- Choose between schedule, tumbling window and event triggers
- Backfill and rerun windows safely
- Explain the ADF change data capture resource

## Lab: Idempotent incremental pipeline

Time: about 2 hours.

1. Build the watermark pipeline for dbo.orders
2. Run it twice: the second run copies 0 rows
3. Update 500 orders to Returned in Azure SQL and run again
4. Add a tumbling window trigger with a 3-day backfill
5. Add a storage event trigger on landing/clickstream/
6. Drop a clickstream file and watch the pipeline start

### Done when

- [ ] Second run copies 0 rows
- [ ] Third run copies 500
- [ ] Backfilled windows visible in the monitor

## Checkpoint: Expected runs

| Run | Rows copied |
| --- | --- |
| First watermark run | 100,000 |
| Second run, nothing changed | 0 |
| After updating 500 orders | 500 |

## Reference: today's demo (Backfill three days)

```
Trigger tr_orders_daily (tumbling, 24 h, start 2026-09-26)
Publish -> Monitor > Trigger runs
  2026-09-26 00:00 – 2026-09-27 00:00  Succeeded
  2026-09-27 00:00 – 2026-09-28 00:00  Succeeded
  2026-09-28 00:00 – 2026-09-29 00:00  Succeeded
Rerun 2026-09-27 -> same rows, no duplicates (sink overwrites that day’s folder)
```

## Code in this repo

- [`adf/`](../../adf/)

Previous: [Day 30](../day30/README.md) · Next: [Day 32](../day32/README.md)
