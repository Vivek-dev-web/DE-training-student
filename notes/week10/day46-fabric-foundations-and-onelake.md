# Day 46 concept notes: Fabric foundations and OneLake

*Week 10 · Microsoft Fabric* · Reading time about 12 minutes ·
[Slides](../../slides/week10/day46-fabric-foundations-and-onelake.pdf) · [Lab](../../labs/day46/README.md)

**Microsoft Fabric** brings data engineering, warehousing, real-time analytics, data science and Power BI into one
software-as-a-service product. For you it is a chance to see every idea from the course (lakehouse, Delta, Spark,
pipelines, governance, CI/CD) in a different packaging. Today you learn Fabric's model and point it at the lake you
already built, without copying a single file.

## 1. SaaS instead of resources

On Azure you deployed resources: a storage account, a Databricks workspace, a Data Factory, each configured,
secured and billed separately. Fabric is **software as a service**:

- You work in **workspaces** that contain **items**: lakehouses, warehouses, notebooks, pipelines, reports.
- There is nothing to deploy or patch; creating a lakehouse is a click, not a Bicep template.
- Identity is Microsoft Entra ID, the same as Power BI and Microsoft 365.

The trade-off is control for convenience. You choose less (no VM sizes, fewer networking options) and manage less.

## 2. Capacity and capacity units

All Fabric compute comes from a **capacity**: a pool of resources measured in **capacity units (CUs)**, bought as an
**F SKU** (F2, F4, … F64 and above; the number is the CUs). Every workload in workspaces assigned to that capacity
(Spark, SQL, pipelines, Power BI, real-time) draws from the same pool.

This is a different cost model from anything earlier in the course:

| Platform | You pay for |
| --- | --- |
| Snowflake | Credits while each warehouse runs |
| Databricks | DBUs per cluster or warehouse (plus VMs on classic) |
| ADF | Activities, DIU-hours and vCore-hours |
| Fabric | A capacity size per hour, shared by every workload, whether busy or idle (unless paused) |

Capacities **smooth** usage over time, so short spikes do not immediately fail, and **throttle** when sustained usage
exceeds the capacity. Pay-as-you-go capacities can be paused when unused; reserved capacities cost less but run
continuously. Sizing a capacity is one of the main Fabric design decisions, and the **Capacity Metrics app** (day 50)
shows which items consume what.

## 3. The items you will use this week

| Item | Use | Closest equivalent from the course |
| --- | --- | --- |
| Lakehouse | Files plus Delta tables, Spark, and a SQL analytics endpoint | A Databricks schema on ADLS |
| Warehouse | T-SQL tables with full DML and transactions | Snowflake, or a SQL data warehouse |
| Notebook | Spark in Python, SQL, Scala or R | A Databricks notebook |
| Pipeline, copy job, Dataflow Gen2 | Ingestion and orchestration | ADF pipelines, Power Query |
| Eventstream and Eventhouse | Streaming ingestion and KQL analytics | Event Hubs plus Azure Data Explorer |
| Semantic model | Power BI model, including Direct Lake mode | A Power BI dataset |

You meet each one over the week.

## 4. OneLake: one lake per tenant

**OneLake** is the storage layer under every Fabric item: a single logical data lake for the whole organisation,
built on ADLS Gen2. Each workspace is a folder, each item a sub-folder. You never create a storage account.

Three ideas make OneLake important.

**Delta everywhere.** Lakehouse and warehouse tables are stored as Delta, an open format (day 22). Spark, the SQL
engines and Power BI all read the same files. Data written by a notebook is queryable from SQL and reportable in
Power BI without moving it.

**Shortcuts.** A **shortcut** is a pointer from OneLake to data stored elsewhere: ADLS Gen2, Amazon S3, Google Cloud
Storage, Dataverse, or another OneLake item. It behaves like a folder in your lakehouse, but **no data is copied**;
reads go to the original location. That is how today's lab uses the silver Delta tables you built in Databricks
without duplicating them.

**Mirroring.** For operational databases such as Azure SQL and Snowflake, **mirroring** keeps a near-real-time Delta
replica in OneLake with no pipelines to build (day 48).

Together these support a "one copy of data" approach: land or reference data once, and let every engine read it.

## 5. Starting the trial

