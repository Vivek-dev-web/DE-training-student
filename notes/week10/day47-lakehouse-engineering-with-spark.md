# Day 47 concept notes: Lakehouse engineering with Spark

*Week 10 · Microsoft Fabric* · Reading time about 11 minutes ·
[Slides](../../slides/week10/day47-lakehouse-engineering-with-spark.pdf) · [Lab](../../labs/day47/README.md)

Today the payoff of week 4 arrives. The `cartwise_transforms` library you wrote and tested on your laptop, then ran
on Databricks, now runs in Fabric unchanged, building the same silver and gold tables in OneLake. Along the way you
learn what Fabric's Spark experience does differently: starter pools, environments, default lakehouses and V-Order.

## 1. Spark in Fabric: what is different

Fabric runs Apache Spark with Delta Lake, like Databricks, so your DataFrame code and SQL carry over. The differences
are in how compute and libraries are managed.

**Starter pools.** Fabric keeps pre-warmed Spark clusters ready, so most notebook sessions start in seconds with no
cluster to configure. **Custom pools** let you choose node sizes and autoscale ranges for heavier work. Compute is
drawn from the workspace's capacity (day 46), so Spark jobs compete with SQL and Power BI for the same capacity units.

**Environments.** An **environment** item bundles libraries (from PyPI, or custom wheels), Spark properties and the
runtime version. You **publish** it once and attach it to notebooks and Spark job definitions, or set it as the
workspace default. This is the Fabric equivalent of cluster libraries plus cluster configuration on Databricks, and it
makes every notebook that uses it consistent.

**Default lakehouse.** A notebook can attach a lakehouse as its default. Relative paths then resolve to it:
`spark.read.table("orders")` reads `Tables/orders`, and `Files/products/products.csv` reads from its Files area. That
keeps notebooks free of long OneLake URLs, and switching the default lakehouse (for example in a test workspace)
switches the data.

**Runtime versions** pin Spark, Delta and Python versions together. Check which runtime your workspace uses and keep
your library's tests running on a compatible Spark version.

## 2. Installing your library

```
Environment env_cartwise
  Custom libraries : cartwise_transforms-0.1.0-py3-none-any.whl
  Spark properties : spark.sql.shuffle.partitions = 32
  Publish  -> attach to nb_build_gold
```

```python
import cartwise_transforms
from cartwise_transforms.sales import build_sales_lines
```

PySpark is not part of the wheel's runtime dependencies (day 20), so it installs cleanly on top of Fabric's Spark.
Version the wheel and republish the environment when the library changes; notebooks pick up the new version on their
next session. In a mature setup, the release pipeline builds the wheel once and publishes it to every environment, the
same "build once, deploy many" rule as week 8.

## 3. Building silver and gold

The course notebook `fabric/notebooks/nb_build_gold.py` reads the shortcut tables and builds the Delta tables:

```python
orders = spark.read.table("orders")
items = spark.read.table("order_items")
stores = spark.read.table("stores")

sales = build_sales_lines(items, orders, stores)
sales.write.mode("overwrite").format("delta").saveAsTable("silver_sales")          # 249,850 lines

fct = build_sales_lines(items, orders, stores, completed_only=True)
fct.write.mode("overwrite").format("delta").saveAsTable("fct_sales")               # 232,544 lines
```

`saveAsTable` writes a **managed Delta table** under the lakehouse's `Tables/`, immediately visible to the SQL
analytics endpoint and to Power BI. The checkpoint numbers are the ones you have seen all course: 232,544 completed
order lines, 51,314,271.81 INR of revenue and 93,053 distinct orders. The same function, on a third platform, gives
the same answer to the paisa. That is what pure, tested transformation functions buy you.

## 4. V-Order

Fabric can write Parquet files with **V-Order**, a write-time optimisation that sorts and encodes data within files
so that Fabric's SQL engines and Power BI's Direct Lake mode read it faster. V-Order files are still standard Parquet,
readable by any engine. The cost is somewhat slower writes.

