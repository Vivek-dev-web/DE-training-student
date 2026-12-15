# Day 49 concept notes: Warehouse, Real-Time Intelligence and Direct Lake

*Week 10 · Microsoft Fabric* · Reading time about 12 minutes ·
[Slides](../../slides/week10/day49-warehouse-real-time-intelligence-and-direct-lake.pdf) ·
[Lab](../../labs/day49/README.md)

Data is only useful once people can use it. Today you serve Cartwise three ways in Fabric: a **T-SQL warehouse** for
SQL teams, **Real-Time Intelligence** for live clickstream with KQL, and a **Direct Lake** Power BI report that reads
Delta tables without copying them. Each answers a different kind of need, and choosing between them is a core Fabric
design skill.

## 1. The Fabric Warehouse

A Fabric **Warehouse** is a full T-SQL data warehouse whose tables are stored as Delta in OneLake. Unlike the
lakehouse's read-only SQL analytics endpoint, it supports:

- Full DML: `INSERT`, `UPDATE`, `DELETE`, `MERGE`.
- **Multi-table transactions**: several statements that commit or roll back together.
- `CREATE TABLE AS SELECT` (CTAS), views, stored procedures and functions.
- Security in T-SQL terms: object permissions, row-level security, column-level security and dynamic data masking.

```sql
CREATE TABLE dbo.dim_store AS
SELECT store_id, store_name, city, region, store_format
FROM lh_cartwise.dbo.stores;

CREATE TABLE dbo.fct_daily_sales AS
SELECT order_date, store_id, COUNT(DISTINCT order_id) AS orders, SUM(line_total) AS sales
FROM lh_cartwise.dbo.fct_sales
GROUP BY order_date, store_id;
```

Notice `lh_cartwise.dbo.fct_sales`: **three-part names** let a warehouse query read lakehouse tables (and other
warehouses) in the same workspace directly. One statement can join warehouse and lakehouse tables, with no copying.
The checkpoint: `fct_daily_sales` totals 51,314,271.81 INR, and the busiest day is 2026-08-15, the planted sale.

## 2. Lakehouse or warehouse?

| Need | Pick |
| --- | --- |
| Spark and Python engineering, files and tables together | Lakehouse |
| A T-SQL team, stored procedures, multi-table transactions | Warehouse |
| Read-only SQL over tables built with Spark | The lakehouse's SQL analytics endpoint |
| Both kinds of team | Both, joined with three-part names |

This mirrors the week 9 comparison in miniature: a Spark-first lakehouse (like Databricks) and a SQL-first warehouse
(like Snowflake), here sharing one storage layer and one format. Many Fabric designs use a lakehouse for bronze and
silver and a warehouse for gold, or keep everything in lakehouses and use the SQL endpoint for reading. dbt can target
the Fabric Warehouse through its adapter, so the week 3 project could build gold here too.

## 3. Real-Time Intelligence

Batch pipelines answer "what happened yesterday". Some questions need answers in seconds: which products are being
added to carts right now, is the site's conversion dropping this hour. Fabric's **Real-Time Intelligence** covers that:

- **Eventstream** captures events from sources (Azure Event Hubs, custom applications through an Event Hub-compatible
  endpoint, sample data) and routes them, with optional light transformations, to destinations.
- **Eventhouse** contains **KQL databases**, optimised for fast queries over large volumes of time-stamped data such
  as logs, telemetry and clickstream. It is the same engine as Azure Data Explorer.
- **Real-Time Dashboards** show KQL query results as visuals that refresh in seconds.
- **Activator** can trigger actions (alerts, flows) when conditions in the data are met.

In the lab, `labs/day49/replay.py` replays one day of Cartwise clickstream (2026-09-28) into an eventstream's custom
endpoint at accelerated speed, skipping malformed lines exactly as the validator would, and the events land in an
eventhouse table. The replayed count matches that file's valid lines.

## 4. KQL

**Kusto Query Language (KQL)** is the query language of eventhouses, Azure Data Explorer, Log Analytics (day 34) and
Microsoft Sentinel. A query is a table name followed by operators joined with pipes, read left to right:

