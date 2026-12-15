# Day 15 concept notes: dbt intermediate

*Week 3 · Snowflake advanced and dbt* · Reading time about 13 minutes ·
[Slides](../../slides/week03/day15-dbt-intermediate.pdf) · [Lab](../../labs/day15/README.md)

Yesterday's staging layer cleans each source on its own. Today you build the **marts**: the star schema you
designed on day 7, made real in dbt. Three new techniques make it production-worthy: incremental models for the
large fact, snapshots for customer history, and Jinja macros and packages to avoid repeating yourself. You finish
by documenting the project so others can use it.

## 1. Incremental models

`fct_sales` has one row per order line of a completed order: 232,544 rows for Cartwise, and growing every day.
Rebuilding it in full each run is fine at this size and wasteful at a hundred times the size. An **incremental
model** builds the whole table on its first run and afterwards processes only new or changed source rows.

```sql
{{ config(materialized='incremental', unique_key='order_item_id') }}

select i.order_item_id, o.order_id, o.order_ts::date as order_date,
       o.customer_id, o.store_id, i.product_id,
       i.quantity, i.unit_price, i.discount_pct, i.line_total, o.updated_at
from {{ ref('stg_order_items') }} i
join {{ ref('stg_orders') }} o using (order_id)
where o.order_status = 'Completed'
{% if is_incremental() %}
  and o.updated_at > (select max(updated_at) from {{ this }})
{% endif %}
```

- **`is_incremental()`** is true only when the table already exists and the run is not a full refresh. The filter
  inside it limits the source to rows newer than what the table holds.
- **`{{ this }}`** refers to the model's own existing table.
- **`unique_key`** turns the insert into a **merge** (on Snowflake, a `MERGE` statement): a row whose key already
  exists is updated instead of duplicated. Without a unique key, an incremental model only appends.
- **`dbt build --full-refresh`** rebuilds from scratch, which you need after changing the model's logic, because
  rows already in the table were built with the old logic.

The filter column is the whole game. Filtering on `updated_at` rather than `order_date` is what catches
**late-arriving orders**: an order from 3 July that arrives on 5 July has an old `order_date` but a new
`updated_at`. Filter on `order_date` and those 1,485 late orders never reach the fact table. Two other refinements
are common in production: a **lookback window** (process the last few days again every run, relying on
`unique_key` to avoid duplicates) to cover clock skew, and `on_schema_change` to decide what happens when the
model gains a column.

Incremental models trade simplicity for speed. Use them when the full rebuild hurts, and always keep the ability
to full-refresh.

## 2. Snapshots: SCD type 2 in dbt

On day 7 you decided that customer city and loyalty tier need **type 2 history**. On day 11 you built
`customers_current`, which always holds the latest values and therefore forgets the past. A dbt **snapshot**
watches a table and records every change as a new row.

```sql
{% snapshot snap_customers %}
{{ config(
    target_schema='snapshots',
    unique_key='customer_id',
    strategy='timestamp',
    updated_at='updated_at'
) }}
select * from {{ source('cartwise', 'customers_current') }}
{% endsnapshot %}
```

Each time the snapshot runs, dbt compares the source with what it captured before. For a changed row it closes
the old version (sets `dbt_valid_to`) and inserts the new one with a fresh `dbt_valid_from`. Rows that are still
current have `dbt_valid_to` null.

Two **strategies** detect change:

- **`timestamp`**: a row changed if its `updated_at` is newer. `dbt_valid_from` is taken from the source's
  `updated_at`, so history lines up with when the change really happened. Use it whenever the source has a
  trustworthy update timestamp.
- **`check`**: a row changed if any listed column differs. It works without a timestamp, but `dbt_valid_from` is
  the time the snapshot *ran*. If the first snapshot runs today, every customer's first version starts today, so
  a point-in-time join from a July order finds no valid row at all. The course switched to the timestamp strategy
  for exactly this reason.

Snapshots only see the state at the moment they run. If a customer changes twice between runs, the middle state is
never captured. Run snapshots after every load of the source, and treat the snapshot table as precious: unlike
models, it cannot be rebuilt from source, because the source no longer holds the history. A snapshot can also
record deletes (the `hard_deletes` setting in recent dbt versions), closing the last version of a customer who
disappears.

`dim_customer` is then a model on top of the snapshot that adds a surrogate key and friendly `valid_from`,
`valid_to` and `is_current` columns. Facts join to it on the customer key with the order date between
`valid_from` and `valid_to`, which gives each order the tier the customer had at the time.

## 3. Jinja and macros

dbt models are SQL files with **Jinja** templating: `{{ ... }}` outputs a value and `{% ... %}` runs logic such as
`if` and `for`. dbt compiles the Jinja into plain SQL before sending it to the warehouse; the compiled SQL in
`target/compiled/` is what actually ran.

