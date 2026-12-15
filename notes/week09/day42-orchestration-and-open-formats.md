# Day 42 concept notes: Orchestration and open formats

*Week 9 · Comparative study and capstone* · Reading time about 12 minutes ·
[Slides](../../slides/week09/day42-orchestration-and-open-formats.pdf) · [Lab](../../labs/day42/README.md)

Two questions come up in every multi-platform architecture. First: which tool should run the schedule? Second: can
two platforms share one copy of the data, instead of copying it between them? You have used five orchestrators and
two table formats in this course; today you compare them and make Snowflake read a table that Databricks wrote, with
no data copied.

## 1. The orchestrators compared

| Tool | Strengths | Weaknesses |
| --- | --- | --- |
| Azure Data Factory | Over 100 connectors, visual authoring, managed identity, Azure-native, self-hosted runtime for on-premises | JSON in Git is hard to review, limited code reuse, awkward for complex logic |
| Lakeflow Jobs | Tight Databricks integration, code-first, repair runs, file-arrival and table triggers | Reaching systems outside Databricks needs other tools or custom code |
| Snowflake tasks | No extra service for work inside Snowflake, serverless option | Only Snowflake SQL and Snowpark |
| Fabric pipelines | ADF-like experience inside Fabric (week 10) | Needs Fabric capacity |
| Apache Airflow | Python DAGs, any system, huge community, the open-source standard | You run it, or pay for a managed service |

A note on managed Airflow in ADF: Microsoft's Workflow Orchestration Manager (managed Airflow in ADF) stopped accepting
new instances from 1 January 2026, with Apache Airflow jobs in Fabric as the managed Airflow option on the Microsoft
side. Check current status before planning around either.

### How to choose

Orchestration choices usually follow three questions:

1. **Where does the work live?** If everything runs inside one platform, that platform's scheduler (Lakeflow Jobs,
   Snowflake tasks) is simplest: one less tool, one less place to look when things fail.
2. **How many systems are involved?** Many SaaS sources, on-premises databases and several platforms favour an
   integration-first orchestrator such as ADF or Fabric pipelines, or Airflow.
3. **Who maintains it?** Visual tools suit teams from ETL backgrounds; Python DAGs suit software-minded teams. An
   orchestrator the team cannot maintain is the wrong one, however capable.

Layering (day 32) is normal: an outer orchestrator owns the cross-system schedule, and each platform orchestrates its
own internals. Avoid two orchestrators that both think they own the same schedule.

## 2. Open table formats

On day 22 you saw that Delta is Parquet files plus a transaction log. It is one of several **open table formats**:
specifications for describing a table as files plus metadata, which any engine can implement.

**Delta Lake** keeps an ordered log of JSON commits in `_delta_log/`. It is the default on Databricks and in Fabric.

**Apache Iceberg** keeps a tree of metadata: a table metadata file points to manifest lists, which point to
manifests, which list data files with statistics. It was designed for very large tables and engine independence,
and it is the open format Snowflake supports natively, as well as Trino, Spark, Flink and many others.

