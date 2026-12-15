# Day 11 concept notes: Change processing: streams, tasks and dynamic tables

*Week 3 · Snowflake advanced and dbt* · Reading time about 13 minutes ·
[Slides](../../slides/week03/day11-change-processing-streams-tasks-and-dynamic-tables.pdf) ·
[Lab](../../labs/day11/README.md)

Data does not arrive once. Customers move, change tier, unsubscribe and close their accounts, and the source
system sends those changes as a feed. Today you keep a `customers_current` table in step with a week of Cartwise
change files, first by hand with a stream and a scheduled task, then declaratively with a dynamic table.

## 1. Change data capture in one paragraph

**Change data capture (CDC)** means sending every insert, update and delete as its own record instead of sending
the whole table again. Cartwise `customers_cdc` files have one row per change, with an `op` column (`I`, `U` or
`D`), the customer ID, the changed values and a `change_ts`. Applying CDC correctly needs three things: process
each change **once**, apply changes for the same customer **in order**, and handle **deletes**, which no
watermark-based incremental load can see.

## 2. Streams: an offset on a table

A Snowflake **stream** records changes made to a table since the stream was last consumed. It is not a copy of
the data. It is a bookmark (an **offset**) in the table's version history. Querying the stream returns the rows
changed between that bookmark and now, with three extra columns:

- `METADATA$ACTION`: `INSERT` or `DELETE`.
- `METADATA$ISUPDATE`: `TRUE` when the insert/delete pair represents an update.
- `METADATA$ROW_ID`: a stable ID for the row.

```sql
CREATE STREAM raw.cartwise.s_customers_cdc
  ON TABLE raw.cartwise.customers_cdc
  APPEND_ONLY = TRUE;
```

An **append-only** stream only tracks inserts, which is exactly right for a landing table that only ever has
files appended. A standard stream also tracks updates and deletes on the table itself, which you want when the
source table is changed in place.

The crucial rule: **a stream's offset moves forward only when it is read inside a DML statement that commits**
(an `INSERT`, `MERGE`, `UPDATE` or `CREATE TABLE AS`). A plain `SELECT` does not consume it, so you can inspect a
stream as often as you like. If the `MERGE` fails and rolls back, the offset does not move and the same changes
are offered again next time. That gives you **exactly-once** processing without writing any bookkeeping yourself.

A stream relies on the table's Time Travel history. If it is not consumed for longer than the retention period
(extended up to 14 days for streams by default), it becomes **stale** and must be recreated. Consume streams
regularly.

## 3. MERGE: applying inserts, updates and deletes

`MERGE` compares a source with a target on a key and acts on each match:

```sql
MERGE INTO raw.cartwise.customers_current t
USING (
  SELECT * FROM raw.cartwise.s_customers_cdc
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED AND s.op = 'U' THEN UPDATE SET
  city = COALESCE(s.city, t.city),
  loyalty_tier = COALESCE(s.loyalty_tier, t.loyalty_tier),
  email = COALESCE(s.email, t.email),
  updated_at = s.change_ts
WHEN NOT MATCHED AND s.op = 'I' THEN INSERT (...) VALUES (...);
```

Three details make or break it:

- **One source row per key.** If the source has two changes for the same customer, `MERGE` either fails with a
  "duplicate row" error or applies them in an undefined order. `QUALIFY ROW_NUMBER() … = 1` keeps only the latest
  change per customer in each batch. `QUALIFY` filters on a window function result, like `HAVING` does for
  aggregates.
- **Partial updates.** Cartwise update rows only carry the fields that changed, so `COALESCE(s.city, t.city)`
  keeps the old value when the change says nothing about it.
- **Changes to customers who no longer exist.** Some updates arrive for customers already deleted. `WHEN MATCHED`
  cannot match them, so they are silently ignored. Count and log them rather than letting them vanish: they
  usually point at a source system bug.

### Why the checkpoint is 20,738, not 20,734

After all seven files, 20,000 starting customers plus 1,030 inserts minus 296 deleted customers would suggest
20,734. The real answer with one `MERGE` per file is 20,738. In four cases a customer is deleted and then updated
**in the same file**; keeping only the latest change per customer keeps the update, which matches nothing after
the delete, so the delete is lost. This is a real design decision, not a bug in the lab: you could apply deletes
after updates, or keep deleted customers as **tombstones** with an `is_deleted` flag. The point is to choose on
purpose.

## 4. Tasks: scheduling SQL

A **task** runs a SQL statement or stored procedure on a schedule, or after another task finishes:

