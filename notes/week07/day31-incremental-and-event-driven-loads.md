# Day 31 concept notes: Incremental and event-driven loads

*Week 7 · ADF advanced features and integration* · Reading time about 12 minutes ·
[Slides](../../slides/week07/day31-incremental-and-event-driven-loads.pdf) · [Lab](../../labs/day31/README.md)

Copying a whole table every night stops working as tables grow, and running on a fixed clock stops working when
files arrive at unpredictable times. Today you load only what changed, on time windows that can be replayed, or
the moment a file lands, and you make every run safe to repeat. These are the same ideas as day 4's watermark,
now as production pipelines.

## 1. The watermark pipeline in ADF

The pattern has four steps:

```
Lookup  lkp_old_wm : SELECT last_watermark FROM dbo.etl_control WHERE source_name = 'orders_sql'
Lookup  lkp_new_wm : SELECT MAX(updated_at) AS wm FROM dbo.orders
Copy    cp_delta   : SELECT * FROM dbo.orders
                     WHERE updated_at >  '<old watermark>'
                       AND updated_at <= '<new watermark>'
Script  upd_wm     : UPDATE dbo.etl_control SET last_watermark = '<new watermark>' ...
```

Two details make it correct:

- **Read the new watermark before copying**, and use it as the upper bound. Rows updated while the copy runs are
  then left for the next run instead of being half-included or skipped. Without the upper bound, a row committed
  during the copy with a timestamp below the new maximum could be missed forever.
- **Move the watermark only after the copy succeeds.** The update depends on the copy's *Succeeded* path. If the
  copy fails, the old watermark stays and the next run retries the same range. That is the ADF equivalent of day 4's
  "one transaction": a failure can cause a repeat, never a gap.

Because a failed run can repeat a range, the sink must tolerate repeats: write each run's output to its own path
(named by run ID or window) and merge downstream on a key, as `fct_sales` does with `unique_key`. The test: run
twice with no changes and the second run copies 0 rows; update 500 orders and the next run copies exactly 500.

A watermark column must be reliable: set by the source on every insert and update, never moved backwards, and
indexed so the range query is fast. Watermarks cannot see **deletes**. When deletes matter, use change tracking,
CDC or periodic full comparisons.

## 2. SQL Server change tracking

**Change tracking** is a lightweight SQL Server and Azure SQL feature that records **which rows changed** (by
primary key) and how (insert, update or delete), with a database-wide version number. It does not keep old values,
which makes it much cheaper than full CDC.

```sql
SELECT o.*, ct.SYS_CHANGE_OPERATION
FROM CHANGETABLE(CHANGES dbo.orders, @last_version) ct
LEFT JOIN dbo.orders o ON o.order_id = ct.order_id;

SELECT CHANGE_TRACKING_CURRENT_VERSION();
```

You store the last version instead of a timestamp. Deletes come back as keys with `SYS_CHANGE_OPERATION = 'D'` and
null columns from the join, so the pipeline can delete them downstream. Change tracking keeps history only for a
configured retention period; if a pipeline falls further behind than that, it must do a full reload, which
`CHANGE_TRACKING_MIN_VALID_VERSION()` lets you detect.

