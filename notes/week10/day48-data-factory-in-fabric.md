# Day 48 concept notes: Data Factory in Fabric

*Week 10 · Microsoft Fabric* · Reading time about 11 minutes ·
[Slides](../../slides/week10/day48-data-factory-in-fabric.pdf) · [Lab](../../labs/day48/README.md)

Fabric has its own Data Factory: pipelines that look and behave almost exactly like ADF's, plus three newer ways to
bring data in: **copy jobs**, **mirroring** and **Dataflow Gen2**. Today you rebuild the week 6 ingestion in Fabric and
learn when to use each option, which is the main decision in Fabric data integration.

## 1. Fabric pipelines compared with ADF

| | Azure Data Factory | Data Factory in Fabric |
| --- | --- | --- |
| Pipelines and activities | Yes | Yes, a very similar designer and the same expression language |
| Connecting to sources | Linked services and integration runtimes | Connections, plus the on-premises data gateway for private data |
| Transform without code | Mapping data flows (Spark) | Dataflow Gen2 (Power Query) |
| Change capture without pipelines | CDC resource (preview) | Copy job incremental mode, and mirroring |
| Code-first orchestration | Managed Airflow (closed to new instances) | Apache Airflow jobs |
| Source control and deployment | Git mode plus ARM templates | Git integration plus deployment pipelines (day 50) |
| Billing | Per activity run, DIU-hour and vCore-hour | Capacity units from the workspace's capacity |

Most of what you learned in weeks 6 and 7 transfers directly: Lookup, ForEach, Switch, If, Until, Fail, parameters,
expressions, failure paths and audit rows. The metadata-driven pattern is rebuilt almost line for line:

```
pl_master (Fabric)
  Lookup    lkp_sources   Azure SQL connection: dbo.etl_control WHERE is_active = 1
  ForEach   fe_sources    items: @activity('lkp_sources').output.value
    Invoke pipeline  pl_load_one
      source_name : @item().source_name
      source_type : @item().source_type
pl_load_one: Switch on source_type -> Copy into lh_cartwise Files/bronze/...
```

The main differences are around the edges: connections replace linked services, the child pipeline call is named
*Invoke pipeline*, destinations include lakehouses and warehouses directly, and the costs come out of the capacity
instead of a per-activity bill.

## 2. Copy jobs: the quickest load

A **copy job** is a wizard-driven item for moving data from a source to a destination without designing a pipeline:
choose a source, the tables, a destination and a mode.

- **Full** mode copies everything each run.
- **Incremental** mode copies only changes for supported sources, tracking state for you, the watermark pattern of
  day 31 without building it.

Use copy jobs for simple, repeated copies such as reference tables. In the lab a copy job loads stores (60 rows) and
products (1,500 rows) into the lakehouse. When you need logic around the copy (validation, branching, auditing,
dependencies), move to a pipeline.

## 3. Mirroring: databases replicated into OneLake

**Mirroring** keeps a near-real-time replica of an operational database in OneLake as Delta tables, with **no
pipelines and no schedules**. You create a mirrored database item, choose the source and tables, and Fabric captures
changes continuously and applies them.

```
New item > Mirrored Azure SQL Database
  Connection : sql-<you>-cartwise / cartwise   (server's system-assigned managed identity enabled)
  Tables     : dbo.orders
Status: Running   Rows replicated: 100,000
```

Update ten orders in Azure SQL and the mirrored table shows the change moments later. Supported sources include Azure
SQL Database, Snowflake, Cosmos DB and others; the list grows, so check the current documentation for your source
and region. Mirroring Azure SQL requires the server's **system-assigned managed identity** to be turned on, which the
course's Bicep template already does.

The mirrored database exposes a SQL analytics endpoint, can be queried from notebooks and used by Power BI. It
replaces whole categories of work from earlier weeks: the watermark pipeline, change tracking queries and the
incremental merge. The trade-offs are less control over exactly how and when changes land, source-side requirements,
and limits on supported data types and table features. For analytics replicas of operational databases it is often
the simplest option.

## 4. Dataflow Gen2: Power Query for data engineering

