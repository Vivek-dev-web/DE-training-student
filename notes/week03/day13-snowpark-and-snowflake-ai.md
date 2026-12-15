# Day 13 concept notes: Snowpark and Snowflake AI

*Week 3 · Snowflake advanced and dbt* · Reading time about 12 minutes ·
[Slides](../../slides/week03/day13-snowpark-and-snowflake-ai.pdf) · [Lab](../../labs/day13/README.md)

SQL handles most transformation work, but not all of it. Cleaning six phone number formats, calling a Python
library or scoring a model is awkward or impossible in SQL. The old answer was to pull the data out to a Python
server, process it and push it back. **Snowpark** runs your Python inside Snowflake instead, next to the data.
Today you also try **Cortex**, Snowflake's AI functions, and learn what they cost.

## 1. Bring the code to the data

Moving data is slow, expensive and a security risk: every extract is another copy to protect. Snowpark keeps
data in Snowflake and moves the code:

- **DataFrame operations** you write in Python are translated into SQL and run on a warehouse.
- **User-defined functions (UDFs)** and **stored procedures** written in Python are uploaded and executed inside
  Snowflake's secure Python runtime.
- Popular libraries from the Anaconda channel (pandas, numpy, scikit-learn and many more) are available inside
  that runtime without installing anything yourself.

Your laptop only sends instructions and receives results. A transformation over 100 million rows runs at the
same speed whether you start it from a laptop on hotel Wi-Fi or a server in the data centre.

## 2. Sessions and DataFrames

A Snowpark **session** is a connection with a role, warehouse, database and schema:

```python
import os
from snowflake.snowpark import Session

session = Session.builder.configs({
    "account": os.environ["SF_ACCOUNT"],
    "user": os.environ["SF_USER"],
    "password": os.environ["SF_PASSWORD"],     # key-pair authentication in real projects
    "role": "TRANSFORMER", "warehouse": "WH_TRANSFORM",
    "database": "RAW", "schema": "CARTWISE",
}).create()

orders = session.table("ORDERS")
```

Credentials come from the environment, as on day 4. For anything beyond a lab, use **key-pair authentication**
rather than a password: the private key stays on the machine or in Key Vault and is never typed or shared.

A Snowpark **DataFrame** looks like a pandas DataFrame but behaves like a Spark one: it is **lazy**. Building it
does nothing; Snowpark only records the steps. Work happens when you call an **action** such as `show()`,
`collect()`, `count()` or `write`:

```python
from snowflake.snowpark.functions import col, sum as sum_

sales_by_channel = (
    orders
    .filter(col("ORDER_STATUS") == "Completed")
    .group_by(col("CHANNEL"))
    .agg(sum_("ORDER_TOTAL").alias("SALES"))
)
sales_by_channel.explain()          # the SQL Snowpark will run
sales_by_channel.write.save_as_table("ANALYTICS.PUBLIC.SALES_BY_CHANNEL", mode="overwrite")
```

`explain()` shows the generated SQL, which is the best way to understand what Snowpark is really doing. Because
the work is pushed down as SQL, DataFrame transformations get the same optimiser, pruning and caching as
handwritten SQL.

Two habits matter. Avoid `collect()` or `to_pandas()` on large results: they bring every row to your machine,
which is the very thing Snowpark exists to avoid. And note the identifier case: unquoted Snowflake names are
stored in upper case, so `col("ORDER_STATUS")` matches a column created as `order_status`.

The verbs (`filter`, `select`, `group_by`, `agg`, `join`, `with_column`) are deliberately close to PySpark's. What
you learn today transfers directly to week 4.

## 3. Python UDFs

A **UDF** extends SQL with a function written in Python. It suits logic that is natural in Python and painful in
SQL, such as normalising the six phone formats in the Cartwise supplier feed:

```python
import re
from snowflake.snowpark.types import StringType

def std_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) < 10:
        return None
    return f"+91-{digits[-10:-5]}-{digits[-5:]}"

session.udf.register(
    std_phone, name="STD_PHONE",
    return_type=StringType(), input_types=[StringType()],
    is_permanent=True, stage_location="@STG_CARTWISE", replace=True,
)
```

Once registered as a permanent UDF, anyone with the right grant can call it from plain SQL:
`SELECT STD_PHONE(phone) FROM raw.cartwise.suppliers`. The code is stored in the stage you name.

Scalar UDFs run once per row, which carries overhead. For large tables, **vectorised UDFs** receive batches of
rows as pandas Series and are much faster. **User-defined table functions (UDTFs)** return several rows per
input, for jobs such as splitting a string into parts.

Test the function as plain Python first, with every input format and edge case (`None`, too few digits). A UDF is
much harder to debug once it is running inside a query.

## 4. Stored procedures

A **stored procedure** wraps a whole job: read tables, transform, write, return a status. Snowpark procedures
receive a session as their first argument:

