# Day 18 concept notes: Joins, aggregations and windows

*Week 4 · PySpark* · Reading time about 13 minutes ·
[Slides](../../slides/week04/day18-joins-aggregations-and-windows.pdf) · [Lab](../../labs/day18/README.md)

Clean single tables are only the start. Business questions combine tables (sales by store city), summarise them
(daily revenue), compare rows with their neighbours (a 7-day rolling total, the latest change per customer) and
unpack nested data (payment attempts). Today covers the four tools that answer them in Spark: joins, aggregations,
window functions and nested-data functions.

## 1. Join types

`left.join(right, on, how)` combines two DataFrames. The `how` argument decides which rows survive:

| `how` | Keeps | Typical use |
| --- | --- | --- |
| `inner` | Rows with a match on both sides | Sales lines with their order |
| `left` | Every left row, with nulls where no match | Orders with customer details if known |
| `right`, `full` | Every right row / every row from both | Reconciliation |
| `left_semi` | Left rows that **have** a match, left columns only | "Orders from known customers" |
| `left_anti` | Left rows that **have no** match | Orphans: data quality checks |

`left_anti` turns day 3's orphan check into one line:

```python
orphans = orders.join(customers, "customer_id", "left_anti")
orphans.count()          # 280 orders point at unknown customers
```

Semi and anti joins never duplicate left rows, however many matches exist, which makes them the right tool for
"exists" and "not exists" questions. A normal join to a table with duplicate keys multiplies rows; check counts
after joins, exactly as in pandas.

Joining on a column name (`"customer_id"`) keeps one copy of the key. Joining on an expression
(`orders.customer_id == customers.customer_id`) keeps both, and later references become ambiguous. Prefer names
when the columns match, or alias the DataFrames.

## 2. How Spark executes a join

A join is a wide operation: matching keys must meet on the same executor. Spark has two main strategies.

**Shuffle (sort-merge) join.** Both sides are shuffled by the join key, so equal keys land in the same partition,
then sorted and merged. It works for any size but moves both tables across the network.

**Broadcast hash join.** If one side is small, Spark sends a full copy of it to every executor and joins each
partition of the large side locally. **No shuffle** of the large table at all. Spark chooses this automatically
when it estimates a side is below `spark.sql.autoBroadcastJoinThreshold` (10 MB by default), and you can ask for
it explicitly:

```python
from pyspark.sql.functions import broadcast

sales = (items.join(orders, "order_id")
              .join(broadcast(stores), "store_id"))
```

Broadcasting Cartwise's 60 stores to every executor is almost free; shuffling 249,850 order lines to meet them is
not. Broadcast only genuinely small tables: a broadcast that does not fit in executor memory fails the job.

## 3. Aggregations and pivot

`groupBy(...).agg(...)` computes several aggregates in one pass. Alias every result so the output has readable
column names:

```python
daily = (sales
    .groupBy("city", F.to_date("order_ts").alias("day"))
    .agg(F.sum("line_total").alias("sales"),
         F.countDistinct("order_id").alias("orders"),
         F.avg("line_total").alias("avg_line")))
```

Spark aggregates in two phases: each partition computes partial results, then the shuffle brings partial results
for the same key together for the final combine. That is why `groupBy` shuffles far less data than you might
expect: partial sums travel, not raw rows. `countDistinct` is the exception that must ship distinct values; on very
large data `F.approx_count_distinct` is much cheaper and accurate to a few percent.

**Pivot** turns values into columns:

```python
by_channel = (orders.groupBy("store_id")
                    .pivot("channel", ["Store", "Online", "App"])
                    .agg(F.sum("order_total")))
```

Always pass the list of pivot values. Without it Spark first runs a separate job to discover them, and an
unexpected value tomorrow silently adds a column.

## 4. Window functions

A **window function** computes a value for each row from a group of related rows, **without collapsing them**.
`groupBy` gives one row per store; a window gives every store-day row its store's running total. You define the
window in three parts:

- **`partitionBy`**: which rows belong together (per store, per customer).
- **`orderBy`**: the order within the group (by day, by change time).
- **Frame**: which neighbours to include (`rowsBetween(-6, 0)`: this row and the six before it).

```python
from pyspark.sql.window import Window

w7 = Window.partitionBy("store_id").orderBy("day").rowsBetween(-6, 0)
rolling = store_daily.withColumn("sales_7d", F.sum("sales").over(w7))
```

The three families you use constantly:

- **Ranking**: `row_number` (1, 2, 3 with no ties), `rank` (ties share a rank, then gaps), `dense_rank`.
- **Offsets**: `lag` and `lead` read the previous or next row, for day-over-day change or time between events.
- **Aggregates over a frame**: running and rolling sums, averages, minimums.