```sql
CREATE TASK raw.cartwise.t_apply_customers
  WAREHOUSE = wh_transform
  SCHEDULE = '5 MINUTE'
WHEN SYSTEM$STREAM_HAS_DATA('raw.cartwise.s_customers_cdc')
AS
  MERGE INTO raw.cartwise.customers_current ...;

ALTER TASK raw.cartwise.t_apply_customers RESUME;
```

- `SCHEDULE` takes an interval or a cron expression (`USING CRON 0 6 * * * Asia/Kolkata`).
- The `WHEN SYSTEM$STREAM_HAS_DATA(...)` condition is checked without starting the warehouse, so an empty stream
  costs nothing. Without it, the warehouse would wake every five minutes for no work.
- New tasks are created **suspended**. Forgetting `RESUME` is the most common "my task never runs".
- `EXECUTE TASK` runs it once immediately, which is useful for testing.
- `TABLE(information_schema.task_history())` shows every run, its state and any error.
- Omitting `WAREHOUSE` creates a **serverless** task, where Snowflake manages compute and bills it separately.

Tasks can form a **task graph** (a DAG): a root task on a schedule, child tasks declared with `AFTER parent_task`.
That is enough orchestration for pipelines that live entirely inside Snowflake. Pipelines that span several
systems are usually orchestrated outside, by Data Factory in this course.

## 5. Dynamic tables: declare the result

Stream plus task plus `MERGE` is powerful, and it is a lot of moving parts to keep a table up to date. A
**dynamic table** flips the approach: you write the query that defines the result, and Snowflake keeps the table
refreshed.

```sql
CREATE DYNAMIC TABLE raw.cartwise.customers_latest
  TARGET_LAG = '10 minutes'
  WAREHOUSE = wh_transform
AS
SELECT *
FROM raw.cartwise.customers_cdc
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1;
```

- **`TARGET_LAG`** says how stale the table may become. Snowflake schedules refreshes to stay within it. Longer
  lag means fewer refreshes and lower cost.
- Snowflake refreshes **incrementally** when the query allows it, processing only changed source data, and falls
  back to a full refresh when it cannot. The refresh mode is visible in the table's details.
- Dynamic tables can read other dynamic tables, forming a pipeline where each step declares its lag, or uses
  `TARGET_LAG = DOWNSTREAM` to refresh only when a consumer needs it.

## 6. Choosing between them

| Need | Use |
| --- | --- |
| Custom `MERGE` logic, deletes, logging, side effects | Stream and task |
| A query result kept fresh with little code | Dynamic table |
| Several dependent steps | Chained dynamic tables or a task graph |
| Exactly-once processing of each change, with control over it | Stream and task |

Dynamic tables are declarative: less code, less to break, but less control. Streams and tasks are imperative: more
code, full control. Many teams use dynamic tables by default and fall back to streams and tasks where the logic
demands it. dbt's incremental models and snapshots (days 14–15) are a third route to the same goal, with the
advantage of living in version control alongside the rest of the transformations.

## Common mistakes

- Expecting a `SELECT` to consume a stream, or being surprised that a failed `MERGE` leaves changes in it.
- Merging a batch with several changes per key.
- Forgetting `RESUME` on a new task.
- Running a task on a schedule without `SYSTEM$STREAM_HAS_DATA`, paying for empty runs.
- Letting a stream go stale.
- Ignoring updates that match deleted rows.

## Check your understanding

1. What moves a stream's offset forward?
2. Why does the `MERGE` source keep only the latest change per customer?
3. Why is the final customer count 20,738 and not 20,734?
4. What does `TARGET_LAG` control?
5. When would you choose a stream and task over a dynamic table?

<details><summary>Answers</summary>

1. Reading it in a DML statement that commits.
2. `MERGE` needs one source row per key; several would fail or apply in an undefined order.
3. In four cases a later update in the same file replaced a delete, so the delete was never applied.
4. How out of date the dynamic table may become, which drives how often it refreshes.
5. When you need custom `MERGE` logic, side effects such as logging, or explicit control of exactly-once
   processing.

</details>

## Interview questions

- How would you implement CDC in Snowflake?
- What happens to a stream if the consuming task fails halfway?
- Compare streams and tasks with dynamic tables.

## Go deeper

- Snowflake documentation: [introduction to streams](https://docs.snowflake.com/en/user-guide/streams-intro),
  [introduction to tasks](https://docs.snowflake.com/en/user-guide/tasks-intro),
  [dynamic tables](https://docs.snowflake.com/en/user-guide/dynamic-tables-about),
  [MERGE](https://docs.snowflake.com/en/sql-reference/sql/merge)
- [Advanced data engineering with Snowflake](https://github.com/Snowflake-Labs/advanced-data-engineering-snowflake),
  Snowflake Labs' course repository
