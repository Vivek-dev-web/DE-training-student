# Day 9 concept notes: Loading data into Snowflake

*Week 2 · Foundations and Snowflake core* · Reading time about 12 minutes ·
[Slides](../../slides/week02/day09-loading-data-into-snowflake.pdf) · [Lab](../../labs/day09/README.md)

Yesterday you built an empty, well-governed account. Today you fill the `RAW` database with every Cartwise file.
Bulk loading in Snowflake revolves around three objects: a **stage** where files wait, a **file format** that says
how to read them, and the **`COPY INTO`** command that loads them. Add semi-structured JSON with `VARIANT` and
you can load anything the course throws at you.

## 1. Stages: where files wait

Snowflake does not read files from your laptop directly. Files are first placed in a **stage**, a named location
Snowflake can read:

- **Internal stages** live inside Snowflake's own storage. You upload to them with the `PUT` command from SnowSQL
  or the Snowflake CLI, or through Snowsight's upload dialog. They need no cloud account, which makes them ideal
  for this week.
- **External stages** point at your own cloud storage, such as an ADLS container, through a **storage
  integration** that holds the trust relationship. You switch to an external stage with Snowpipe in week 7.
- Every table and user also has an implicit stage (`@%orders`, `@~`), handy for quick tests.

```sql
CREATE FILE FORMAT ff_csv
  TYPE = CSV
  SKIP_HEADER = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  NULL_IF = ('', 'NULL');

CREATE STAGE stg_cartwise FILE_FORMAT = ff_csv;
```

```bash
# from SnowSQL or the Snowflake CLI on your laptop
PUT file://data/cartwise_data/orders/*.csv @stg_cartwise/orders/ AUTO_COMPRESS=TRUE;
```

`PUT` compresses files with gzip by default before upload. Snowflake reads compressed files directly, so you
never need to decompress them.

## 2. File formats: how to read

A **file format** object describes the parsing rules once, so every stage and `COPY` that uses it reads files the
same way. For CSV the important options are the delimiter, how many header lines to skip, the quote character,
which strings mean `NULL`, and the date and timestamp formats if they are not ISO standard. JSON and Parquet
formats have their own options, such as `STRIP_OUTER_ARRAY` for a JSON file that is one big array.

Naming formats (`ff_csv`, `ff_json`) instead of repeating options in every statement means a change, such as a
vendor switching to semicolons, is made in one place.

## 3. COPY INTO

`COPY INTO <table> FROM <stage>` loads staged files into a table, in parallel across files.

```sql
CREATE TABLE raw.cartwise.orders (
  order_id STRING, order_ts TIMESTAMP_NTZ, customer_id STRING, store_id STRING,
  channel STRING, order_status STRING, payment_method STRING, item_count INT,
  order_total NUMBER(12,2), currency STRING, created_at TIMESTAMP_NTZ, updated_at TIMESTAMP_NTZ);

COPY INTO raw.cartwise.orders
FROM @stg_cartwise/orders/
PATTERN = '.*orders_2026-.*[.]csv';
```

The most important behaviour is **load metadata**. For each table, Snowflake remembers which files it has loaded
(by name and checksum) for 64 days. Run the same `COPY` again and it loads 0 files. That makes `COPY` idempotent
for new files: you can schedule it every hour and only new files load. `FORCE = TRUE` overrides the check and
reloads everything, which is almost always a way to create duplicates. Use it only when you have emptied the
table first.

`PATTERN` selects files with a regular expression. After a load, `information_schema.load_history` (or the
`COPY_HISTORY` table function) shows each file, its row count and status, which is the evidence you need when
someone asks "did yesterday's file load?"

**Many medium files load faster than one huge file**, because Snowflake loads files in parallel. Snowflake's
guidance is files of roughly 100 to 250 MB compressed. The 90 daily Cartwise order files load in seconds.

## 4. When rows are bad

Real files contain bad rows: a text value in a number column, a row with too many fields. Snowflake gives you
three tools.

**Check before loading.** `VALIDATION_MODE = RETURN_ERRORS` parses the files and returns the errors without
loading anything. Make it a habit for every new source.

**Decide what one bad row should do.** The `ON_ERROR` option sets the policy:

| Option | Effect |
| --- | --- |
| `ABORT_STATEMENT` (default for bulk loads) | Any error fails the whole load |
| `CONTINUE` | Load the good rows, skip the bad ones |
| `SKIP_FILE` | Skip any file with an error, load the clean files |

**Inspect what was rejected.** `SELECT * FROM TABLE(VALIDATE(raw.cartwise.products, JOB_ID => '_last'))`
returns the rejected rows of the last load and why.