### The "latest row per key" pattern

The single most useful window pattern in data engineering:

```python
latest = Window.partitionBy("customer_id").orderBy(F.desc("change_ts"))
current = (cdc.withColumn("rn", F.row_number().over(latest))
              .filter("rn = 1")
              .drop("rn"))
```

It deduplicates CDC feeds, picks the newest version of a record and keeps the most recent status. It is the same
logic as Snowflake's `QUALIFY ROW_NUMBER() … = 1` on day 11. Make the ordering deterministic: if two changes share a
timestamp, add a tie-breaker column, or the "latest" row may differ between runs.

`rowsBetween` counts physical rows, so a store with a missing day gets a window spanning eight calendar days.
`rangeBetween` on a numeric day value counts by value instead. For gap-free calendar windows, fill missing days
first (join to a date spine) and then use rows.

A window partitions and sorts data, so it shuffles. A window with no `partitionBy` puts every row in one
partition on one executor; Spark warns about this, and on large data it is a serious bottleneck.

## 5. Nested data: structs, arrays and maps

JSON sources such as Cartwise payments arrive with nesting. Spark represents it with complex types:

- **Struct**: a nested record. Reach into it with dot notation: `F.col("amount.value")`, `F.col("method.card.network")`.
- **Array**: a list. `F.explode` turns each element into its own row; `F.size` counts elements; `F.array_contains`
  tests membership.
- **Map**: key-value pairs, read with `F.col("m")["key"]`.

```python
pay = spark.read.json("data/cartwise_data/payments.jsonl")
flat = pay.select("payment_id", "order_id",
                  F.col("amount.value").alias("amount"),
                  F.col("method.type").alias("method"))
attempts = (pay.select("payment_id", F.explode("attempts").alias("a"))
               .select("payment_id", "a.attempt", "a.result"))
```

`explode` drops rows whose array is empty or null; `explode_outer` keeps them with nulls, which matters when
"payments with no attempts" is itself a fact worth counting. When JSON arrives as a string inside a column,
`F.from_json(col, schema)` parses it into a struct. This is the Spark counterpart of Snowflake's `VARIANT` and
`FLATTEN` from day 9.

## 6. Spark SQL and DataFrames together

Any DataFrame can be queried with SQL after registering it as a temporary view:

```python
events.createOrReplaceTempView("events")
sessions = spark.sql("""
    SELECT session_id, MIN(event_ts) AS started, MAX(event_ts) AS ended,
           MAX(CASE WHEN event_type = 'purchase' THEN 1 ELSE 0 END) AS converted
    FROM events
    GROUP BY session_id
""")
```

SQL and DataFrame code compile to the same plan and run equally fast. Use whichever reads more clearly: SQL for
set logic that analysts should be able to review, DataFrames for logic you want to compose and unit test. Cartwise
has 30,309 distinct sessions.

## Common mistakes

- Using an inner join where `left_anti` or `left_semi` expresses the question.
- Joining on expressions and ending up with two ambiguous key columns.
- Broadcasting a table that is not actually small.
- Pivoting without listing the values.
- Window functions with no `partitionBy` on large data.
- `row_number` ordered by a column with ties, giving different "latest" rows each run.
- `explode` silently dropping rows with empty arrays.

## Check your understanding

1. Which join finds orders whose customer does not exist?
2. Why is a broadcast join faster than a shuffle join for stores?
3. How does a window function differ from `groupBy`?
4. Write the idea, in words, of keeping the latest change per customer.
5. When would you use `explode_outer` instead of `explode`?

<details><summary>Answers</summary>

1. `left_anti` from orders to customers.
2. The small table is copied to every executor, so the large table does not need to be shuffled.
3. It computes over related rows but keeps every row; `groupBy` collapses each group to one row.
4. Number each customer's changes from newest to oldest with `row_number`, then keep number 1.
5. When rows with empty or null arrays must still appear in the result.

</details>

## Interview questions

- What join strategies does Spark use, and when does it broadcast?
- How would you compute a 7-day rolling total per store in Spark?
- How do you deduplicate records to keep the latest version of each?

## Go deeper

- Spark documentation: [DataFrame.join](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.join.html),
  [window functions in SQL](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-window.html),
  [join hints](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html)
- [PySpark cheat sheet](https://github.com/kevinschaich/pyspark-cheatsheet) by Kevin Schaich (MIT)
- [Spark syntax](https://github.com/ericxiao251/spark-syntax), worked notebooks on joins, windows and nested data
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/): the module on joins and aggregations at scale
