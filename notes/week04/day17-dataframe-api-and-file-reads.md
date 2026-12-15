# Day 17 concept notes: DataFrame API and file reads

*Week 4 · PySpark* · Reading time about 12 minutes ·
[Slides](../../slides/week04/day17-dataframe-api-and-file-reads.pdf) · [Lab](../../labs/day17/README.md)

Today you do in Spark what you did in Python on day 2 and in pandas on day 3: read every format safely, set bad
records aside, clean columns and write the result. The ideas are the same; what changes is that the code now
runs in parallel over all 90 days of clickstream at once, and the choices you make about schemas and file layout
start to matter for speed.

## 1. DataFrames and columns

A Spark **DataFrame** is a distributed table with a schema: named, typed columns, with rows spread across
partitions. Most work is done with **column expressions** from `pyspark.sql.functions`, imported by convention as
`F`:

```python
from pyspark.sql import functions as F

clean = (
    events
    .withColumn("event_date", F.to_date("event_ts"))
    .withColumn("device", F.lower(F.trim("device")))
    .withColumn("is_known_customer", F.col("customer_id").isNotNull())
    .filter(F.col("event_type").isin("page_view", "search", "product_view",
                                     "add_to_cart", "remove_from_cart", "checkout_start", "purchase"))
)
```

- **`select`** chooses and computes columns; **`withColumn`** adds or replaces one; **`filter`** (or `where`)
  keeps rows; **`drop`** removes columns.
- **`F.col("name")`** refers to a column. Expressions combine with `&` (and), `|` (or) and `~` (not), and each
  comparison needs its own parentheses: `(F.col("a") > 1) & (F.col("b") == "x")`.
- **`F.when(cond, value).otherwise(other)`** is SQL's `CASE WHEN`.
- **Nulls** behave as in SQL: comparisons with null are neither true nor false, so `filter(F.col("x") != "a")`
  drops null rows too. Use `isNull()`, `isNotNull()`, `F.coalesce()` and `fillna()` deliberately.

The functions module has hundreds of built-in functions for strings, dates, arrays, JSON and maths. They run
inside the JVM and are optimised by Catalyst, so check it before writing your own logic in Python (day 19).

Keep each chained line to one idea. A pipeline that reads top to bottom as a list of steps is easy to review and
easy to turn into functions on day 20.

## 2. Explicit schemas

`inferSchema=True` makes Spark read the data once just to guess the types, then again to load it. The guesses
can also be wrong: an ID column of digits becomes an integer and loses leading zeros, and a column that is
numeric in the first files and text in later ones is typed by whatever Spark happened to sample.

An **explicit schema** is faster and safer:

```python
from pyspark.sql.types import StringType, StructField, StructType, TimestampType

event_schema = StructType([
    StructField("event_id", StringType()),
    StructField("event_ts", TimestampType()),
    StructField("event_type", StringType()),
    StructField("session_id", StringType()),
    StructField("customer_id", StringType()),
    StructField("device", StringType()),
    StructField("city", StringType()),
    StructField("page", StringType()),
    StructField("product_id", StringType()),
    StructField("search_term", StringType()),
    StructField("_corrupt_record", StringType()),
])
```

A **DDL string** is a shorter way to write the same thing:
`"order_id STRING, order_ts TIMESTAMP, order_total DECIMAL(12,2)"`. Use `DECIMAL` rather than `DOUBLE` for money:
floating point cannot represent most decimal amounts exactly, and totals drift.

The schema is also documentation and a contract. When a vendor adds or renames a field, an explicit schema makes
the change visible instead of silently reshaping your data.

## 3. Read modes and corrupt records

What should Spark do when a line does not match the schema? You choose with the `mode` option:

| Mode | On a bad line | Use when |
| --- | --- | --- |
| `PERMISSIVE` (default) | Keeps the row with nulls, and stores the raw text in a corrupt-record column | You want to quarantine bad lines |
| `DROPMALFORMED` | Drops the row silently | Rarely: you lose the evidence |
| `FAILFAST` | Fails the read | The data must be perfect, such as reference files |

The quarantine pattern combines `PERMISSIVE` with a named corrupt-record column that is part of the schema:

```python
events = (
    spark.read.schema(event_schema)
    .option("mode", "PERMISSIVE")
    .option("columnNameOfCorruptRecord", "_corrupt_record")
    .json("data/cartwise_data/clickstream/*.jsonl")
    .cache()
)
bad = events.filter("_corrupt_record IS NOT NULL")
good = events.filter("_corrupt_record IS NULL").drop("_corrupt_record")
bad.select("_corrupt_record").write.mode("overwrite").text("out/quarantine/clickstream")
```

Why the `.cache()`? Spark refuses a query on raw JSON or CSV that references *only* the corrupt-record column,
because the column is produced during parsing and optimisations could skip it. Caching the parsed result first
avoids that restriction and avoids parsing the files twice.