Both give ACID commits, schema evolution, time travel and data skipping on Parquet files. Their differences are in
metadata structure, partition handling (Iceberg's hidden partitioning, for example) and which engines support which
features best.

**Why open formats matter**: when tables are open files in your own storage, the engine is replaceable. You can
query the same data with Spark today and another engine tomorrow, and different teams can use different tools on
one copy. That reduces lock-in and, more practically, removes copy pipelines between platforms, along with their
cost, delay and the risk of the copies disagreeing.

### UniForm and managed Iceberg

Since formats differ, interoperability needs a bridge. Two approaches on Databricks:

- **Delta UniForm** writes Iceberg metadata alongside a Delta table's log, so Iceberg readers can read it without a
  copy.
- **Managed Iceberg tables** in Unity Catalog are Iceberg natively, with Unity Catalog as the catalog.

## 3. Catalogs are the other half

Files and metadata are not enough: an engine must find the table and be allowed to read it. That is the job of a
**catalog**. Iceberg defines a standard **REST catalog** API, and Unity Catalog implements it. An external engine
asks the catalog for a table, the catalog checks permissions and returns the metadata location and short-lived
**vended credentials** for the storage, and the engine reads the files directly.

Governance stays in one place: Unity Catalog decides who can read the table, whichever engine asks.

## 4. Snowflake reading a Unity Catalog table

```
Databricks                               Snowflake
cartwise.gold.daily_sales_ice (Iceberg)  <-- Iceberg REST catalog <-- catalog integration
                                              (vended credentials)          |
                                                                     catalog-linked database
                                                                            |
                                                       SELECT * FROM uc_cartwise.gold.daily_sales_ice
```

The key steps:

1. In Databricks, create a managed Iceberg table from the gold data
   (`CREATE TABLE ... USING ICEBERG AS SELECT ...`).
2. In Unity Catalog, set up a **service principal** with the grants that external access needs, and enable external
   data access on the metastore.
3. In Snowflake, create a **catalog integration** pointing at Unity Catalog's Iceberg REST endpoint, authenticated with
   OAuth as that service principal.
4. In Snowflake, create a **catalog-linked database** that mirrors the Unity Catalog schemas and tables.
5. Query it from Snowflake. The top cities by completed sales come back (Kochi, Hyderabad, Delhi), and totals match
   Databricks, with no data copied.

This area changes quickly: option names, preview status and supported operations (read-only or writable) evolve
release by release, which is why the slide says to follow the current tutorials for every option. The concept is
stable: open files, an open catalog API, and one governance point.

## 5. Limits and trade-offs

Interoperability is real and improving, but not free of caveats:

- **Feature support differs** between engines: some table features, data types or write operations are supported by
  one engine and not another.
- **Performance** may differ from the engine's native format, since optimisations such as caching and clustering are
  tuned for native tables.
- **Ownership must be clear**: usually one engine writes a table and others read it. Several engines writing the same
  table needs careful testing.
- **Cost moves rather than disappears**: the reading engine still uses compute, and cross-region reads incur data
  transfer.

Used well, it removes whole pipelines. Used carelessly, it creates subtle bugs where two engines interpret one table
differently.

## Common mistakes

- Choosing an orchestrator by popularity instead of where the work lives and who maintains it.
- Two orchestrators both scheduling the same work.
- Copying data between platforms when a shared open table would do.
- Assuming every engine supports every table feature.
- Several engines writing the same table without testing.
- Following an old tutorial for fast-changing interoperability features.

## Check your understanding

1. When is a platform's own scheduler the best orchestrator?
2. What do Delta and Iceberg have in common, and how do their metadata structures differ?
3. What does a REST catalog give an external engine?
4. Which Snowflake objects let it read Unity Catalog tables?
5. Name one limitation of cross-engine table sharing.

<details><summary>Answers</summary>

1. When all the work runs inside that platform.
2. Both are Parquet plus metadata with ACID commits and time travel; Delta uses a commit log, Iceberg a tree of
   metadata files, manifest lists and manifests.
3. Table discovery, a permission check and vended credentials to read the files.
4. A catalog integration and a catalog-linked database.
5. Any one: feature support differs, performance may differ, multi-writer setups are risky, compute and transfer costs
   remain.

</details>

## Interview questions

- How would you choose an orchestrator for a data platform?
- What are open table formats, and why do they matter?
- How can two platforms share data without copying it?

## Go deeper

- [Apache Iceberg documentation](https://iceberg.apache.org/docs/latest/) and
  [Iceberg REST catalog specification](https://iceberg.apache.org/rest-catalog-spec/)
- Azure Databricks: [read Databricks tables from Iceberg clients](https://learn.microsoft.com/en-us/azure/databricks/external-access/iceberg),
  [managed Iceberg tables](https://learn.microsoft.com/en-us/azure/databricks/iceberg/)
- Snowflake documentation: [Apache Iceberg tables](https://docs.snowflake.com/en/user-guide/tables-iceberg),
  [catalog-linked databases](https://docs.snowflake.com/en/user-guide/tables-iceberg-catalog-linked-database)
- [Apache Airflow documentation](https://airflow.apache.org/docs/)
- [DE Mastery, Lakehouse and open table formats track](https://adavoudi.info/de-mastery/): modules on the Iceberg
  metadata tree, catalogs and engines on the lake
- [Data pipelines with Apache Airflow](https://github.com/BasPH/data-pipelines-with-apache-airflow), example code
  from the Manning book
