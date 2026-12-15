# Day 25 concept notes: Databricks SQL and dbt on Databricks

*Week 5 · Azure Databricks* · Reading time about 12 minutes ·
[Slides](../../slides/week05/day25-databricks-sql-and-dbt-on-databricks.pdf) · [Lab](../../labs/day25/README.md)

The last day of the Databricks week brings the warehouse-style features: SQL warehouses for BI, the week 3 dbt
project running on a second platform, dashboards, fine-grained governance and cost tracking. By the end you have
built the same Cartwise marts on Snowflake and on Databricks, and you know where the two differ, which is the raw
material for week 9's comparison.

## 1. Databricks SQL and SQL warehouses

**Databricks SQL** is the part of Databricks built for analysts and BI tools: a SQL editor, saved queries,
dashboards and alerts, all running on **SQL warehouses**. A SQL warehouse is a compute cluster tuned for SQL, using
the **Photon** engine (a vectorised engine written in C++) and features such as result caching and intelligent
workload management. **Serverless SQL warehouses** start in seconds and scale with load, so they suit dashboards
and dbt, which send many short queries.

Conceptually this is Databricks' answer to a Snowflake virtual warehouse: compute you size, start and stop
independently of the data, which stays in Delta tables in your storage.

## 2. One dbt project, two platforms

dbt talks to each platform through an **adapter**. `dbt-databricks` connects to a SQL warehouse; the project is
unchanged apart from a new target in `profiles.yml`:

```yaml
dbt_cartwise:
  target: snowflake
  outputs:
    snowflake: { ... as on day 14 ... }
    databricks:
      type: databricks
      host: "{{ env_var('DATABRICKS_HOST') }}"
      http_path: "{{ env_var('DATABRICKS_HTTP_PATH') }}"
      token: "{{ env_var('DATABRICKS_TOKEN') }}"
      catalog: cartwise
      schema: "dbt_{{ env_var('USER', 'dev') }}"
```

`dbt build --target databricks` builds the same models into Unity Catalog. Incremental models become Delta
`MERGE` statements, snapshots work the same way and tests run unchanged. For production, prefer OAuth or a service
principal over a personal access token; the token here keeps the lab simple.

### Where SQL dialects differ

Most of the project runs without change. The differences you will hit:

| Snowflake | Databricks SQL | Fix in dbt |
| --- | --- | --- |
| `dayofweekiso(d)` (Monday = 1) | `dayofweek(d)` (Sunday = 1) | A dispatch macro |
| `x::number(14,2)` | `cast(x as decimal(14,2))` | Use `cast()` everywhere |
| `QUALIFY` | `QUALIFY` | No change |
| `VARIANT`, `:` paths | `STRUCT` / `VARIANT`, `:` and `.` paths | Separate staging per platform if needed |
| Transient tables | Delta tables | Configuration per target |
| Snapshots | Snapshots (Delta `MERGE`) | No change |

The best fix is to write portable SQL in the first place: `cast()` instead of `::`, standard functions, and
platform-specific logic isolated in macros.

### adapter.dispatch

`adapter.dispatch` lets one macro name have an implementation per adapter, and dbt picks the right one at compile
time:

```sql
{% macro is_weekend(d) %}
  {{ return(adapter.dispatch('is_weekend')(d)) }}
{% endmacro %}

{% macro snowflake__is_weekend(d) %} dayofweekiso({{ d }}) in (6, 7) {% endmacro %}
{% macro databricks__is_weekend(d) %} dayofweek({{ d }}) in (1, 7) {% endmacro %}
{% macro default__is_weekend(d) %} extract(dow from {{ d }}) in (0, 6) {% endmacro %}
```

Models call `{{ is_weekend('date_day') }}` and never mention a platform. A `default__` version covers any other
adapter, such as DuckDB, which the course uses for local tests. Adding Fabric later means adding one more macro, not
editing models. This is how packages such as `dbt_utils` work across dozens of warehouses.

### Proving the platforms agree

After building on both targets, compare `fct_sales` row counts and revenue. Both should give 232,544 lines and
51,314,271.81 INR. When two independent implementations agree to the paisa, you can trust both; when they disagree,
the difference points straight at a dialect or logic bug. The course's `analyses/reconcile_by_day.sql` compares
totals by day so mismatches are easy to locate.

## 3. AI/BI dashboards

Databricks **AI/BI dashboards** are built in the workspace on SQL warehouse queries: datasets, visualisations,
filters and scheduled refreshes, shareable with users who have access to the underlying data. **Genie** spaces add
natural-language questions over a curated set of tables. For the lab, a dashboard with daily sales, sales by city
and top products is enough to show the gold layer working end to end. Because dashboards query Unity Catalog
tables, the governance below applies to them automatically.