A **macro** is a reusable piece of Jinja, defined in `macros/`:

```sql
{% macro inr(col) %}
    round({{ col }}, 2)::number(14, 2)
{% endmacro %}
```

```sql
select {{ inr('line_total') }} as line_total
```

Use macros for rules that must be applied the same way everywhere, such as currency rounding, fiscal calendars
or surrogate keys, so a change is made once. Do not use them to hide simple SQL; a model full of macro calls is
harder to read than plain SQL.

Macros also make a project **portable**. `adapter.dispatch` lets one macro have different implementations per
warehouse. The course's `is_weekend` macro has Snowflake, Databricks and default versions, which is how the same
project builds on both platforms in week 5.

## 4. Packages and seeds

**Packages** are dbt projects you install as dependencies, listed in `packages.yml` and installed with `dbt deps`.
`dbt_utils` is the most widely used. It provides tests such as `accepted_range` and macros such as `date_spine`,
which generates one row per day and gives you a date dimension in a few lines:

```sql
with spine as (
  {{ dbt_utils.date_spine(datepart="day",
       start_date="cast('2026-01-01' as date)",
       end_date="cast('2027-01-01' as date)") }}
)
select date_day,
       {{ is_weekend('date_day') }} as is_weekend,
       h.holiday_name
from spine
left join {{ ref('holidays') }} h on h.holiday_date = spine.date_day
```

**Seeds** are small CSV files in `seeds/` that `dbt seed` (or `dbt build`) loads as tables. They suit static
reference data that changes rarely and belongs with the code, such as a holiday calendar or country codes. They do
not suit data that changes often or comes from a system; that should be a source.

## 5. Documentation, lineage and exposures

Every model and important column gets a one-sentence description in YAML. `dbt docs generate` builds a static
website from your project: descriptions, column types, tests and an interactive **lineage graph** from sources to
marts. Because it is generated from the code, it never falls out of date the way a wiki does. It can be hosted as
a static site.

**Exposures** declare who uses the data, for example the sales dashboard that reads `fct_sales`. They appear in
the lineage graph, so before changing a model you can see which reports depend on it. That is the first question
to ask before any change in a shared data platform.

## 6. What good marts look like

By the end of the day the project should show the whole path: sources, staging views, a snapshot, dimension and
fact tables, tests on every key, known issues set to `warn` with a reason, descriptions on every model and an
exposure. Graded lab 2 marks exactly these: correct grain and incremental logic, a working SCD2 dimension, tests,
the date dimension with a seed and a macro, and documentation.

## Common mistakes

- Filtering an incremental model on the business date instead of the update timestamp, losing late rows.
- Changing incremental logic without a full refresh.
- Using the `check` snapshot strategy when a reliable `updated_at` exists.
- Running snapshots rarely and missing intermediate changes.
- Dropping or rebuilding a snapshot table as if it were a model.
- Macros for everything, making models unreadable.
- Seeds for data that changes daily.

## Check your understanding

1. What does `unique_key` change in an incremental model?
2. Why does `fct_sales` filter on `updated_at` rather than `order_date`?
3. Why can a snapshot table not be rebuilt from source?
4. What is wrong with `dbt_valid_from` under the `check` strategy for historical joins?
5. What are exposures for?

<details><summary>Answers</summary>

1. New rows are merged on the key, so changed rows are updated instead of duplicated.
2. Late-arriving orders have an old `order_date` but a new `updated_at`; filtering on the date would skip them.
3. The source only holds current values; the history exists only in the snapshot.
4. It is the time the snapshot ran, so early history starts too late and point-in-time joins miss.
5. To record which dashboards and applications use a model, so the impact of a change is visible.

</details>

## Interview questions

- How do incremental models work in dbt, and what can go wrong?
- How would you implement a slowly changing dimension in dbt?
- How do you keep a dbt project maintainable as it grows to hundreds of models?

## Go deeper

- dbt documentation: [incremental models](https://docs.getdbt.com/docs/build/incremental-models),
  [snapshots](https://docs.getdbt.com/docs/build/snapshots),
  [Jinja and macros](https://docs.getdbt.com/docs/build/jinja-macros),
  [seeds](https://docs.getdbt.com/docs/build/seeds),
  [exposures](https://docs.getdbt.com/docs/build/exposures)
- [dbt_utils package](https://github.com/dbt-labs/dbt-utils)
- [dbt project evaluator](https://github.com/dbt-labs/dbt-project-evaluator), a package that checks a project
  against dbt Labs' best practices
- [dbt audit helper](https://github.com/dbt-labs/dbt-audit-helper), macros for comparing a refactored model with
  the original (Apache-2.0)
