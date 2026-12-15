# Day 43 concept notes: Legacy migration patterns

*Week 9 · Comparative study and capstone* · Reading time about 12 minutes ·
[Slides](../../slides/week09/day43-legacy-migration-patterns.pdf) · [Lab](../../labs/day43/README.md)

A large share of real data engineering work is not building on empty ground. It is moving years of SSIS, DataStage,
Informatica or stored-procedure ETL onto a modern platform without breaking the reports the business relies on.
Migrations fail far more often from poor assessment and weak reconciliation than from technical difficulty. Today
covers the method: assess, choose a strategy, map components, rebuild, prove the numbers match and cut over safely.

## 1. Three migration strategies

| Strategy | What moves | When it fits |
| --- | --- | --- |
| Lift and shift | Packages run as they are, on cloud infrastructure (for example SSIS on the Azure-SSIS integration runtime) | A hard deadline, such as a data centre closing; buys time |
| Re-platform | The same design on new tools (ADF plus SQL, the same staging tables and procedures) | The logic is sound and only the platform is old |
| Re-architect | A modern design: ELT, medallion layers, dbt or Spark, CI/CD | Most value and most effort; fixes design problems too |

Real programmes mix them: lift and shift the long tail of simple jobs to meet the deadline, re-architect the few
high-value or painful ones. Be honest about the cost of each. Lift and shift keeps all the old problems and adds a
cloud bill; re-architecture can stall if it tries to redesign everything at once.

## 2. Assessment before any code

**Inventory everything.** Export the job list from the tool's repository (the SSIS catalog, the DataStage project, the
Informatica repository) rather than relying on memory or documentation. For each job: sources, targets, schedule,
owner, run time, last successful run. Jobs nobody has run for a year are candidates for retirement, not migration.

**Classify complexity.** Count what makes jobs hard to move: lookups, SCD components, custom scripts and
transformations, stored procedure calls, error handling, row-by-row logic. A simple classification (simple, medium,
complex) drives estimates and sequencing.

**Map dependencies.** The real schedule often lives in a separate enterprise scheduler (Control-M, Autosys, SQL Agent),
and dependencies between jobs may be implicit: job B reads a table job A writes, with nothing linking them but timing.
Missing one of these is a classic migration failure.

**Find the undocumented logic.** Every legacy estate has it: a manual fix run each month, a hard-coded exception for one
customer, a stored procedure nobody remembers. The day 43 spec includes one on purpose: orphan-customer orders that
were redirected to reject files and re-added by hand every month. Decide explicitly how the new design handles such
cases instead of either copying the manual workaround or silently dropping the rows.

## 3. Mapping components to the modern stack

| Legacy component | Modern equivalent |
| --- | --- |
| SSIS data flow, DataStage parallel job, Informatica mapping | dbt model or PySpark job |
| Lookup | SQL join; broadcast join in Spark |
| SCD component or SCD mapping | dbt snapshot, Delta `MERGE` or AUTO CDC |
| Conditional split, router, filter | `WHERE` clauses, `CASE`, expectations |
| Error output, reject link | Quarantine table plus data tests |
| Derived column, transformer | SQL expressions or `withColumn` |
| Execute SQL task, stored procedure call | ADF Script activity, dbt model or `run-operation` |
| Control flow plus scheduler | ADF pipeline or Lakeflow job with triggers |
| Send Mail on failure | ADF failure path plus Azure Function or alert |
| Truncate-and-reload staging | Incremental model or `MERGE` |

The mapping is not one-to-one in spirit. Legacy ETL often processes rows one at a time with many small steps;
modern platforms work best with set-based transformations. A data flow with fifteen lookup components may become one
SQL model with a few joins. Re-architecting means rethinking the logic, not translating each box.

Also watch for **behaviour hidden in the tool**: how a lookup handles no match or several matches, whether text
comparisons ignore case or trailing spaces, how nulls compare, rounding rules, time zones. These defaults differ
between SSIS, DataStage, Snowflake and Spark, and they are where reconciliation differences usually come from.

## 4. Reconciliation: prove the numbers match

A migration is finished when the business trusts the new numbers, and trust comes from evidence. Reconcile at three
levels:

```sql
-- 1. Aggregates by a key dimension, run on old and new outputs and compared
SELECT order_date, COUNT(*) AS rows, SUM(line_total) AS total, SUM(quantity) AS qty
FROM fct_sales
GROUP BY order_date
ORDER BY order_date;

-- 2. Row-level differences on a sample or the whole table
SELECT * FROM new_fct_sales
EXCEPT
SELECT * FROM old_fct_sales;
```

1. **Counts and sums** of every measure by a key dimension (day, store, product). This finds missing or extra rows
   and wrong totals, and points to where they are.
2. **Row-level diffs** with `EXCEPT` (or `MINUS`) in both directions, on the full table or a sample. This finds rows
   that differ even when totals happen to match.
3. **Business checks**: the numbers the business actually looks at, such as monthly revenue per region, agreed with a
   business owner.

For the Cartwise lab, the legacy reference output gives 232,544 order lines, 93,053 orders, revenue of
51,314,271.81 INR and quantity of 422,529, per day in `labs/day43/legacy_reference_by_day.csv`. Every day must match.

When numbers differ, the cause is usually one of a few things: a different filter (status, date range), a join
multiplying or dropping rows, null or case handling, rounding, time zones, or late-arriving data. **Agree tolerances
in writing** before you start (for example, totals equal to the paisa; row counts exact), so "close enough" is not
decided under pressure.

dbt's `audit_helper` package automates comparisons between an old and a new relation, which is useful when migrating
many models.

## 5. Cut-over

Switching from old to new is a planned event, not a deployment:

- **Parallel run.** Run both systems on the same inputs for two to four cycles (days, or a month-end), reconciling
  every run.
- **Sign-off.** The business owner agrees, against the written tolerances, that the new output can replace the old.
- **Switch consumers.** Point reports and downstream jobs at the new tables, ideally one consumer at a time.
- **Fallback.** Keep the old job runnable until at least one full reporting period (often a month-end close) has
  completed cleanly on the new system.
- **Decommission.** Then switch the old job off, archive its definition and record the decision.

Communicate throughout. The people who use the reports care much more about "will my numbers change?" than about the
technology.

## 6. The migration note

The lab's deliverable is a migration note: the component mapping table, the target design, issues found (including the
orphan-customer rule), reconciliation evidence and the cut-over plan. Writing it is good practice for real projects,
where this document is what lets others review, approve and later maintain the migration.

## Common mistakes

- Starting to rebuild before the inventory and dependency map exist.
- Translating each legacy component one to one instead of redesigning set-based logic.
- Migrating jobs nobody uses.
- Copying undocumented manual workarounds, or dropping the rows they handled.
- Reconciling totals only, so offsetting row differences hide.
- No written tolerances, no parallel run, no fallback.

## Check your understanding

1. When is lift and shift the right strategy, and what does it not fix?
2. Why export the inventory from the tool's repository?
3. Why might a lookup behave differently after migration?
4. What does a row-level `EXCEPT` find that totals by day do not?
5. Why keep the old job runnable after cut-over?

<details><summary>Answers</summary>

1. Under a hard deadline; it does not fix design problems and keeps the old complexity.
2. Memory and documentation are incomplete; the repository lists what actually exists.
3. Defaults for no match, multiple matches, case, trailing spaces and nulls differ between tools.
4. Rows that differ even when totals match, because differences offset each other.
5. As a fallback until a full period, such as a month-end close, completes cleanly on the new system.

</details>

## Interview questions

- How would you plan the migration of an SSIS or Informatica estate to Azure?
- How do you prove a migrated pipeline produces the same results as the old one?
- What risks do you watch for during cut-over?

## Go deeper

- Microsoft Learn: [migrate SSIS packages to Azure (Azure-SSIS IR)](https://learn.microsoft.com/en-us/azure/data-factory/scenario-ssis-migration-overview),
  [cloud adoption framework: migrate](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migrate/)
- [dbt audit helper](https://github.com/dbt-labs/dbt-audit-helper), macros for comparing old and new relations
  (Apache-2.0)
- [dbt: migrating from stored procedures](https://docs.getdbt.com/guides/migrate-from-stored-procedures)