Choose the policy per source. A finance feed probably wants `ABORT_STATEMENT`: half a ledger is worse than none.
A clickstream feed can `CONTINUE` and report the count.

Know what a load error is *not*. Cartwise products with negative prices load without complaint: `-49.50` is a
perfectly valid number. Loading checks **structure**; **business rules** such as "price must be positive" are
data quality checks that belong in dbt tests next week. Mixing the two up leads people to believe "the load
succeeded, so the data is good".

## 5. Semi-structured data with VARIANT

JSON does not fit neatly into columns: fields nest, arrays repeat, and new fields appear. Snowflake's **`VARIANT`**
type stores a whole JSON document in one column while still letting you query inside it efficiently. Snowflake
extracts common paths into columnar storage behind the scenes, so queries on nested fields are fast.

```sql
CREATE TABLE raw.cartwise.payments (v VARIANT);

COPY INTO raw.cartwise.payments
FROM @stg_cartwise/payments.jsonl
FILE_FORMAT = (TYPE = JSON);

SELECT v:payment_id::STRING           AS payment_id,
       v:amount.value::NUMBER(12,2)   AS amount,
       v:method.type::STRING          AS method
FROM raw.cartwise.payments;
```

- `v:field` reads a top-level field; `v:a.b` walks into nested objects.
- `::TYPE` casts the result. Without a cast you get a `VARIANT`, which compares and sorts differently from a
  string. Always cast before joining or filtering.
- A path that does not exist returns `NULL`, not an error.

### FLATTEN for arrays

Each payment has an `attempts` array. `LATERAL FLATTEN` turns each element into its own row:

```sql
SELECT v:payment_id::STRING     AS payment_id,
       a.value:attempt::INT     AS attempt,
       a.value:result::STRING   AS result
FROM raw.cartwise.payments,
     LATERAL FLATTEN(input => v:attempts) a
WHERE a.value:result::STRING = 'FAILED';
```

`FLATTEN` returns columns such as `value` (the element), `index` (its position) and `path`. It is the SQL
equivalent of the nested loop you would write in Python.

### Schema evolution for free

From 2026-08-30, Cartwise payments gain a new field, `loyalty_points_redeemed`. With `VARIANT` nothing breaks:
older rows return `NULL` for the field and newer rows return the value. A rigid table would have failed the load
or silently dropped the field. This is the main reason raw JSON usually lands in `VARIANT` and is typed into
columns later, in staging models.

## 6. Making the load rerunnable

Save every statement in `load_raw.sql` and make it safe to run twice: `CREATE ... IF NOT EXISTS` or
`CREATE OR REPLACE` for objects, and `COPY` (which skips loaded files) for data. Then compare row counts with
your week 1 profiling report. Expected counts: stores 60, products 1,500, customers 20,000, orders 100,000,
order_items 249,850 and payments 100,000.

## Common mistakes

- Using `FORCE = TRUE` to "fix" a load and doubling the table.
- Treating a successful load as proof of good data.
- Comparing `VARIANT` values without casting, so `'123'` and `123` disagree.
- One enormous file instead of several medium ones.
- Choosing `ON_ERROR = CONTINUE` everywhere and never checking how many rows were skipped.
- Not saving the load statements, so the load cannot be repeated.

## Check your understanding

1. You run the same `COPY INTO` twice. What does the second run load, and why?
2. Why did negative product prices load without errors?
3. When would you choose `ABORT_STATEMENT` over `CONTINUE`?
4. What does `LATERAL FLATTEN` produce for a payment with three attempts?
5. Why is `VARIANT` a good landing type for evolving JSON?

<details><summary>Answers</summary>

1. Nothing: load metadata remembers each file for 64 days.
2. They are valid numbers; the rule "price must be positive" is a business rule, checked later.
3. When partial data is worse than none, such as financial feeds.
4. Three rows, one per attempt.
5. New fields are stored automatically and missing ones read as `NULL`, so loads do not break.

</details>

## Interview questions

- Walk me through loading files from cloud storage into Snowflake.
- How do you handle bad records during a load?
- How would you store and query nested JSON in Snowflake?

## Go deeper

- Snowflake documentation: [overview of data loading](https://docs.snowflake.com/en/user-guide/data-load-overview),
  [COPY INTO table](https://docs.snowflake.com/en/sql-reference/sql/copy-into-table),
  [querying semi-structured data](https://docs.snowflake.com/en/user-guide/querying-semistructured),
  [FLATTEN](https://docs.snowflake.com/en/sql-reference/functions/flatten),
  [data loading considerations](https://docs.snowflake.com/en/user-guide/data-load-considerations)
- [Modern data engineering with Snowflake](https://github.com/Snowflake-Labs/modern-data-engineering-snowflake),
  Snowflake Labs' course repository