## 4. Fine-grained governance in Unity Catalog

Day 21 gave you table grants. Unity Catalog also supports column masks and row filters, written as SQL functions,
the counterpart of Snowflake's masking and row access policies from day 12.

```sql
GRANT SELECT ON SCHEMA cartwise.gold TO `analysts`;

CREATE FUNCTION cartwise.gov.mask_email(e STRING)
RETURN CASE WHEN is_account_group_member('data_engineers') THEN e
            ELSE regexp_replace(e, '.+@', '*****@') END;
ALTER TABLE cartwise.silver.customers ALTER COLUMN email SET MASK cartwise.gov.mask_email;

CREATE FUNCTION cartwise.gov.pune_only(city STRING)
RETURN is_account_group_member('data_engineers') OR city = 'Pune';
ALTER TABLE cartwise.gold.daily_sales SET ROW FILTER cartwise.gov.pune_only ON (city);
```

- `is_account_group_member` checks group membership, so policies follow team membership.
- Masks and filters apply to every query, from notebooks, SQL warehouses, dashboards or dbt.
- For many tables, **attribute-based access control** with governed tags lets one policy apply to every column
  tagged as PII, the equivalent of Snowflake's tag-based masking.

Unity Catalog also records **lineage** automatically, down to columns, for queries run on Databricks, and keeps an
**audit log** of who accessed what. Both are queryable as system tables.

## 5. Cost with system tables

Databricks records usage in **system tables** in the `system` catalog (an account admin may need to enable them):

```sql
SELECT usage_date, sku_name, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= current_date() - 7
GROUP BY ALL
ORDER BY usage_date;
```

`system.billing.usage` records DBUs by workspace, SKU, job, warehouse and tags; joining to
`system.billing.list_prices` gives an estimated cost. Tagging clusters, jobs and warehouses (team, project,
environment) makes the numbers attributable. Remember that classic compute also has an Azure VM cost that does not
appear in DBU usage; Azure Cost Management shows it.

## 6. Bringing the week together

Graded lab 4 checks the whole platform: a scheduled job that loads a new day end to end, expectations that report
rejected rows, dbt building on both platforms with matching totals, working masks and row filters, and a short cost
write-up. Together with week 3, you now have the same business result built twice, on a warehouse and on a
lakehouse, with notes on every difference.

## Common mistakes

- Snowflake-only syntax such as `::` scattered through models.
- Editing models per platform instead of using dispatch macros.
- Personal access tokens in production jobs.
- Comparing platform totals without checking that both used the same filters and statuses.
- Granting to individuals, or masking with user names instead of groups.
- Estimating Databricks cost from DBUs alone on classic compute.

## Check your understanding

1. What is a SQL warehouse for, and how does it relate to a Snowflake warehouse?
2. How does `adapter.dispatch` choose which macro to run?
3. Why is matching `fct_sales` totals on two platforms valuable?
4. How do Unity Catalog column masks compare with Snowflake masking policies?
5. What does `system.billing.usage` not include for classic compute?

<details><summary>Answers</summary>

1. SQL and BI workloads; like Snowflake's warehouse, it is compute separate from the stored data.
2. By the adapter in use: it looks for `<adapter>__<name>` and falls back to `default__<name>`.
3. Independent implementations agreeing proves both are right; a mismatch pinpoints a bug.
4. Same idea: a function attached to a column, applied at query time by group or role.
5. The Azure virtual machine cost, which is billed by Azure.

</details>

## Interview questions

- How would you make a dbt project run on more than one warehouse?
- Compare governance features in Snowflake and Unity Catalog.
- How do you monitor and attribute cost on Databricks?

## Go deeper

- [dbt: Databricks setup](https://docs.getdbt.com/docs/core/connect-data-platform/databricks-setup) and
  [dispatch](https://docs.getdbt.com/reference/dbt-jinja-functions/dispatch)
- Azure Databricks: [SQL warehouses](https://learn.microsoft.com/en-us/azure/databricks/compute/sql-warehouse/),
  [row filters and column masks](https://learn.microsoft.com/en-us/azure/databricks/tables/row-and-column-filters),
  [billable usage system table](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/billing),
  [AI/BI dashboards](https://learn.microsoft.com/en-us/azure/databricks/dashboards/)
- [Modern data engineering with dbt, Databricks and Azure](https://github.com/airscholar/modern-data-eng-dbt-databricks-azure),
  an example project combining the three
