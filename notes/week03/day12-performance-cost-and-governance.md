# Day 12 concept notes: Performance, cost and governance

*Week 3 · Snowflake advanced and dbt* · Reading time about 13 minutes ·
[Slides](../../slides/week03/day12-performance-cost-and-governance.pdf) · [Lab](../../labs/day12/README.md)

A platform that is slow gets bypassed; one that is expensive gets cut; one that leaks personal data ends careers.
Today covers all three in Snowflake: reading a query profile to find what is slow, choosing warehouse settings to
control cost, and using masking and row access policies so each role sees only what it should.

## 1. Measure before you tune

Performance work starts with evidence, not guesses. Every query in Snowflake has a **query profile** (open it
from Query History in Snowsight) showing the plan as a tree of operators, the time spent in each, and
statistics. Three numbers answer most questions:

**Partitions scanned versus partitions total.** If a query filtered on one month reads nearly every
micro-partition of the table, the filter is not pruning (day 8). Common causes: a function wrapped around the
filtered column that prevents pruning, a filter on a column whose values are scattered across micro-partitions,
or no filter at all.

**Bytes spilled to local or remote storage.** When an operation such as a big sort, join or aggregation does not
fit in the warehouse's memory, Snowflake writes intermediate data to local disk and then to remote storage, each
much slower than memory. Spilling is the clearest sign a warehouse is too small for that query.

**Rows in versus rows out of a join.** If a join produces far more rows than either input, the join key is wrong
or not unique and rows are multiplying (an "exploding join"). Making the warehouse bigger only makes the wrong
answer arrive faster.

Before timing anything, run `ALTER SESSION SET USE_CACHED_RESULT = FALSE`, or the second run of a query comes
straight from the result cache and tells you nothing.

## 2. The three caches

| Cache | Where | What it saves | Lost when |
| --- | --- | --- | --- |
| Result cache | Cloud services | The full result of a query, for 24 hours | The underlying data changes |
| Warehouse (local disk) cache | The running warehouse | Micro-partitions already read | The warehouse suspends |
| Metadata | Cloud services | `COUNT(*)`, `MIN`, `MAX` and similar from statistics | Never; always current |

The result cache is free performance: an identical query on unchanged data returns in milliseconds and uses no
warehouse at all. Dashboards benefit automatically, provided their SQL text is identical each time. The warehouse
cache is why a warehouse that suspends after 60 seconds can be slower for bursty interactive work than one that
waits a few minutes; it is a trade-off between credits and speed, not a rule.

## 3. Clustering

Pruning works when rows with similar values sit together. Data loaded in time order clusters naturally by time.
When a very large table is filtered mostly on a different column, or loading order scatters the values, you can
define a **clustering key**:

```sql
ALTER TABLE raw.cartwise.orders_5x CLUSTER BY (TO_DATE(order_ts));
SELECT SYSTEM$CLUSTERING_INFORMATION('raw.cartwise.orders_5x', '(TO_DATE(order_ts))');
```

Snowflake's **automatic clustering** then reorganises micro-partitions in the background, and that costs credits.
Clustering pays off only for large tables (typically many terabytes or at least thousands of micro-partitions)
that are queried by range filters far more often than they are changed. `SYSTEM$CLUSTERING_INFORMATION` reports
the **average depth**: how many micro-partitions overlap for a given value. Lower is better. On the course's
500,000-row table clustering makes little difference; the exercise is about reading the output, not proving speed.

Other tools in the same family are the **search optimization service** for selective point lookups and
**materialized views** for repeated aggregations. All three cost credits to maintain, so justify each with a
measured problem.

## 4. Sizing warehouses for cost

| Symptom | Fix |
| --- | --- |
| One heavy query is slow and spills | Scale **up**: a larger size |
| Many users queue at peak times | Scale **out**: a multi-cluster warehouse |
| Warehouse idle most of the hour | Shorter `AUTO_SUSPEND` |
| The same dashboard query runs all day | Let the result cache serve it; keep the SQL identical |
| Unclear which team spends what | Separate warehouses per workload, plus query tags |

Scaling up roughly halves run time per size for queries that parallelise well, at double the rate, so a
well-parallelised heavy query costs about the same and finishes sooner. Queries that do not parallelise (small
lookups) just cost more. Multi-cluster warehouses add clusters only while queries are queuing and remove them
afterwards, controlled by minimum and maximum cluster counts and a scaling policy.

Cost visibility matters as much as tuning. `SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY` and
`QUERY_HISTORY` show credits by warehouse and query, and setting `QUERY_TAG` in sessions (dbt can do this) lets
you attribute spend to pipelines.

## 5. Governance: protect the data, not just the tables