| Fact | Detail |
| --- | --- |
| Length | 60 days unless cancelled |
| Size | 64 capacity units (F64 equivalent) |
| Account | A work or school (Microsoft Entra ID) account; personal accounts cannot start it |
| Start | From the account manager at app.fabric.microsoft.com |
| When it ends | Fabric items other than Power BI become inaccessible until the workspace moves to a paid capacity |

Starting on day 46 leaves the trial plenty of headroom for the week. If your organisation blocks trials, a small
pay-as-you-go capacity (F2) is enough for most labs; pause it when you stop working.

## 6. Shortcuts to your ADLS silver data

```
Lakehouse lh_cartwise > Tables > New shortcut
  Source     : Azure Data Lake Storage Gen2
  URL        : https://st<you>devcartwise.dfs.core.windows.net
  Connection : organizational account (or a workspace identity / service principal)
  Paths      : /silver/orders, /silver/order_items, /silver/customers, /silver/stores
```

Two rules matter:

- Shortcuts under **Tables/** must point at **Delta** folders to appear as tables. Plain CSV or Parquet folders belong
  under **Files/**, where Spark can read them but the SQL endpoint does not list them as tables.
- The identity behind the connection needs read access on the storage (Storage Blob Data Reader). Permissions are
  checked against that identity, so decide deliberately whose identity a shared shortcut uses.

Once created, the shortcut tables appear in the lakehouse's **SQL analytics endpoint**, a read-only T-SQL view of its
Delta tables:

```sql
SELECT 'orders' AS t, COUNT(*) AS n FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'stores', COUNT(*) FROM stores;
```

Expect 100,000 orders, 249,850 order lines, 20,738 customers (the day 22 `MERGE` result) and 60 stores, matching
Databricks exactly, because they are the same files.

## 7. Fabric in the landscape

Fabric overlaps with almost everything in the course: it has a lakehouse like Databricks, a warehouse like Snowflake,
pipelines like ADF and its own governance. Organisations choose it for integration with Power BI and Microsoft 365, one
capacity-based bill, and low administration. Others keep Databricks or Snowflake for specific strengths and connect
them to Fabric with shortcuts and mirroring. The skills you have are the same skills Fabric needs; the week is about
where things live and what changes.

## Common mistakes

- Thinking of Fabric items as Azure resources to deploy.
- Ignoring capacity sizing, then hitting throttling during heavy runs.
- Copying data into OneLake when a shortcut would do.
- Pointing a Tables/ shortcut at a non-Delta folder.
- Shared shortcuts using a personal identity that later loses access.
- Trying to start the trial with a personal Microsoft account.

## Check your understanding

1. How does Fabric's capacity model differ from Snowflake's credits?
2. What is OneLake, and what format do its tables use?
3. What does a shortcut do, and what does it not do?
4. Why must Tables/ shortcuts point at Delta folders?
5. Why do the shortcut row counts match Databricks exactly?

<details><summary>Answers</summary>

1. A capacity is a shared pool billed per hour for all workloads; Snowflake bills credits per warehouse while it runs.
2. A single logical lake for the tenant, built on ADLS Gen2; tables are Delta.
3. It points to data elsewhere so it appears in OneLake; it does not copy the data.
4. Only Delta folders are recognised as tables; other formats belong under Files/.
5. They read the same Delta files in ADLS that Databricks wrote.

</details>

## Interview questions

- What is Microsoft Fabric, and how does it differ from Azure Synapse or Databricks?
- What are OneLake shortcuts, and when would you use them?
- How does Fabric capacity pricing work?

## Go deeper

- Microsoft Learn: [what is Microsoft Fabric?](https://learn.microsoft.com/en-us/fabric/fundamentals/microsoft-fabric-overview),
  [OneLake overview](https://learn.microsoft.com/en-us/fabric/onelake/onelake-overview),
  [OneLake shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts),
  [Fabric trial](https://learn.microsoft.com/en-us/fabric/fundamentals/fabric-trial),
  [Fabric capacity and SKUs](https://learn.microsoft.com/en-us/fabric/enterprise/licenses)
- [Fabric notes](https://github.com/microsoft/fabricnotes), Microsoft's illustrated notes on Fabric concepts
  (CC-BY-4.0)
- [Microsoft Learn Fabric exercises](https://github.com/MicrosoftLearning/mslearn-fabric), the lab repository behind
  Microsoft's Fabric learning paths
- [Awesome Microsoft Fabric](https://github.com/bhakthan/awesome-microsoft-fabric), a curated resource list
