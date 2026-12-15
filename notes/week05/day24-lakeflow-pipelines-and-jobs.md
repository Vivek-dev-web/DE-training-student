# Day 24 concept notes: Lakeflow pipelines and jobs

*Week 5 · Azure Databricks* · Reading time about 13 minutes ·
[Slides](../../slides/week05/day24-lakeflow-pipelines-and-jobs.pdf) · [Lab](../../labs/day24/README.md)

Over the last two days you wrote bronze and silver by hand: Auto Loader streams, checkpoint folders, `MERGE`
statements and the order to run them in. It works, and it is a lot of plumbing to maintain. Today you declare the
same flow as a **Lakeflow pipeline**, where you describe the tables and their rules and Databricks handles the
order, incremental processing, checkpoints, retries and data-quality metrics. Then you schedule it with
**Lakeflow Jobs**.

A note on names: Databricks renamed these products. **Lakeflow Spark Declarative Pipelines** were previously
**Delta Live Tables (DLT)**, `AUTO CDC` was `APPLY CHANGES`, and **Lakeflow Jobs** were **Databricks Workflows**.
Older documentation, blog posts and interview questions use the old names; the concepts are the same.

## 1. Declarative versus imperative

In **imperative** code you tell the system *how*: read this, then merge into that, then write here, with this
checkpoint. In a **declarative** pipeline you state *what* each table should contain. The pipeline reads every
definition, works out the dependency graph from the references between them, and runs everything in the right
order, incrementally where possible.

You have met this idea twice already: dbt models (day 14) declare tables as queries, and Snowflake dynamic tables
(day 11) declare a result with a freshness target. Lakeflow pipelines apply it to streaming and batch data on the
lakehouse, including ingestion.

## 2. Two kinds of table

**Streaming tables** process each input row once, incrementally. They suit append-only sources: files arriving in
landing, an upstream table that only grows. Bronze and most silver tables are streaming tables.

```sql
CREATE OR REFRESH STREAMING TABLE bronze_orders
AS SELECT *, _metadata.file_path AS source_file
FROM STREAM read_files('/Volumes/cartwise/landing/files/orders/', format => 'csv');
```

`read_files` with `STREAM` is Auto Loader in SQL. `STREAM(...)` around a table name reads it incrementally.

**Materialized views** hold the result of a query and are kept up to date as their inputs change, recomputed
incrementally when Databricks can and fully when it must. They suit aggregations, joins with tables that change
and gold models.

```sql
CREATE OR REFRESH MATERIALIZED VIEW gold_daily_sales AS
SELECT to_date(o.order_ts) AS order_date, s.city, o.channel,
       SUM(o.order_total) AS sales, COUNT(*) AS orders
FROM silver_orders o
JOIN cartwise.silver.stores s USING (store_id)
WHERE o.order_status = 'Completed'
GROUP BY ALL;
```

The rule of thumb: streaming tables for appending data you process once, materialized views for results that must
reflect updates and deletes in their inputs. Pipelines can be written in SQL, as in the course, or in Python with
the same concepts.

## 3. Expectations: data quality built in

An **expectation** is a named rule on a table with an action for rows that break it:

```sql
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT known_customer EXPECT (customer_id IS NOT NULL),
  CONSTRAINT positive_total EXPECT (order_total >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT valid_channel  EXPECT (channel IN ('Store', 'Online', 'App')) ON VIOLATION FAIL UPDATE
)
AS SELECT * FROM STREAM(bronze_orders);
```

| Action | Effect | Use when |
| --- | --- | --- |
| (none) | Keep the row, record the violation | You want to measure a known issue |
| `DROP ROW` | Exclude the row, record it | Bad rows must not reach the table |
| `FAIL UPDATE` | Stop the update | Bad data means something is seriously wrong |

Every run records how many rows passed and failed each expectation, visible in the pipeline UI and queryable from
the pipeline's event log. That turns data quality from a separate test step into part of the pipeline, with
history. Dropped rows are not kept by default; if you need them for investigation, add a quarantine table that
selects the rows failing the same rule.

Expectations play the same role as dbt tests with `severity: warn` or `error`, applied inside the flow rather than
after it.

## 4. AUTO CDC: SCD type 2 without hand-written MERGE

`AUTO CDC` replaces the day 22 `MERGE` and handles the hard parts of CDC for you:

```sql
CREATE OR REFRESH STREAMING TABLE dim_customer;

CREATE FLOW customers_cdc_flow AS AUTO CDC INTO dim_customer
FROM STREAM(bronze_customers_cdc)
KEYS (customer_id)
APPLY AS DELETE WHEN op = 'D'
SEQUENCE BY change_ts
COLUMNS * EXCEPT (op)
STORED AS SCD TYPE 2;
```

