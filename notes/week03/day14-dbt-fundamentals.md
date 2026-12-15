# Day 14 concept notes: dbt fundamentals

*Week 3 · Snowflake advanced and dbt* · Reading time about 13 minutes ·
[Slides](../../slides/week03/day14-dbt-fundamentals.pdf) · [Lab](../../labs/day14/README.md)

By now you can load data into Snowflake and transform it with SQL. What is missing is engineering discipline
around that SQL: dependencies, testing, documentation, environments and version control. **dbt** (data build
tool) provides it. It has become the standard way to manage the transformation layer of ELT, and the same
project runs on Snowflake, Databricks and Fabric, which you will see in weeks 5 and 10.

## 1. What dbt is and is not

dbt is a command-line tool (dbt Core, free and open source) plus a hosted service (dbt Cloud). You write
**models**: each model is a `.sql` file containing one `SELECT` statement. dbt turns each into the right
`CREATE VIEW` or `CREATE TABLE` statement, works out the order to build them, runs them on your warehouse, tests
the results and generates documentation.

dbt does **not** move data between systems (that is ingestion: COPY, Data Factory, Auto Loader) and does not run
the SQL itself. All computation happens in the warehouse. dbt is the compiler and conductor; Snowflake is the
orchestra.

Why teams adopt it:

- **Everything is code in Git**: reviewed in pull requests, deployed by CI, reverted when wrong.
- **Dependencies are explicit**: dbt builds a graph from your references and runs models in the right order.
- **Testing is built in**: assertions about data run with every build.
- **Documentation and lineage are generated**, not written separately and forgotten.
- **Environments are cheap**: every developer builds into their own schema from the same code.

## 2. Project anatomy

```
dbt_cartwise/
  dbt_project.yml      # project name, folder settings, default materialisations
  packages.yml         # dbt packages such as dbt_utils
  models/
    staging/           # one model per source table: rename, cast, clean
      _sources.yml     # where raw data comes from
      _staging.yml     # tests and descriptions
      stg_orders.sql
    marts/             # facts and dimensions (day 15)
  snapshots/  macros/  seeds/  tests/  analyses/
```

Connection details live in **`profiles.yml`**, outside the project (by default in `~/.dbt/`), because they differ
per person and contain credentials. The course's `profiles.example.yml` reads everything from environment
variables, so nothing secret is ever committed. `dbt debug` checks that the profile, connection and project are
all valid, and is the first command to run when anything misbehaves.

A **target** is one named connection in the profile, such as `dev`, `ci` or `prod`. Each points at a different
schema or database, so the same code builds your personal copy (`dbt_<you>`) during development and the shared
production models after release.

## 3. Sources

Raw tables loaded by something other than dbt are declared as **sources**:

```yaml
version: 2
sources:
  - name: cartwise
    database: raw
    schema: cartwise
    tables:
      - name: orders
        loaded_at_field: updated_at
        freshness:
          warn_after: {count: 24, period: hour}
      - name: customers
      - name: order_items
```

Models refer to them with `{{ source('cartwise', 'orders') }}` instead of hard-coding `raw.cartwise.orders`.
That gives you one place to change a location, lineage that starts at the raw tables, and **freshness checks**:
`dbt source freshness` warns when the newest `updated_at` is older than the threshold, which catches a broken
loader before anyone notices stale dashboards.

## 4. Staging models

A staging model is the first, thin layer over a source: **one staging model per source table**, with renaming,
type casting and light cleaning, and **no joins** or business logic.

```sql
-- models/staging/stg_customers.sql
select
    customer_id,
    initcap(trim(first_name))      as first_name,
    initcap(trim(last_name))       as last_name,
    lower(email)                   as email,
    city,
    nullif(loyalty_tier, 'None')   as loyalty_tier,
    signup_date::date              as signup_date
from {{ source('cartwise', 'customers') }}
```

Everything downstream reads `stg_customers`, never the raw table. If the source renames a column, one staging
model changes and nothing else does. Staging is where week 1's cleaning ideas (keep the raw value, clean in a
predictable place) become structure.

## 5. ref and the DAG

Models refer to other models with `{{ ref('stg_customers') }}`. That one function does two jobs: it resolves to
the right database and schema for the current target, and it tells dbt that this model depends on
`stg_customers`. From all the `ref` and `source` calls dbt builds a **directed acyclic graph (DAG)** and runs
models in dependency order, in parallel where it can.

Never hard-code a table name that dbt builds. A hard-coded name breaks lineage, ignores the target (your dev
build would read production) and can run before the table is built.

**Selection syntax** lets you build part of the graph: `dbt build --select stg_orders` builds one model,
`--select +fct_sales` adds everything upstream of it, `--select stg_orders+` adds everything downstream, and
`--select staging` selects a folder.