```kql
clickstream
| where event_ts between (datetime(2026-09-28) .. datetime(2026-09-29))
| summarize events = count() by bin(event_ts, 1m), event_type
| render timechart

clickstream
| summarize viewed = countif(event_type == "product_view"),
            bought = countif(event_type == "purchase") by session_id
| summarize sessions = count(), purchases = countif(bought > 0)
| extend conversion = round(100.0 * purchases / sessions, 1)
```

- `where` filters, `summarize ... by` aggregates, `extend` adds columns, `project` selects, `top` and `order by` sort.
- `bin()` groups timestamps into fixed intervals, the building block of time charts.
- `countif`, `dcount` (approximate distinct count) and `render` cover most dashboard needs.

Because the lab replays data from September 2026, filter on the replayed time range rather than `ago(1h)`, which
would look at the current clock.

KQL is worth learning beyond Fabric: the same skills query Azure Monitor logs, security data and telemetry.

## 5. Power BI storage modes and Direct Lake

A Power BI **semantic model** (formerly dataset) defines tables, relationships, measures and security for reports. How
it gets data is its **storage mode**:

| Mode | How it works | Trade-off |
| --- | --- | --- |
| Import | Copies data into the model's in-memory engine | Fastest queries, but stale until refreshed, and data is duplicated |
| DirectQuery | Sends a query to the source for every visual | Always fresh, often slow, and load on the source |
| **Direct Lake** | Reads Delta (Parquet) files in OneLake directly into the engine, on demand | Close to import speed, without a scheduled copy |

**Direct Lake** is possible because OneLake tables are open Delta files the Power BI engine can load column by column
when a report needs them. When the gold tables are rewritten by a notebook or pipeline, the model picks up the new data
through a lightweight refresh of metadata, not a full copy. V-Order (day 47) helps here, since it is tuned for exactly
this reader.

Direct Lake has limits worth knowing: certain features or very large tables relative to the capacity can cause queries
to **fall back** to DirectQuery (slower), and model design still matters. Well-modelled star schemas (day 7) with
sensible measures work best, which brings the course full circle.

The lab builds a Direct Lake model on the gold tables and a sales report whose totals must match the course numbers
(51,314,271.81 INR).

## 6. Three ways to serve, one copy of data

Today's three outputs (a warehouse table, a KQL database and a Direct Lake report) all sit on OneLake. SQL users,
real-time dashboards and Power BI users each get the interface that suits them, without three copies of the data
drifting apart. That is the practical promise of a unified platform.

## Common mistakes

- Using the lakehouse SQL endpoint when writes or transactions are needed.
- Copying lakehouse data into the warehouse instead of using three-part names.
- Using batch pipelines for questions that need seconds-level freshness, or streaming for daily reports.
- KQL queries with `ago()` against replayed historical data.
- Import mode with frequent full refreshes where Direct Lake would serve.
- Weak semantic model design, then blaming the storage mode.

## Check your understanding

1. What can a Fabric Warehouse do that a lakehouse SQL analytics endpoint cannot?
2. How does a warehouse query read a lakehouse table?
3. What do Eventstream and Eventhouse each do?
4. What does `bin(event_ts, 1m)` do in KQL?
5. How does Direct Lake differ from Import and DirectQuery?

<details><summary>Answers</summary>

1. Write data with full DML and run multi-table transactions, stored procedures and T-SQL security.
2. With a three-part name such as `lh_cartwise.dbo.fct_sales`, in the same workspace.
3. Eventstream captures and routes events; Eventhouse stores them in KQL databases for fast time-series queries.
4. Groups timestamps into one-minute intervals for aggregation and charts.
5. It reads Delta files in OneLake directly, close to import speed without copying, and fresh after a light refresh.

</details>

## Interview questions

- When would you use a Fabric lakehouse versus a warehouse?
- How would you build a real-time dashboard on clickstream data in Fabric?
- What is Direct Lake, and what are its limitations?

## Go deeper

- Microsoft Learn: [Fabric Data Warehouse](https://learn.microsoft.com/en-us/fabric/data-warehouse/data-warehousing),
  [Real-Time Intelligence overview](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/overview),
  [KQL quick reference](https://learn.microsoft.com/en-us/kusto/query/kql-quick-reference),
  [Direct Lake overview](https://learn.microsoft.com/en-us/fabric/fundamentals/direct-lake-overview)
- [Cart abandonment with Real-Time Intelligence](https://github.com/kaan123434/cart-abandonment-rti), an example
  Fabric real-time project close to the Cartwise clickstream use case
