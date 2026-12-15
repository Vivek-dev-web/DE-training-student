# Day 10 concept notes: Snowflake data features

*Week 2 · Foundations and Snowflake core* · Reading time about 11 minutes ·
[Slides](../../slides/week02/day10-snowflake-data-features.pdf) · [Lab](../../labs/day10/README.md)

Everyone who works with data eventually runs an `UPDATE` without a `WHERE`, drops the wrong table or needs a copy
of production to test against. Today's features make Snowflake forgiving about all three: Time Travel, `UNDROP`,
zero-copy cloning and secure views. They all rest on one idea from day 8: Snowflake never modifies a
micro-partition in place.

## 1. Immutable storage is the trick

When you update or delete rows, Snowflake writes **new** micro-partitions containing the changed data and marks
the old ones as no longer current. The old ones are not deleted straight away; they are kept for a retention
period. A table at any moment is simply "the set of micro-partitions that were current at that moment". That is
why Snowflake can show you a table as it was ten minutes ago, bring back a dropped table, or create a copy without
copying anything.

## 2. Time Travel: query the past

**Time Travel** lets you read a table as it was at an earlier point:

```sql
SELECT COUNT(*) FROM raw.cartwise.orders AT (OFFSET => -60*10);          -- 10 minutes ago
SELECT COUNT(*) FROM raw.cartwise.orders AT (TIMESTAMP => '2026-12-14 10:00'::TIMESTAMP_LTZ);
SELECT * FROM raw.cartwise.orders BEFORE (STATEMENT => '<query_id>');    -- just before a statement ran
```

- `AT` includes changes made at that point; `BEFORE` stops just before. `BEFORE (STATEMENT => …)` is the precise
  tool for undoing one bad statement, because query IDs are exact while times are approximate.
- The **retention period** sets how far back you can go. The default is 1 day; Enterprise edition allows up to
  90 days for permanent tables, set per table, schema or database with `DATA_RETENTION_TIME_IN_DAYS`.
- Time Travel costs storage only for changed data. A table that is never modified costs nothing extra; a table
  that is rewritten every hour keeps a copy of every rewrite for the whole retention period. Set short retention
  on staging tables that churn and longer retention on tables people depend on.

Uses beyond recovery: comparing today's numbers with yesterday's to explain a change, or re-running a report "as
of" month end.

## 3. UNDROP and repairing bad changes

A dropped table, schema or database stays recoverable for its retention period:

```sql
DROP TABLE raw.cartwise.stores;
UNDROP TABLE raw.cartwise.stores;
```

A damaged table needs one more step. The classic accident:

```sql
UPDATE raw.cartwise.orders SET order_total = 0;     -- no WHERE clause
SELECT LAST_QUERY_ID();                              -- note the ID of the bad statement
```

Repair it by cloning the table as it was before the statement, then swapping the two:

```sql
CREATE TABLE raw.cartwise.orders_restored CLONE raw.cartwise.orders
  BEFORE (STATEMENT => '<bad_update_query_id>');

ALTER TABLE raw.cartwise.orders SWAP WITH raw.cartwise.orders_restored;
SELECT SUM(order_total) FROM raw.cartwise.orders;   -- 55,098,957.40
```

`SWAP WITH` exchanges the two tables' names in one metadata operation, so readers never see a half-fixed table,
and grants stay with the name. The damaged version is now called `orders_restored`; keep it until you have
checked the fix, then drop it.