## 6. Materialisations

Each model is **materialised** in one of four ways, set in `dbt_project.yml` per folder or in the model's
`config()`:

| Type | Builds | Use for |
| --- | --- | --- |
| `view` | A view | Staging: no storage, always current, cheap to build |
| `table` | A table, rebuilt in full each run | Marts that are read often and rebuild quickly |
| `incremental` | A table, adding or merging only new rows | Large facts (day 15) |
| `ephemeral` | Nothing; inlined as a CTE into the models that use it | Small helper logic |

Start with views for staging and tables for marts, and move a model to incremental only when a full rebuild
becomes too slow or too expensive. Incremental models are faster but add logic that can go wrong.

## 7. Tests

dbt tests are queries that return the rows breaking a rule. Zero rows means the test passes. Four **generic
tests** cover most needs and are declared in YAML:

```yaml
models:
  - name: stg_customers
    columns:
      - name: customer_id
        tests: [unique, not_null]
      - name: email
        tests:
          - unique:
              config: {severity: warn}
  - name: stg_orders
    columns:
      - name: customer_id
        tests:
          - relationships: {to: ref('stg_customers'), field: customer_id}
      - name: channel
        tests:
          - accepted_values: {values: ['Store', 'Online', 'App']}
```

- **`unique`** and **`not_null`** belong on every primary key, without exception.
- **`relationships`** checks that every foreign key exists in the parent: the orphan check from day 3.
- **`accepted_values`** catches unexpected categories, such as a new channel nobody told you about.

Packages such as `dbt_utils` add more (`accepted_range`, `expression_is_true`, `unique_combination_of_columns`),
and a **singular test** is any `.sql` file in `tests/` that returns bad rows, for one-off business rules.

**Severity** matters. A test with `severity: error` (the default) stops models that depend on the failure from
building. `severity: warn` reports and continues. Use `warn` for known, accepted issues that later models handle,
such as Cartwise's 400 duplicated emails and 600 missing cities, and `error` for anything that would make
downstream numbers wrong. A test that is always failing and always ignored teaches people to ignore tests; either
fix the data or set the severity deliberately and document why.

## 8. dbt build

`dbt run` builds models; `dbt test` runs tests; **`dbt build`** does seeds, models, snapshots and tests together,
in DAG order, testing each model before building what depends on it. Use `dbt build` as your default command.
On the Cartwise staging layer you should see the planted issues surface as test results: 400 duplicated emails,
280 orphan orders, 15 products without a category and 600 customers without a city.

Every run writes artifacts to `target/`: the compiled SQL for each model (open it to see exactly what ran), and
`manifest.json` and `run_results.json`, which CI and documentation tools read.

## Common mistakes

- Hard-coding table names instead of `ref` and `source`.
- Joins and business logic in staging models.
- Committing `profiles.yml` with credentials.
- Primary keys without `unique` and `not_null` tests.
- Every test at `warn`, so nothing ever stops a bad build.
- Making everything incremental from day one.
- Debugging a model without looking at its compiled SQL in `target/`.

## Check your understanding

1. What two things does `ref()` do?
2. Why does each source table get exactly one staging model?
3. Which materialisation suits staging models, and why?
4. What is the difference between `severity: warn` and `severity: error`?
5. What does `dbt build` do that `dbt run` does not?

<details><summary>Answers</summary>

1. Resolves the right relation for the current target, and records a dependency for the DAG.
2. It isolates every downstream model from source changes; one place to rename, cast and clean.
3. Views: no storage, always current and cheap to build.
4. `warn` reports and continues; `error` fails and skips models that depend on it.
5. It also runs seeds, snapshots and tests, in DAG order, testing each model before its children build.

</details>

## Interview questions

- What problem does dbt solve, and where does it sit in an ELT architecture?
- How do you structure a dbt project?
- How do you test data quality in dbt, and how do you handle known issues?

## Go deeper

- dbt documentation: [about dbt projects](https://docs.getdbt.com/docs/build/projects),
  [sources](https://docs.getdbt.com/docs/build/sources),
  [materializations](https://docs.getdbt.com/docs/build/materializations),
  [data tests](https://docs.getdbt.com/docs/build/data-tests),
  [how we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview)
- [Jaffle shop](https://github.com/dbt-labs/jaffle-shop), dbt Labs' reference project
- [How they dbt](https://github.com/stumelius/howtheydbt), a list of public dbt projects from real companies (CC0)
- [Data engineering with dbt](https://github.com/PacktPublishing/Data-engineering-with-dbt), example code from the
  Packt book by Roberto Zagni (MIT)
