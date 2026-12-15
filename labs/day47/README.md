# Day 47: Lakehouse engineering with Spark

*Week 10 · Microsoft Fabric · Day 47* · [Slides (PDF)](../../slides/week10/day47-lakehouse-engineering-with-spark.pdf) · [Concept notes](../../notes/week10/day47-lakehouse-engineering-with-spark.md)

Run your week 4 PySpark library in Fabric and build silver and gold tables in OneLake.

## Objectives

- Run PySpark in Fabric notebooks
- Install your wheel in a Fabric environment
- Write Delta tables with V-Order
- Maintain tables
- Use the SQL analytics endpoint

## Lab: Gold tables built by the same library

Time: about 2 hours.

1. Create environment env_cartwise with your wheel and publish it
2. Create nb_build_gold attached to the environment and lakehouse
3. Build silver sales lines and fct_sales from the shortcut tables
4. Build dim_customer and dim_product as Delta tables
5. Run OPTIMIZE and read DESCRIBE HISTORY
6. Query fct_sales from the SQL analytics endpoint

### Done when

- [ ] fct_sales matches Databricks and Snowflake
- [ ] Environment reused by every notebook
- [ ] Tables visible in the SQL endpoint

## Checkpoint: Expected values

| Check | Value |
| --- | --- |
| fct_sales rows (Completed) | 232,544 |
| fct_sales revenue | 51,314,271.81 INR |
| Distinct orders in fct_sales | 93,053 |

## Reference: today's demo (Install the wheel and rebuild gold)

```
env_cartwise published  (custom library: cartwise_transforms 0.1.0)
nb_build_gold attached to env_cartwise and lh_cartwise
  build silver_sales ...   249,850 lines
  build fct_sales ...      232,544 completed lines
  OPTIMIZE fct_sales       numFilesRemoved …  numFilesAdded …
```

## Code in this repo

- [`fabric/`](../../fabric/)

Previous: [Day 46](../day46/README.md) · Next: [Day 48](../day48/README.md)
