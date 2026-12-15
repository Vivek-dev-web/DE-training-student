# dbt_cartwise

One dbt project that builds the Cartwise marts on Snowflake (days 14–15) and on Databricks (day 25).

```bash
pip install dbt-core dbt-snowflake dbt-databricks
cp profiles.example.yml ~/.dbt/profiles.yml   # then set the SF_* / DATABRICKS_* environment variables
dbt deps
dbt build --target snowflake        # seeds, models, snapshot and tests in dependency order
dbt build --target databricks
```

Expected on the default dataset: `fct_sales` holds 232,544 rows and 51,314,271.81 INR. The warning tests
(duplicate emails, missing cities and categories, orphan orders) are the planted data issues.

Tested end to end on DuckDB with the default dataset: 39 passing checks and 5 warnings, one per planted issue.