**Full CDC** (SQL Server's change data capture, Debezium for other databases) records before and after values of
every change, which suits auditing and SCD type 2, at a higher cost on the source.

## 3. Choosing a trigger

| Trigger | Fires | Good for |
| --- | --- | --- |
| Schedule | On a clock (every day at 06:00) | Simple recurring jobs |
| Tumbling window | Fixed, contiguous, non-overlapping windows, each tracked separately | Backfills, retries per window, dependencies between windows |
| Storage event | When a blob is created or deleted, through Event Grid | Files that arrive at unpredictable times |
| Custom event | On an event published to an Event Grid topic | Signals from other systems |

A **schedule trigger** is fire-and-forget: if a run fails, nothing remembers that the window still needs loading.

A **tumbling window trigger** treats time as a series of windows, each with its own run, state and retry policy:

```json
"type": "TumblingWindowTrigger",
"typeProperties": {
  "frequency": "Hour", "interval": 24,
  "startTime": "2026-09-26T00:00:00Z",
  "maxConcurrency": 1,
  "retryPolicy": { "count": 2, "intervalInSeconds": 300 }
},
"pipeline": { "parameters": {
  "window_start": "@trigger().outputs.windowStartTime",
  "window_end":   "@trigger().outputs.windowEndTime" } }
```

- Setting `startTime` in the past creates a run for every missed window: a **backfill**, with no extra code.
- Each window passes its start and end, so the pipeline loads exactly that slice.
- A failed window can be rerun on its own from the monitor.
- **Dependencies** let one trigger's window wait for another's (load sales for a day only after stores for that
  day), and a self-dependency makes windows run in order.

Frequency and interval cannot be changed after publishing, so choose them carefully.

A **storage event trigger** starts a pipeline when a matching blob appears (`blobPathBeginsWith`,
`blobPathEndsWith`), passing the folder and file name to the pipeline. It removes polling and delays, which suits
partner drops and clickstream files. Make the pipeline handle repeats, because an overwritten or re-uploaded file
fires the trigger again.

## 4. Idempotency and backfills

**Idempotent** means running the same thing twice has the same effect as running it once. It is the property that
makes retries, reruns and backfills safe, and it comes from a few design rules:

- **Parameterise by window**, never by "now". A run for 2026-09-27 must load the same data whenever it runs.
- **Overwrite the window's output** (the day's folder or partition) instead of appending.
- **Merge on keys** downstream so a repeated row updates rather than duplicates.
- **Make side effects safe**: audit rows keyed by run, notifications that say "rerun" when they are.

With these rules, rerunning 2026-09-27 from the monitor produces the same rows, with no duplicates.

## 5. The ADF change data capture resource

ADF also has a top-level **change data capture** resource: a continuously running CDC job set up through a guided
screen, without building a pipeline. It reads changes from sources such as Azure SQL and writes them to targets
such as Delta on ADLS. It was in **public preview** when this course was written. Preview features are fine to
evaluate and demonstrate, but check their status, support terms and limitations before relying on them in
production.

## Common mistakes

- Reading the new watermark after the copy, or not using an upper bound.
- Updating the watermark on the *Completed* path, so failures skip data.
- Appending each run's output to one location, so retries duplicate.
- Using a schedule trigger where windows need retries and backfills.
- Using "now" inside a pipeline instead of the window parameters.
- Expecting a watermark to capture deletes.
- Relying on a preview feature in production without checking its status.

## Check your understanding

1. Why is the new watermark read before the copy?
2. What happens if the copy fails in the watermark pattern?
3. How does a tumbling window trigger backfill three missed days?
4. What does change tracking give you that a watermark cannot?
5. Name two rules that make a pipeline idempotent.

<details><summary>Answers</summary>

1. It fixes the upper bound, so rows changing during the copy are not half-loaded or skipped.
2. The watermark is not moved, so the next run retries the same range.
3. A `startTime` in the past creates one run per missed window, each with its own start and end.
4. Deletes, identified by key and operation.
5. Parameterise by window instead of "now", and overwrite or merge outputs instead of appending.

</details>

## Interview questions

- How do you implement incremental loads in ADF?
- Compare schedule, tumbling window and event triggers.
- What does idempotent mean for a pipeline, and how do you achieve it?

## Go deeper

- Microsoft Learn: [incrementally load data with a watermark](https://learn.microsoft.com/en-us/azure/data-factory/tutorial-incremental-copy-portal),
  [incremental copy with change tracking](https://learn.microsoft.com/en-us/azure/data-factory/tutorial-incremental-copy-change-tracking-feature-portal),
  [tumbling window triggers](https://learn.microsoft.com/en-us/azure/data-factory/how-to-create-tumbling-window-trigger),
  [storage event triggers](https://learn.microsoft.com/en-us/azure/data-factory/how-to-create-event-trigger),
  [change data capture in ADF](https://learn.microsoft.com/en-us/azure/data-factory/concepts-change-data-capture)
- [SQL Server change tracking](https://learn.microsoft.com/en-us/sql/relational-databases/track-changes/about-change-tracking-sql-server)
