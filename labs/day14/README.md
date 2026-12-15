# Day 14: dbt fundamentals

*Week 3 · Snowflake advanced and dbt · Day 14* · [Slides (PDF)](../../slides/week03/day14-dbt-fundamentals.pdf) · [Concept notes](../../notes/week03/day14-dbt-fundamentals.md)

Start the Cartwise dbt project: sources, staging models and tests that catch the planted data problems.

## Objectives

- Install dbt Core and connect it to Snowflake
- Declare sources and build staging models
- Use ref and source to build a lineage graph
- Choose a materialization
- Add generic tests and read failures

## Lab: Staging layer with tests

Time: about 2 hours.

1. Create the project and connect it with dbt debug
2. Declare all five raw tables as sources, with freshness on orders
3. Write stg_customers, stg_products, stg_stores, stg_orders and stg_order_items
4. Add unique and not_null on every key, relationships from orders to customers
5. Add accepted_values on channel and order_status
6. Run dbt build and record each failure as a fix or a known issue

### Done when

- [ ] Five staging models build
- [ ] Every key is tested
- [ ] Failures match the planted issues

## Checkpoint: Failures you should see

| Test | Bad rows |
| --- | --- |
| unique: stg_customers.email | 400 duplicated emails |
| relationships: stg_orders.customer_id | 280 |
| not_null: stg_products.category | 15 |
| not_null: stg_customers.city | 600 |

Set the email and city tests to warn: they are known issues the marts handle.

## Reference: today's demo (dbt init to first green build)

```
$ dbt debug
All checks passed!
$ dbt build --select staging
...
Completed with 2 warnings:
  WARN unique_stg_customers_email ........ Got 400 results
  ...
Done. PASS=14 WARN=2 ERROR=0 SKIP=0
```

## Code in this repo

- [`dbt_cartwise/`](../../dbt_cartwise/)

Previous: [Day 13](../day13/README.md) · Next: [Day 15](../day15/README.md)
