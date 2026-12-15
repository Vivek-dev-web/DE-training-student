# Day 41 concept notes: Snowflake vs Azure Databricks

*Week 9 · Comparative study and capstone* · Reading time about 12 minutes ·
[Slides](../../slides/week09/day41-snowflake-vs-azure-databricks.pdf) · [Lab](../../labs/day41/README.md)

"Snowflake or Databricks?" is one of the most common questions in data engineering interviews, architecture reviews
and vendor meetings. Most answers you will hear are opinions or marketing. You are in an unusual position: you have
built the same Cartwise platform on both, so today you answer with your own measurements.

## 1. Two platforms, converging

Both started from different places and have been moving towards each other for years.

| | Snowflake | Azure Databricks |
| --- | --- | --- |
| Origin | Cloud data warehouse | Managed Apache Spark |
| Storage | Managed micro-partitions; Iceberg tables optional | Delta (or Iceberg) tables in your own ADLS |
| Compute | Virtual warehouses, serverless features | Classic clusters, serverless compute, SQL warehouses |
| Billing | Credits while compute runs, plus storage | DBUs, plus Azure VMs for classic compute, plus storage |
| Primary languages | SQL; Python through Snowpark | Python, SQL, Scala |
| Governance | Horizon: RBAC, masking and row policies, tags | Unity Catalog: grants, masks, row filters, lineage |
| Strongest at | SQL analytics, high concurrency, data sharing, low administration | Spark ETL, streaming, ML and AI, Python-heavy work |
| Administration effort | Lowest | Medium |

Each now covers much of the other's ground: Snowflake has Snowpark, notebooks, dynamic tables, Iceberg and AI
functions; Databricks has SQL warehouses, Photon, dashboards, dynamic-table-like materialized views and Unity
Catalog's governance. The honest differences are now less about what is possible and more about defaults, cost
models, how much you manage, and what your team already knows.

## 2. Comparing fairly

Benchmarks are easy to rig, deliberately or not. A fair comparison controls three things.

**Same data.** Load the identical 1x and 10x Cartwise packs into both. Different data, different row counts or a
pre-aggregated table on one side invalidates the result.

**Same work.** The course benchmark kit (`benchmarks/`) fixes eight queries and one dbt build, each stressing a
different kind of work:

| # | Query | Stresses |
| --- | --- | --- |
| 1 | Daily sales by channel | Scan and aggregate |
| 2 | Top 20 products by margin | Join and sort |
| 3 | 7-day rolling sales per store | Window functions |
| 4 | Sessions to purchase conversion | Large aggregate and join |
| 5 | Customer tier at order time | Range join on the SCD2 dimension |
| 6 | Payment attempts flattened | Semi-structured data |
| 7 | Stock-outs vs same-day sales | Multi-table join |
| 8 | Distinct customers per city per month | Distinct count |

Query 6 is the one written twice (`VARIANT` and `FLATTEN` on Snowflake, structs and `explode` on Databricks), which
is itself a finding: semi-structured syntax is where the platforms differ most.

**Same rules.** Turn off result caches (`USE_CACHED_RESULT = FALSE` on Snowflake, `use_cached_result = false` on
Databricks), run each query three times, report the **first (cold) run** and the **median**, and record the compute
size. A single run measures noise; a cached run measures the cache.

Even then, compare like with like on size. The smallest Snowflake warehouse and the smallest Databricks SQL warehouse
are not the same amount of compute, so report time **and cost**, not time alone.

## 3. From time to money

Speed is only half the answer; the business pays in money.

```
snowflake_cost  = seconds / 3600 * credits_per_hour[size] * price_per_credit      # 60-second minimum per resume
databricks_cost = seconds / 3600 * (dbu_per_hour * price_per_dbu
                                    + vm_price_per_hour * nodes)                   # VM part: classic compute only
```

Look up current list prices for your edition and region on the day; they change and vary by contract. Then account
for how the platforms bill in practice:

- **Minimums and idle time.** A Snowflake warehouse bills at least 60 seconds each time it resumes, and both
  platforms bill while compute sits idle before auto-suspend or auto-termination. For many short queries, idle time
  can cost more than the queries.
- **Serverless versus classic.** Serverless compute on Databricks bundles the VM cost into DBUs and starts in
  seconds; classic clusters bill VMs separately and take minutes to start.
- **Storage and data movement** are usually small next to compute, but not always: Time Travel on churning tables,
  many copies of data, or moving data between regions add up.

At the course's data sizes, expect both platforms to be fast and cheap. The 10x run is where differences start to
show, and real production volumes may be 100 or 1,000 times larger. Treat the results as a method you can repeat on
real data, not a verdict.

## 4. Beyond the benchmark

A recommendation also weighs things no stopwatch measures:

- **Team skills.** A SQL-heavy analytics team is productive on Snowflake on day one; a Python and Spark team is at
  home on Databricks.
- **Workload mix.** Mostly BI and SQL transformation favours Snowflake's simplicity. Heavy streaming, unstructured
  data or ML favours Databricks.
- **Administration.** Snowflake asks less of a platform team; Databricks offers more control and more to manage.
- **Ecosystem and existing estate.** Microsoft-centred organisations may weigh Fabric (week 10) too.
- **Openness.** Delta and Iceberg in your own storage keep options open; tomorrow's lesson shows both platforms
  reading one copy of data.
- **Commercial terms.** Committed-use discounts change the cost picture substantially.

## 5. The usual answer

**It depends on the workload, and many companies run both.** A common pattern is Databricks for ingestion, heavy
transformation, streaming and ML on the lakehouse, and Snowflake for governed SQL analytics, data sharing and BI, with
open table formats increasingly letting both read the same data. The valuable skill is not having a favourite; it is
being able to say which workload belongs where and back it with numbers, as your one-page recommendation does.

## Common mistakes

- Comparing cached runs, or one run of each query.
- Different data or different SQL on each platform.
- Reporting time without compute size or cost.
- Ignoring idle time and billing minimums.
- Using list prices from a slide or an old blog post.
- Treating results on small data as a verdict for production scale.

## Check your understanding

1. Name the three things a fair benchmark controls.
2. Why report both the first run and the median?
3. Why is time alone not enough to compare the platforms?
4. What costs appear on classic Databricks compute that do not appear on serverless?
5. Give two non-benchmark factors that can decide the choice.

<details><summary>Answers</summary>

1. The same data, the same work and the same rules (caches off, repeated runs, recorded sizes).
2. The first run shows cold performance; the median of repeats shows steady performance without noise.
3. The smallest compute sizes differ, so faster may simply mean more expensive.
4. The Azure virtual machine cost, billed separately from DBUs.
5. Any two of: team skills, workload mix, administration effort, existing estate, openness, commercial terms.

</details>

## Interview questions

- Snowflake or Databricks: how would you decide for a new project?
- How would you benchmark two data platforms fairly?
- How do the cost models of Snowflake and Databricks differ?

## Go deeper

- [Snowflake: understanding compute cost](https://docs.snowflake.com/en/user-guide/cost-understanding-compute)
- [Azure Databricks pricing](https://azure.microsoft.com/en-us/pricing/details/databricks/) and
  [Snowflake pricing](https://www.snowflake.com/en/pricing-options/) (check current values)
- [TPC-DS benchmark specification](https://www.tpc.org/tpcds/), the industry standard for decision-support
  benchmarks, useful for how a formal benchmark is defined
- [Data engineering system design](https://github.com/Rahul-Patel321/data-engineering-system-design), notes on
  platform design trade-offs (MIT)