On Cartwise clickstream, 200,975 lines are read, 385 are malformed and land in quarantine, and the remaining
200,590 hold 975 exact duplicates, leaving 199,615 unique events. Record those numbers in the run log: a
quarantine count that jumps from 385 to 40,000 tomorrow is a signal that something upstream broke.

## 4. Duplicates

`dropDuplicates(["event_id"])` keeps one row per event ID, chosen arbitrarily. That is fine for exact duplicates,
which is what Cartwise plants. When duplicates differ (two versions of the same record), choose which to keep
explicitly with a window and `row_number` ordered by a timestamp (day 18), rather than leaving it to chance.
`dropDuplicates` is a wide transformation: it shuffles.

## 5. Dates, strings and time zones

Most cleaning uses a handful of functions: `F.to_date`, `F.to_timestamp` with a format, `F.date_trunc`,
`F.trim`, `F.lower`, `F.regexp_replace`, `F.split` and `F.concat_ws`.

Time zones need care, as on day 2. Spark stores timestamps internally in UTC and displays them in the session time
zone (`spark.sql.session.timeZone`). Set the session time zone explicitly, usually to UTC, so a job gives the same
answer on your laptop in Pune and on a cluster in another region. Convert for display with
`F.from_utc_timestamp(col, "Asia/Kolkata")`.

## 6. Writing Parquet

Silver data is written as Parquet (and, from next week, Delta, which is Parquet plus a transaction log):

```python
(clean.write
      .mode("overwrite")
      .partitionBy("event_date")
      .parquet("out/silver/clickstream"))
```

- **Save modes**: `overwrite` replaces the target, `append` adds to it, `errorifexists` (the default) fails if it
  exists, `ignore` does nothing if it exists. Choose deliberately: `append` in a job that may be rerun creates
  duplicates.
- **`partitionBy`** writes one folder per value (`event_date=2026-07-01/`). Readers that filter on the partition
  column skip whole folders, which is called **partition pruning**. Partition only on low-cardinality columns that
  are commonly filtered, typically dates. Partitioning by `customer_id` creates thousands of tiny folders and
  makes everything slower.
- Spark writes **one file per task**, so the number of output files depends on partitioning. Day 19 covers
  controlling it.

The output folder is a dataset, not a file: Spark writes many part files plus a `_SUCCESS` marker. Always read it
back as a folder.

## 7. CSV and other formats

The same reader handles CSV (`header`, `sep`, `quote`, `escape` and `multiLine` options), JSON, Parquet, ORC and,
on Databricks, Delta. Reading Parquet needs no schema because it carries its own; you can still pass one to
enforce expectations. Reading many files with a glob (`orders/*.csv`) or a folder treats them as one DataFrame,
and the `_metadata.file_path` column (or `F.input_file_name()` in older versions) records which file each row came
from, the Spark equivalent of day 3's `source_file`.

## Common mistakes

- Relying on `inferSchema` for production jobs.
- Using `DOUBLE` for money.
- `DROPMALFORMED` in a pipeline nobody audits, so bad data disappears silently.
- Filtering on `!=` and forgetting nulls are removed too.
- `mode("append")` in a job that gets rerun.
- Partitioning output by a high-cardinality column.
- Treating Spark's output folder as a single file.

## Check your understanding

1. Give two reasons to prefer an explicit schema over `inferSchema`.
2. What happens to a malformed JSON line in `PERMISSIVE` mode with a corrupt-record column?
3. Why cache before filtering on `_corrupt_record`?
4. Why should money be `DECIMAL` rather than `DOUBLE`?
5. When is `partitionBy("event_date")` a good choice, and when is partitioning a bad idea?

<details><summary>Answers</summary>

1. Spark does not read the data twice to guess, and types are exactly what you intend (IDs stay text).
2. The row is kept with null fields, and the raw line is stored in the corrupt-record column.
3. Spark will not run a query on raw files that references only that column; caching parses once and allows it.
4. Floating point cannot represent most decimal amounts exactly, so totals drift.
5. When readers commonly filter by date and there are a modest number of dates; not for high-cardinality columns.

</details>

## Interview questions

- How do you handle corrupt or malformed records when reading files in Spark?
- How would you choose a partitioning scheme for output files?
- What are the differences between `overwrite` and `append`, and what risks does each carry?

## Go deeper

- Spark documentation: [data sources](https://spark.apache.org/docs/latest/sql-data-sources.html),
  [JSON files](https://spark.apache.org/docs/latest/sql-data-sources-json.html),
  [PySpark functions reference](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/functions.html)
- [PySpark cheat sheet](https://github.com/cartershanklin/pyspark-cheatsheet) by Carter Shanklin, task-oriented
  snippets (CC0)
- [PySpark style guide](https://github.com/palantir/pyspark-style-guide) by Palantir (MIT)
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/): modules on the DataFrame API and Spark SQL
  data sources