**Dataflow Gen2** is Fabric's low-code transformation tool, built on **Power Query**, the same engine as Power BI
and Excel's Get Data. You shape data with steps (filter, split, merge, pivot, change types), recorded as **M code**, and
write the result to a destination such as a lakehouse or warehouse table.

The course's supplier dataflow (`fabric/dataflows/suppliers_clean.pq`) reads the four JSON pages, expands the
`data` arrays and the nested address, trims names, sets types, removes duplicate supplier IDs and writes 80 rows to
the lakehouse.

When to use it:

- **Good for**: business-owned data preparation, small and medium datasets, teams fluent in Power Query, quick
  shaping of awkward files.
- **Less suited to**: very large volumes, complex logic that needs testing like code, or work already written in
  Spark or SQL. Use notebooks or the warehouse there.

Dataflow Gen2 is not the same as ADF's mapping data flows. Migrating mapping data flows to Fabric means rebuilding
them, either as Dataflow Gen2 or as Spark or SQL. That is the largest single piece of work in most ADF-to-Fabric
migrations (day 35).

## 5. Choosing an ingestion option

| Situation | Use |
| --- | --- |
| An operational database you want continuously available for analytics | Mirroring |
| Simple scheduled copies of tables, full or incremental | Copy job |
| Many sources, logic, validation, dependencies, auditing | Pipeline (metadata-driven) |
| Low-code shaping by business-facing teams | Dataflow Gen2 |
| Data already in ADLS, S3 or another lake | A shortcut (day 46): no ingestion at all |
| Streaming events | Eventstream (day 49) |

The order of preference often runs from the bottom up: reference data in place before copying it, mirror before
building pipelines, and build pipelines when you need their control.

## 6. Writing your comparison notes

The lab asks for notes on what moved easily from ADF and what did not. Typical findings: control flow and expressions
move almost unchanged; connections need recreating and re-securing; mapping data flows need rebuilding; CI/CD changes
from ARM templates to Git integration and deployment pipelines; cost moves from per-run billing to capacity. Writing
this down is exactly the assessment work of a real migration (day 43).

## Common mistakes

- Building watermark pipelines for databases that mirroring could replicate.
- Copying data from ADLS into OneLake instead of using a shortcut.
- Using Dataflow Gen2 for large, complex transformations better done in Spark or SQL.
- Assuming mapping data flows migrate to Dataflow Gen2 automatically.
- Forgetting the on-premises data gateway for private sources.
- Ignoring the capacity cost of frequent pipeline and dataflow runs.

## Check your understanding

1. Which ADF concepts transfer to Fabric pipelines almost unchanged?
2. When would you choose a copy job over a pipeline?
3. What does mirroring replace from earlier weeks, and what must be enabled for Azure SQL?
4. What is Dataflow Gen2 built on, and when is it a poor fit?
5. What is usually the largest rework item when moving ADF to Fabric?

<details><summary>Answers</summary>

1. Activities, control flow, parameters, expressions, failure paths and the metadata-driven pattern.
2. For simple repeated copies without validation, branching or dependencies.
3. Watermark pipelines, change tracking and incremental merges; the server's system-assigned managed identity.
4. Power Query; a poor fit for very large data or complex logic that needs code-level testing.
5. Rebuilding mapping data flows.

</details>

## Interview questions

- Compare Azure Data Factory with Data Factory in Fabric.
- When would you use mirroring, a copy job or a pipeline in Fabric?
- What is Dataflow Gen2, and who is it for?

## Go deeper

- Microsoft Learn: [Data Factory in Fabric overview](https://learn.microsoft.com/en-us/fabric/data-factory/data-factory-overview),
  [compare with Azure Data Factory](https://learn.microsoft.com/en-us/fabric/data-factory/compare-fabric-data-factory-and-azure-data-factory),
  [copy job](https://learn.microsoft.com/en-us/fabric/data-factory/what-is-copy-job),
  [mirroring](https://learn.microsoft.com/en-us/fabric/mirroring/overview),
  [Dataflow Gen2](https://learn.microsoft.com/en-us/fabric/data-factory/dataflows-gen2-overview)
- [Fabric unified data blueprint](https://github.com/animetanver-commits/fabric-unified-data-blueprint), an example
  Fabric architecture
