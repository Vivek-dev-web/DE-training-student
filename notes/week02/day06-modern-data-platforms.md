# Day 6 concept notes: Modern data platforms

*Week 2 · Foundations and Snowflake core* · Reading time about 12 minutes ·
[Slides](../../slides/week02/day06-modern-data-platforms.pdf) · [Lab](../../labs/day06/README.md)

Week 1 gave you the Python to read, check and load data. This week steps back to the architecture: where data
should live, in what shape, and how it should move. Today has no new syntax. It gives you the map that every
later week fills in, and the vocabulary that architecture discussions and interviews use.

## 1. Three ways to store analytics data

**A data warehouse** stores data as tables inside a database engine built for analytical SQL. The engine owns
the storage format, manages statistics and indexes or their equivalent, enforces permissions and serves many
users at once. Warehouses are excellent for SQL and BI dashboards, and they make governance straightforward,
because everything goes through one engine. Historically they were less comfortable with raw, semi-structured or
very large unstructured data, and with workloads such as machine learning that want direct file access.
Snowflake is the warehouse in this course.

**A data lake** stores files (CSV, JSON, Parquet, images, logs) in cheap object storage such as Azure Data Lake
Storage Gen2. It accepts anything and costs little, and many engines can read the same files. On its own, though,
a folder of files has no transactions, no schema enforcement and no easy way to update one row: two jobs writing
at once can leave a half-written folder, and nobody can be sure which files form the current table. Lakes
without discipline become "data swamps". The `landing/` container you create in week 5 is a lake zone.

**A lakehouse** adds a table format on top of lake files. Formats such as **Delta Lake** and **Apache Iceberg**
keep a transaction log next to the Parquet data files that records which files make up each version of the
table. That log brings warehouse features to the lake: atomic commits, schema enforcement, updates and deletes,
and time travel, while the data stays in open files that Spark, SQL engines and other tools can all read.
Databricks with Delta on ADLS is the lakehouse in this course, and Microsoft Fabric's OneLake (week 10) is built
the same way.

In practice the lines blur. Snowflake reads and writes Iceberg tables; Databricks serves BI through SQL
warehouses; most organisations run a mix. The useful question is not "which is best" but "which workload goes
where, and why".

## 2. ETL and ELT

**ETL (extract, transform, load)** transforms data on a separate server before it reaches the warehouse.
Tools such as SSIS, Informatica and DataStage work this way. It made sense when warehouse storage and compute were
expensive: you only loaded clean, shaped data.

**ELT (extract, load, transform)** lands the raw data in the platform first and transforms it there, with SQL or
Spark. dbt, Snowflake, Databricks and Fabric are all built around ELT.

ELT won for three reasons. Cloud storage is cheap enough to keep everything raw. Compute is elastic, so the
platform itself can do the heavy transformation. And most importantly, **keeping raw data means you can rebuild
any model when the business logic changes**. If an ETL job applied the wrong discount rule last quarter, the
original data may be gone; in ELT you fix the dbt model and rebuild from raw.

ETL has not disappeared. Masking personal data before it leaves a source system, or reshaping a feed that is too
large to land whole, are still transformations that belong before the load. Many platforms do a little ETL at
ingestion and most of the work as ELT.

## 3. The layers of a modern platform

Whatever the vendor, a data platform has the same jobs. This is how the course tools map to them:

| Layer | Job | Tools in this course |
| --- | --- | --- |
| Ingest | Move data from sources into the platform | Data Factory, Azure Functions, Snowpipe, Auto Loader |
| Store | Keep raw and modelled data | ADLS Gen2, Snowflake, Delta Lake, OneLake |
| Transform | Clean, join and model | dbt, PySpark, Lakeflow pipelines, Snowpark |
| Orchestrate | Run steps in order, on time, with retries | Data Factory, Lakeflow Jobs, Snowflake tasks |
| Govern | Control access, track lineage, protect secrets | Unity Catalog, Snowflake Horizon, Key Vault |
| Deliver | Test and deploy every change | Git, Azure DevOps |

