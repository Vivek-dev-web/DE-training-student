# Day 15: dbt intermediate

*Week 3 · Snowflake advanced and dbt · Day 15* · [Slides (PDF)](../../slides/week03/day15-dbt-intermediate.pdf) · [Concept notes](../../notes/week03/day15-dbt-intermediate.md)

Build the Cartwise marts: an incremental sales fact, an SCD2 customer dimension and a documented lineage graph.

## Objectives

- Build incremental models safely
- Track history with snapshots
- Write a Jinja macro and use a package
- Generate and publish dbt docs
- Pass graded lab 2

## Lab: Graded lab 2: the marts layer

Time: about 2 hours.

1. Build fct_sales as an incremental model
2. Build dim_customer from snap_customers (current and historical rows)
3. Build dim_product, dim_store and dim_date with dbt_utils
4. Add a holidays seed and a money macro
5. Describe every model; add an exposure for the sales dashboard
6. dbt build passes or every failure is documented as a known issue

### Done when

- [ ] dbt build is clean
- [ ] Lineage graph shows sources to marts
- [ ] Docs site generated

## Checkpoint: Graded lab 2 rubric

| Criterion | Points |
| --- | --- |
| fct_sales grain and incremental logic correct | 25 |
| SCD2 customer dimension from a snapshot | 20 |
| Tests on every key; known issues documented | 20 |
| Date dimension, seed and macro used | 15 |
| Descriptions, exposure and docs site | 20 |

Total 100.

## Reference: today's demo (Incremental run on a new day)

```
$ dbt build --select fct_sales            # first run: full build
... OK created incremental model fct_sales  (232,544 rows)
# load one more day of orders into RAW, then:
$ dbt build --select fct_sales
... OK merged incremental model fct_sales   (only the new rows)
```

## Code in this repo

- [`dbt_cartwise/`](../../dbt_cartwise/)

## Quiz

Quiz 3 runs at the end of today: [`quizzes/quiz03.md`](../../quizzes/quiz03.md).

Previous: [Day 14](../day14/README.md) · Next: [Day 16](../day16/README.md)