Role grants (day 8) control which **tables** a role can read. Real requirements are finer: analysts may read the
customer table but not see email addresses; a store manager may read orders but only for their own store.
Copying tables into "safe" versions for each audience multiplies data and drift. Snowflake's policies solve it on
the original table, at query time. Both need Enterprise edition.

### Masking policies: hide column values

```sql
CREATE MASKING POLICY pii_email AS (val STRING) RETURNS STRING ->
  CASE WHEN IS_ROLE_IN_SESSION('TRANSFORMER') THEN val
       ELSE REGEXP_REPLACE(val, '.+@', '*****@')
  END;

ALTER TABLE raw.cartwise.customers_current
  MODIFY COLUMN email SET MASKING POLICY pii_email;
```

The stored data is unchanged. When a query reads the column, Snowflake applies the policy for the querying
session: the transformer sees real emails, the reporter sees `*****@mail.example`. One policy can be attached to
many columns, and it follows the column into views. `IS_ROLE_IN_SESSION` respects role hierarchy and secondary
roles, which makes it more robust than comparing `CURRENT_ROLE()` to a name.

Masking can return a partial value (last four digits), a hash (so analysts can still join or count distinct
without seeing the value) or `NULL`.

### Row access policies: hide rows

```sql
CREATE TABLE gov.policies.store_access (role_name STRING, store_id STRING);

CREATE ROW ACCESS POLICY rap_store AS (sid STRING) RETURNS BOOLEAN ->
  IS_ROLE_IN_SESSION('TRANSFORMER')
  OR EXISTS (SELECT 1 FROM gov.policies.store_access a
             WHERE a.role_name = CURRENT_ROLE() AND a.store_id = sid);

ALTER TABLE raw.cartwise.orders ADD ROW ACCESS POLICY rap_store ON (store_id);
```

The policy is a filter Snowflake adds to every query on the table. A **mapping table** says which role sees which
stores, so giving the Pune managers access to Pune's six stores is an `INSERT`, not a code change. Keep policies
and mapping tables in their own governance schema, owned by a role that analysts cannot change.

### Tags and classification

**Object tags** label columns and tables (`pii = 'email'`, `cost_centre = 'marketing'`). They make audits
possible ("show every column tagged as PII and its policy") and can drive **tag-based masking**, where a policy is
attached to a tag instead of to each column, so new PII columns are protected as soon as they are tagged.
Snowflake can also suggest classifications automatically. Together these features sit under the Snowflake
Horizon governance umbrella.

## 6. Governance is a design, not a feature

The features are simple; the design is the work. Decide who may see what, express it as roles, mapping tables
and policies, keep them in version control (the course keeps them in `snowflake/V1.1.1__governance_policies.sql`),
and **test them** by querying as each role and checking that the wrong answer is refused. Remember that clones
of production carry the same sensitive data and need the same policies.

## Common mistakes

- Timing queries with the result cache on.
- Scaling up to fix an exploding join.
- Adding clustering keys to small tables and paying for automatic clustering that does nothing.
- One warehouse for everything, so nobody knows which workload costs what.
- Masking with `CURRENT_ROLE() = 'X'`, which ignores role hierarchy.
- Creating "safe copies" of tables for each audience instead of policies.
- Never testing a policy as the restricted role.

## Check your understanding

1. A query reads 980 of 1,000 micro-partitions for one week of data. What does that tell you?
2. A query spills gigabytes to remote storage. What is the first fix to try?
3. Why can suspending a warehouse too eagerly slow interactive work?
4. How does a masking policy differ from a secure view that hides a column?
5. How do you give a new store manager access to one more store under `rap_store`?

<details><summary>Answers</summary>

1. The filter is not pruning; check for functions on the column or poor clustering.
2. A larger warehouse, after checking the join is not exploding.
3. It empties the local disk cache, so the next queries read from remote storage again.
4. The policy protects the column on the table itself, for every query and view, decided per role at run time.
5. Insert a row into the mapping table for their role and store.

</details>

## Interview questions

- How do you troubleshoot a slow Snowflake query?
- When would you use a clustering key, and how do you know it is working?
- How would you restrict access to PII and to rows by region in Snowflake?

## Go deeper

- Snowflake documentation: [analyzing queries with Query Profile](https://docs.snowflake.com/en/user-guide/ui-query-profile),
  [clustering keys](https://docs.snowflake.com/en/user-guide/tables-clustering-keys),
  [multi-cluster warehouses](https://docs.snowflake.com/en/user-guide/warehouses-multicluster),
  [column-level security](https://docs.snowflake.com/en/user-guide/security-column-intro),
  [row access policies](https://docs.snowflake.com/en/user-guide/security-row-intro),
  [object tagging](https://docs.snowflake.com/en/user-guide/object-tagging)
- [Snowflake: exploring execution times and cost](https://docs.snowflake.com/en/user-guide/cost-exploring-compute)