Whether V-Order is on by default depends on workspace and Spark settings, which Microsoft has adjusted over time, so
check your workspace. As a rule of thumb, enable it for tables that SQL users and reports read heavily (gold), and
consider leaving it off for write-heavy intermediate tables.

## 5. Table maintenance

Delta tables in Fabric need the same care as on Databricks (day 22):

```python
spark.sql("OPTIMIZE fct_sales")                       # compact small files (optionally with V-Order)
spark.sql("VACUUM fct_sales RETAIN 168 HOURS")         # remove unreferenced files older than 7 days
spark.sql("DESCRIBE HISTORY fct_sales").show(truncate=False)
```

The lakehouse UI offers the same operations as **Maintenance** on a table. Frequent small writes, especially from
streaming or many small pipeline runs, make `OPTIMIZE` important. Keep `VACUUM` retention long enough for Time Travel
and running readers.

## 6. Notebook or Spark job definition?

| | Notebook | Spark job definition |
| --- | --- | --- |
| Authoring | Interactive cells | A Python file plus command-line arguments |
| Best for | Exploration, small and medium jobs, teaching | Production batch jobs, code reviewed like an application |
| Scheduling | Schedule or pipeline activity | Schedule or pipeline activity |

Notebooks are fine in production when they stay thin: read configuration, call library functions, write results.
The heavy logic stays in the tested wheel. That is the same pattern as Databricks jobs calling the wheel's entry
point, and it is why the course built a library rather than notebook code.

## 7. The SQL analytics endpoint

Every lakehouse has a **SQL analytics endpoint**: a read-only T-SQL interface over its Delta tables, created
automatically. Analysts can query `fct_sales` with SQL, connect tools over the standard SQL connection, and define
views, without touching Spark. Writes go through Spark (or through a warehouse, day 49). Metadata sync from Spark to
the endpoint usually takes moments, so a table written by a notebook appears in SQL shortly afterwards.

## Common mistakes

- Installing libraries inside notebooks with `%pip` in production instead of using environments.
- Notebooks full of logic that should live in the tested library.
- Hard-coded OneLake paths instead of a default lakehouse.
- Forgetting that Spark consumes the same capacity as SQL and reports.
- Never running `OPTIMIZE` on frequently written tables.
- Assuming the SQL analytics endpoint can write data.

## Check your understanding

1. What does an environment item provide?
2. Why does the week 4 library run in Fabric without changes?
3. What is V-Order, and when would you turn it on?
4. When would you use a Spark job definition instead of a notebook?
5. What can and cannot be done through the SQL analytics endpoint?

<details><summary>Answers</summary>

1. Libraries, Spark properties and a runtime version, published once and attached to notebooks and jobs.
2. Its functions are pure DataFrame transformations and configuration lives outside the code.
3. A write-time Parquet optimisation that speeds reads by SQL and Power BI; turn it on for heavily read tables.
4. For production batch jobs written as reviewed Python files with arguments.
5. Read-only T-SQL queries and views over lakehouse tables; no writes.

</details>

## Interview questions

- How would you reuse PySpark code across Databricks and Fabric?
- What are Fabric environments, and why use them?
- What is V-Order in Fabric?

## Go deeper

- Microsoft Learn: [Apache Spark in Fabric](https://learn.microsoft.com/en-us/fabric/data-engineering/spark-compute),
  [create and use environments](https://learn.microsoft.com/en-us/fabric/data-engineering/create-and-use-environment),
  [Delta optimisation and V-Order](https://learn.microsoft.com/en-us/fabric/data-engineering/delta-optimization-and-v-order),
  [lakehouse table maintenance](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-table-maintenance),
  [SQL analytics endpoint](https://learn.microsoft.com/en-us/fabric/data-warehouse/data-warehousing#sql-analytics-endpoint-of-the-lakehouse)
- [Fabric jumpstart](https://github.com/microsoft/fabric-jumpstart), Microsoft's ready-made Fabric solutions (MIT)
- [Open lakehouse compute on Fabric](https://github.com/jddevtime/open-lakehouse-compute-fabric), notebooks
  exploring Spark and other engines on OneLake (Apache-2.0)