The skill that matters is calm and order: find the exact statement, restore from just before it, verify with a
known number, then tidy up. A written **recovery runbook** (today's lab) turns a stressful moment into a checklist.

## 4. Fail-safe: the last line of defence

After Time Travel expires, permanent tables have a further **7-day Fail-safe** period. Fail-safe is not something
you can query; only Snowflake support can recover data from it, on a best-effort basis, and it is meant for
disasters, not mistakes. It also costs storage.

**Transient** and **temporary** tables have no Fail-safe and at most one day of Time Travel. They are cheaper and
right for data you can rebuild, such as staging tables reloaded every day. dbt can create models as transient
tables for exactly this reason. Do not put the only copy of anything important in a transient table.

| Protection | Who controls it | How long |
| --- | --- | --- |
| Time Travel | You: query, clone, undrop | 0 to 90 days (edition and table type) |
| Fail-safe | Snowflake support only | 7 days after Time Travel, permanent tables only |

Neither replaces a backup strategy for regulated data, but together they cover most real accidents.

## 5. Zero-copy cloning

`CLONE` creates a new table, schema or database that points to the same micro-partitions as the original. No data
is copied, so cloning a whole database takes seconds and costs nothing at first. When either side changes, only
the changed micro-partitions are stored separately.

```sql
CREATE DATABASE raw_dev CLONE raw;

DELETE FROM raw_dev.cartwise.orders WHERE order_status = 'Cancelled';

SELECT COUNT(*) FROM raw.cartwise.orders;       -- 100,000: production untouched
SELECT COUNT(*) FROM raw_dev.cartwise.orders;   -- 96,057
```

Clones change how teams work:

- **Development against real data**: every developer can have a full-size copy of production without paying for
  duplicate storage.
- **Testing in CI**: a pipeline clones production, runs the new dbt models against the clone, checks the results
  and drops it (week 8).
- **Safe experiments**: try a risky migration on a clone first.

Two details to know. Clones do not inherit the source's grants on the cloned object itself (child objects keep
theirs), so grant access explicitly. And a cloned database containing sensitive data is just as sensitive as
production, so masking policies (day 12) matter for clones too.

## 6. Secure views

A **view** is a saved query. A **secure view** additionally hides its definition from users who only have
`SELECT` on it, and stops the optimiser from using tricks that could reveal rows the view filters out. Use secure
views when the view itself is a security boundary: exposing only some columns or rows to another team, or
sharing data with another account.

```sql
CREATE SECURE VIEW analytics.public.v_store_sales AS
SELECT s.city, o.channel,
       DATE_TRUNC('day', o.order_ts) AS order_day,
       SUM(o.order_total) AS sales
FROM raw.cartwise.orders o
JOIN raw.cartwise.stores s USING (store_id)
WHERE o.order_status = 'Completed'
GROUP BY 1, 2, 3;

GRANT SELECT ON VIEW analytics.public.v_store_sales TO ROLE reporter;
```

The reporter can query sales by city and channel without any access to the raw tables or customer details.
Completed revenue through this view is 51,314,271.81 INR, and the busiest day is 15 August, the planted sale.
Secure views can be a little slower because some optimisations are disabled, so use ordinary views where security
is not the point. Next week, masking and row access policies give finer control on the tables themselves.

## Common mistakes

- Restoring by timestamp instead of statement ID, and losing good changes made in between.
- Long Time Travel retention on tables that are rewritten constantly, then a surprise storage bill.
- Keeping important data in transient tables.
- Forgetting that clones need their own grants.
- Treating clones of production as harmless test data.
- Using secure views everywhere and wondering why dashboards slowed down.

## Check your understanding

1. Why can Snowflake show a table as it was an hour ago?
2. Why restore with `BEFORE (STATEMENT => …)` rather than `AT (TIMESTAMP => …)`?
3. What does `SWAP WITH` give you that dropping and renaming does not?
4. When does a clone start to cost storage?
5. What is the difference between Time Travel and Fail-safe?

<details><summary>Answers</summary>

1. Changes write new micro-partitions; the old ones are kept for the retention period.
2. A statement ID is exact; a timestamp may include or miss other changes made around the same time.
3. An atomic exchange, so readers never see a missing or half-fixed table, and grants stay with the name.
4. Only when either side changes data; then only the changed micro-partitions are stored.
5. You control Time Travel and can query it; Fail-safe is recoverable only by Snowflake support.

</details>

## Interview questions

- Someone ran an `UPDATE` without a `WHERE` on a production table. How do you recover?
- How would you give every developer a full copy of production data cheaply?
- When would you use transient tables?

## Go deeper

- Snowflake documentation: [understanding and using Time Travel](https://docs.snowflake.com/en/user-guide/data-time-travel),
  [Fail-safe](https://docs.snowflake.com/en/user-guide/data-failsafe),
  [cloning considerations](https://docs.snowflake.com/en/user-guide/object-clone),
  [working with secure views](https://docs.snowflake.com/en/user-guide/views-secure)
- [Snowflake Northstar data engineering guide](https://github.com/Snowflake-Labs/sfguide-snowflake-northstar-data-engineering),
  a Snowflake Labs hands-on guide
