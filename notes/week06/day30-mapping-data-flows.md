# Day 30 concept notes: Mapping data flows

*Week 6 · Azure Data Factory and Azure Functions* · Reading time about 12 minutes ·
[Slides](../../slides/week06/day30-mapping-data-flows.pdf) · [Lab](../../labs/day30/README.md)

Today you build a slowly changing dimension for a third time, now visually, with ADF **mapping data flows**. The
point is not only to learn another tool. Having built SCD type 2 with a dbt snapshot (day 15), Delta `MERGE` and AUTO
CDC (days 22 and 24) and now a data flow, you can compare the approaches on real criteria, which is exactly what
an architect is asked to do.

## 1. What a mapping data flow is

A mapping data flow is a **visual transformation designer** inside ADF. You draw a graph of sources,
transformations and sinks; ADF translates the graph into Spark code and runs it on a Spark cluster that ADF manages
for you. You never see the cluster or the code.

- **Designer**: a canvas where each box is a transformation and each line is a data stream.
- **Debug mode**: a live cluster attached to your session lets you preview data after every step while you build.
- **Execution**: a pipeline runs the data flow with a Data Flow activity, on an Azure IR with a chosen compute size.

It suits teams who prefer visual tools, or who are migrating from visual ETL tools such as SSIS, Informatica or
DataStage, and transformations that are moderate in size and complexity.

## 2. Cost: the part people forget

Data flows bill **vCore-hours of Spark**, and the clock includes:

- **Cluster start-up**, typically a few minutes for each run unless a warm cluster is available.
- **Time to live (TTL)**: how long the cluster stays warm after a run so the next run starts quickly, billed while it
  waits.
- **Debug sessions**, which keep a cluster running for as long as the session is open (with an idle timeout).

A data flow that processes a few thousand rows can still cost several minutes of a multi-core cluster per run.
Keep debug sessions short, set TTL deliberately, group related flows to reuse a warm cluster, and compare the cost
with the same logic in dbt or Databricks, which is part of today's lab write-up.

## 3. The transformations you use most

| Transformation | Does |
| --- | --- |
| Source / Sink | Read from and write to datasets or inline sources (Delta, Parquet, SQL) |
| Derived column | Add or change columns with expressions |
| Select | Rename, reorder and drop columns |
| Filter | Keep rows matching a condition |
| Join / Lookup | Combine streams (lookup keeps every row of the main stream) |
| Exists | Keep rows that do or do not have a match: a semi or anti join |
| Conditional split | Route rows to different outputs by rule |
| Aggregate | Group and summarise |
| Window | Ranking, lag and running totals, as in Spark |
| Alter row | Mark rows for insert, update, delete or upsert at the sink |
| Surrogate key | Generate incrementing keys |

Expressions use the data flow expression language (`iif`, `isNull`, `toDate`, `sha2`, `currentDate`), which is
similar to, but not the same as, the pipeline expression language from day 27.

## 4. SCD type 2 in a data flow

The Cartwise product dimension tracks `unit_price` and `category` history, while `product_name` changes simply
overwrite (type 1). The flow:

```
source products.csv            source dim_product (current rows only)
        \                         /
         lookup on product_id   (compare a hash of the tracked columns)
                 |
         conditional split
          |            |                |
        new         changed         unchanged -> drop
          |            |
          |      alter row: update old row  (is_current = false, valid_to = today)
          |      + new version row          (is_current = true,  valid_from = today)
          +-----> surrogate key -> sink dim_product (upsert)
```

Key ideas:

- **Hash the tracked columns** (`sha2(256, unit_price, category)`) on both sides and compare one value instead of
  many columns. A different hash means a type 2 change.
- **Split into new, changed and unchanged.** Unchanged rows are dropped early so they cost nothing at the sink.
- **A changed row produces two writes**: an update that closes the current version and an insert of the new version.
  In a data flow you create both from the changed stream (often with a second branch) and mark them with **Alter
  row** policies.
- **The sink must allow updates and inserts**, with key columns set, so the alter-row marks are applied.

Data quality fits naturally too: a conditional split sends the 8 products with negative prices to a **reject sink**
(a file you can inspect), and only 1,492 valid products enter the dimension. Change three prices and rerun: three
old versions are closed and three new versions inserted.

## 5. Schema drift

Sources change shape. Data flows offer two opposite settings:

- **Allow schema drift** (on source and sink): columns the flow was not designed for pass through instead of
  failing. **Rule-based mapping** and functions such as `byName()` let transformations handle columns you did not
  know about by pattern ("every column starting with `amount_`").
- **Validate schema**: the flow fails if the source does not match the defined projection.

Choose per layer, as with Delta on day 22: tolerate drift when landing data, enforce the contract where downstream
users depend on it.

## 6. Three ways to build SCD type 2

| | ADF data flow | dbt snapshot | Delta MERGE / AUTO CDC |
| --- | --- | --- | --- |
| Written as | A visual graph | SQL plus YAML | SQL or Python |
| Runs on | ADF-managed Spark | Snowflake or Databricks | Databricks |
| Version control | JSON in Git (hard to review) | Plain text in Git | Plain text in Git |
| Testing | Debug previews, manual | dbt tests | Expectations, unit tests |
| Out-of-order changes | Manual logic | Timestamp strategy helps | `SEQUENCE BY` handles it |
| Best when | The team prefers visual tools | SQL-first teams on a warehouse | Large or streaming data on a lakehouse |
| Watch out for | Start-up time and cost | Snapshot frequency, irreplaceable history | Duplicate keys in the source |

No option wins everywhere. In interviews and design reviews, the strong answer names the team's skills, the
platform already in use, data volume, latency, testing and cost, and picks accordingly.

## 7. Graded lab 5

Graded lab 5 brings the week together: a new source loads with only a control-table insert, a corrupt file is
stopped by the Azure Function, the SCD2 data flow keeps history and routes rejects, and a short write-up compares
the three SCD2 approaches.

## Common mistakes

- Leaving debug sessions running all day.
- Ignoring cluster start-up when estimating run time and cost.
- Comparing every tracked column one by one instead of a hash.
- Forgetting that a changed row needs both an update and an insert.
- Sink settings that do not allow updates, so alter-row marks are ignored.
- Using data flows for transformations a SQL model would express more cheaply and testably.

## Check your understanding

1. What runs a mapping data flow, and what are you billed for?
2. Why hash the tracked columns?
3. What two writes does a changed product produce?
4. When would you allow schema drift, and when validate the schema?
5. Name one strength and one weakness of data flows compared with dbt snapshots.

<details><summary>Answers</summary>

1. An ADF-managed Spark cluster; vCore-hours including start-up, TTL and debug time.
2. One comparison detects any change in the tracked columns.
3. An update closing the current version and an insert of the new version.
4. Allow drift where data lands; validate where downstream users depend on the schema.
5. Strength: visual and familiar to ETL teams. Weakness: higher cost and start-up time, harder to review and test.

</details>

## Interview questions

- How would you implement SCD type 2 in Azure Data Factory?
- When would you choose ADF data flows over Databricks or dbt?
- How do you handle schema drift in a pipeline?

## Go deeper

- Microsoft Learn: [mapping data flows overview](https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-overview),
  [transformation overview](https://learn.microsoft.com/en-us/azure/data-factory/data-flow-transformation-overview),
  [schema drift](https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-schema-drift),
  [data flow performance and tuning](https://learn.microsoft.com/en-us/azure/data-factory/concepts-data-flow-performance)
- [ADF data flow documentation and samples](https://github.com/kromerm/adfdataflowdocs) by Mark Kromer
