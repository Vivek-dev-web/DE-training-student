# Day 25: Databricks SQL and dbt on Databricks

*Week 5 · Azure Databricks · Day 25* · [Slides (PDF)](../../slides/week05/day25-databricks-sql-and-dbt-on-databricks.pdf) · [Concept notes](../../notes/week05/day25-databricks-sql-and-dbt-on-databricks.md)

Run the week 3 dbt project on Databricks, build a dashboard, and govern it with Unity Catalog.

## Objectives

- Point dbt at a Databricks SQL warehouse
- List the SQL changes between Snowflake and Databricks
- Build an AI/BI dashboard
- Apply grants, row filters and column masks
- Find cost in system tables

## Lab: Graded lab 4

Time: about 2 hours.

1. Run the dbt project on Databricks and fix every dialect issue with dispatch macros
2. Compare fct_sales totals on Snowflake and Databricks
3. Build an AI/BI dashboard: daily sales, sales by city, top products
4. Mask customer email and add a Pune row filter
5. Schedule the day 24 pipeline and dbt as one Lakeflow job
6. Query system tables for this week’s DBU use

### Done when

- [ ] dbt builds on both targets
- [ ] Totals match between platforms
- [ ] Job loads a new day end to end

## Checkpoint: Graded lab 4 rubric

| Criterion | Points |
| --- | --- |
| Job loads a new day end to end on schedule | 30 |
| Expectations report rejected rows | 20 |
| dbt runs on both platforms with matching totals | 25 |
| Masks and row filters work | 15 |
| Cost query and short write-up | 10 |

Total 100.

## Reference: today's demo (Same dbt project, new target)

```
$ dbt build --target databricks
...
Done. PASS=… WARN=… ERROR=…
$ dbt build --target snowflake
...
# compare fct_sales row counts and totals on both platforms
```

## Code in this repo

- [`dbt_cartwise/`](../../dbt_cartwise/)
- [`databricks/`](../../databricks/)

## Quiz

Quiz 5 runs at the end of today: [`quizzes/quiz05.md`](../../quizzes/quiz05.md).

Previous: [Day 24](../day24/README.md) · Next: [Day 26](../day26/README.md)