When you meet a new tool, place it in this table first. Most confusion about overlapping products ("Data
Factory or Databricks Jobs?") clears up once you see that each tool is strong in one or two layers and merely
capable in others.

## 4. Four ways data arrives

Every source fits one of four load patterns, and choosing the right one is most of ingestion design.

**Full load.** Replace the whole table every run. Simple and always consistent; right for small reference data
that changes rarely, such as Cartwise `stores` (60 rows) and `products` (1,500 rows).

**Incremental load.** Load only rows added or changed since the last run, using a watermark such as
`updated_at` (day 4). Right for large, append-heavy tables such as `orders` and `order_items`. It must cope with
late-arriving rows.

**Change data capture (CDC).** The source sends every insert, update and delete as a separate record, usually
with an operation column. Cartwise `customers_cdc` files carry `op` values `I`, `U` and `D`. CDC is the only
pattern that captures deletes reliably; you apply it with streams and tasks in Snowflake (day 11) and with
`MERGE` and AUTO CDC in Databricks (days 22 and 24).

**Streaming.** Events arrive continuously and are processed within seconds or minutes. Cartwise clickstream
files land throughout the day. In practice most "streaming" in analytics is **micro-batch**: small batches every
few minutes, which gives near-real-time results at a fraction of the operational cost.

A fifth shape is worth naming: the **periodic snapshot**, where the source sends the full current state every
day. Cartwise inventory is one Parquet file per day with every store and product. You keep every snapshot, so
you can see stock on any past date.

## 5. The medallion layers

Most lakehouse and warehouse teams organise data in three layers. The names vary; the idea does not.

- **Bronze (raw)**: data exactly as it arrived, plus load metadata such as the source file name and load time.
  Nothing is fixed here. If a vendor sends a broken file, bronze shows exactly what they sent.
- **Silver (staging, cleaned)**: typed, deduplicated and validated data, with bad rows set aside rather than
  silently dropped. One row per real-world thing or event.
- **Gold (marts)**: business-ready models such as facts and dimensions, shaped for the questions people ask.

Following one clickstream file through the layers:

```
landing/clickstream/events_2026-07-01.jsonl   the file as delivered
  -> bronze.clickstream_events                every line, plus file name and load time
  -> silver.clickstream_events                parsed, typed, duplicate and broken lines removed
  -> gold.fct_sessions                         one row per session, ready for reports
```

The rule that makes this work: **keep the raw data exactly as it arrived; everything else can be rebuilt from
it.** Every week 1 issue has a natural layer. Broken JSON lines are quarantined between bronze and silver;
duplicate events are removed in silver; the business rule "a session ends after 30 minutes of inactivity"
belongs in gold.

## 6. Choosing where each dataset lands

For each source you decide its format, grain, key, load pattern, landing zone and first platform. The reference
answer for Cartwise:

| Dataset | Pattern | Why |
| --- | --- | --- |
| stores, products | Full | Small reference data that changes rarely |
| orders, order_items | Incremental | Append-heavy, with `updated_at` and late arrivals |
| customers_cdc | CDC | Has an operation column: I, U, D |
| clickstream | Streaming or micro-batch | Files land all day |
| inventory | Daily snapshot | One full file per day |

Disagreement is fine if the reason is sound. Treating orders as CDC is defensible if the source could delete
orders; loading products incrementally is fine if the catalogue becomes large. What matters is that every choice
has a reason someone can challenge.

## Common mistakes

- Treating "lake versus warehouse" as a product war instead of a workload decision.
- Cleaning data on the way into bronze, so the original is lost.
- Choosing incremental loads for sources that can delete rows, then never seeing the deletes.
- Using full loads for large tables "because it is simpler" until the nightly job no longer fits the night.
- Naming layers differently on each platform, which makes comparisons and handovers painful.

## Check your understanding

1. What does a table format such as Delta add to a folder of Parquet files?
2. Give one reason ELT replaced ETL as the default.
3. Which load pattern captures deletes reliably?
4. Where should broken JSON lines be caught, and where should duplicate events be removed?
5. Why does Cartwise inventory not fit the incremental pattern?

<details><summary>Answers</summary>

1. A transaction log: atomic commits, schema enforcement, updates and deletes, and time travel.
2. Keeping raw data lets you rebuild any model when logic changes (also: cheap storage, elastic compute).
3. CDC.
4. Broken lines are quarantined between bronze and silver; duplicates are removed in silver.
5. Each file is the full state for one day (a snapshot), not only the rows that changed.

</details>

## Interview questions

- Compare a data warehouse, a data lake and a lakehouse. When would you choose each?
- How do you decide between full, incremental and CDC loads for a new source?
- Explain the medallion architecture and what belongs in each layer.

## Go deeper

- [Delta Lake documentation: introduction](https://docs.delta.io/latest/delta-intro.html)
- [Databricks: what is a data lakehouse?](https://docs.databricks.com/aws/en/lakehouse/)
- [Snowflake key concepts and architecture](https://docs.snowflake.com/en/user-guide/intro-key-concepts)
- [Azure Architecture Center: modern data platform patterns](https://learn.microsoft.com/en-us/azure/architecture/data-guide/)
- [DE Mastery, Lakehouse and open table formats track](https://adavoudi.info/de-mastery/) by Alireza Davoudi
  (free course; read it for how Delta and Iceberg work underneath)
- [Data Engineering Zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) by DataTalksClub,
  a free end-to-end course with its own case study