```python
from snowflake.snowpark.functions import call_udf, col

def clean_suppliers(session) -> str:
    df = session.table("RAW.CARTWISE.SUPPLIERS")
    out = df.with_column("PHONE_STD", call_udf("STD_PHONE", col("PHONE")))
    out.write.save_as_table("RAW.CARTWISE.SUPPLIERS_CLEAN", mode="overwrite")
    return f"{out.count()} suppliers cleaned"

session.sproc.register(
    clean_suppliers, name="CLEAN_SUPPLIERS",
    packages=["snowflake-snowpark-python"],
    is_permanent=True, stage_location="@STG_CARTWISE", replace=True,
)
session.call("CLEAN_SUPPLIERS")       # or in SQL: CALL CLEAN_SUPPLIERS();
```

Because a procedure is callable from SQL, it fits into the rest of the platform: a Snowflake task can run it on a
schedule, dbt can call it as a hook and Data Factory can call it with a script activity. The status message it
returns ends up in task history or pipeline logs.

UDF or procedure? A UDF transforms values inside a query. A procedure performs a job.

## 5. Choosing SQL, Snowpark or Spark

| Tool | Best for |
| --- | --- |
| SQL | Joins, aggregates, `MERGE`, most modelling. The default. |
| Snowpark | Python logic or libraries on data already in Snowflake: regex cleaning, ML scoring, complex parsing |
| Spark | Data that lives in the lake, very large file processing, or workloads that need Spark's ecosystem |

Prefer SQL when it expresses the logic clearly; it is easier to review, and every analyst can read it. Reach for
Snowpark when Python is genuinely better, not because the team is more comfortable in Python. Spark appears
next week; the comparison in week 9 puts numbers on these choices.

## 6. Cortex AI functions

**Snowflake Cortex** provides large language model and machine learning functions callable from SQL. Some are
task-specific (sentiment, summarisation, translation, classification); `COMPLETE` sends a prompt to a chosen
model and returns its answer:

```sql
SELECT product_name,
       SNOWFLAKE.CORTEX.COMPLETE(
         'mistral-large2',
         'Give one word for the shelf this product goes on: ' || product_name
       ) AS shelf
FROM raw.cartwise.products
SAMPLE (20 ROWS);
```

The data stays inside Snowflake's governance boundary, which is often what makes AI on business data acceptable
to security teams. Three cautions:

- **Cost.** Cortex functions are billed per token processed. A prompt applied to every row of a large table can
  cost far more than the warehouse. Always try on a `SAMPLE` first and check the cost views before scaling up.
- **Models and regions change.** Model names and their availability by region change often, and trial accounts
  have limits. Check the current model list before relying on one.
- **Outputs are not deterministic facts.** Treat generated labels as suggestions to validate, especially if they
  feed reports. Asking for a fixed set of answers and checking the result against it makes outputs much easier to
  trust.

## Common mistakes

- Calling `to_pandas()` on a large table and wondering why it is slow.
- Forgetting that unquoted identifiers are upper case.
- Writing a UDF without testing the function as plain Python first.
- Using a row-by-row UDF on a huge table when a vectorised UDF or plain SQL would do.
- Using passwords instead of key pairs for automated jobs.
- Running an AI function over a whole table without checking cost on a sample.

## Check your understanding

1. Where does a Snowpark DataFrame transformation actually run?
2. What triggers execution of a lazy Snowpark DataFrame?
3. When would you write a stored procedure instead of a UDF?
4. Why is `SAMPLE` important when trying a Cortex function?
5. Give one reason to prefer SQL over Snowpark for a transformation.

<details><summary>Answers</summary>

1. On a Snowflake warehouse, as generated SQL.
2. An action such as `show()`, `collect()`, `count()` or a write.
3. When you need a whole job (read, transform, write, return status) rather than a value inside a query.
4. Cortex is billed per token; a sample shows cost and quality before you scale up.
5. It is easier for more people to read and review, and it is the simplest tool for set logic.

</details>

## Interview questions

- What is Snowpark, and when would you use it instead of SQL?
- How do UDFs, vectorised UDFs and stored procedures differ?
- How would you use an LLM on warehouse data while controlling cost and risk?

## Go deeper

- Snowflake documentation: [Snowpark Python developer guide](https://docs.snowflake.com/en/developer-guide/snowpark/python/index),
  [creating Python UDFs](https://docs.snowflake.com/en/developer-guide/udf/python/udf-python-introduction),
  [Snowflake Cortex AI functions](https://docs.snowflake.com/en/user-guide/snowflake-cortex/llm-functions)
- [Data engineering with Snowpark Python](https://github.com/Snowflake-Labs/sfguide-data-engineering-with-snowpark-python),
  a Snowflake Labs guide (Apache-2.0)
- [Getting started with data engineering and ML using Snowpark](https://github.com/Snowflake-Labs/sfguide-getting-started-dataengineering-ml-snowpark-python),
  a Snowflake Labs guide with notebooks (Apache-2.0)