- **`KEYS`** identifies the record.
- **`SEQUENCE BY`** orders changes by time, so changes that arrive out of order are still applied in the right
  order. A per-file `MERGE` cannot do this.
- **`APPLY AS DELETE WHEN`** says which rows are deletes.
- **`STORED AS SCD TYPE 2`** keeps history with `__START_AT` and `__END_AT` columns; type 1 keeps only the latest.

Because AUTO CDC orders changes across **all** files, its answer differs from the per-file `MERGE`. With the base
customers fed in as initial inserts, `dim_customer` ends with 20,777 current rows rather than 20,738. The
difference is the planted "update after delete" case: ordered by time, an update arriving after a delete is treated
as an upsert, so some deleted customers come back. Neither number is simply right. The business must decide whether
a deleted customer can be revived by a later update, and you implement that rule explicitly, for example by
filtering such updates in bronze.

## 5. Running a pipeline

A pipeline has settings: target catalog and schema, compute (serverless in the course), and a mode.
**Triggered** mode processes available data and stops, the pipeline equivalent of `availableNow`. **Continuous**
mode keeps running for low latency. **Development** mode reuses compute and does not retry, for fast iteration;
**production** mode retries failures and restarts compute.

The pipeline UI draws the dependency graph (`bronze_orders → silver_orders → gold_daily_sales`), shows row counts
and expectation results per table, and keeps an event log of every update.

## 6. Lakeflow Jobs: orchestration

A **job** runs one or more **tasks** with dependencies between them:

| Feature | Examples |
| --- | --- |
| Task types | Pipeline, notebook, Python wheel, SQL, dbt, another job |
| Dependencies | Run after success, after any outcome, or when all upstream tasks finish |
| Parameters | Run date, environment, passed to every task |
| Reliability | Retries and timeouts per task, repair runs that rerun only failed tasks |
| Triggers | Schedule (cron), file arrival, table update, continuous |
| Notifications | Email or webhook on start, success, failure or slow runs |

The course's `cartwise_daily` job runs the medallion pipeline and then the `cartwise-summary` entry point from the
week 4 wheel, scheduled in the Asia/Kolkata time zone, with a failure notification. Both live in the Databricks
bundle under `databricks/`, so the job is code: reviewed, versioned and deployed to test and production in week 8.

Jobs orchestrate work inside Databricks. When a flow spans systems (copy from an API with Data Factory, transform in
Databricks, load Snowflake), an external orchestrator such as Data Factory calls the job. You build that in week 7.

## Common mistakes

- Hand-writing `MERGE` and checkpoint code for flows a pipeline could declare.
- Using a materialized view for an append-only source, or a streaming table over a source that updates.
- `DROP ROW` everywhere with no quarantine, so nobody can investigate rejected rows.
- Assuming AUTO CDC and a per-file `MERGE` must give the same answer.
- Running production pipelines in development mode.
- Jobs configured only in the UI, so they cannot be reviewed or redeployed.

## Check your understanding

1. When do you use a streaming table, and when a materialized view?
2. What are the three things an expectation can do with a failing row?
3. What does `SEQUENCE BY` give you that a per-file `MERGE` does not?
4. Why does `dim_customer` end with 20,777 current rows instead of 20,738?
5. What is a repair run?

<details><summary>Answers</summary>

1. Streaming tables for append-only inputs processed once; materialized views for results that must reflect changes.
2. Keep it and record the violation, drop it, or fail the update.
3. Changes are applied in event order across all batches, even when they arrive out of order.
4. Ordered across all files, updates that follow deletes are treated as upserts, bringing some customers back.
5. Rerunning only the failed tasks of a job run, and anything that depends on them.

</details>

## Interview questions

- What are Lakeflow Spark Declarative Pipelines (Delta Live Tables), and when would you use them?
- How do you enforce data quality in a Databricks pipeline?
- How would you implement SCD type 2 from a CDC feed on Databricks?

## Go deeper

- Azure Databricks: [Lakeflow Spark Declarative Pipelines](https://learn.microsoft.com/en-us/azure/databricks/dlt/),
  [manage data quality with pipeline expectations](https://learn.microsoft.com/en-us/azure/databricks/dlt/expectations),
  [AUTO CDC APIs](https://learn.microsoft.com/en-us/azure/databricks/dlt/cdc),
  [Lakeflow Jobs](https://learn.microsoft.com/en-us/azure/databricks/jobs/)
- [Databricks bootcamp 2026](https://github.com/DataWithBaraa/databricks_bootcamp_2026) by Data with Baraa, 14
  notebooks covering the lakehouse end to end (MIT)
- [Azure Databricks lakehouse](https://github.com/NealAnalyticsLLC/Azure-Databricks-Lakehouse), an example
  medallion implementation (MIT)
