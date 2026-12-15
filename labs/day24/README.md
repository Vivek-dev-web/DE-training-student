# Day 24: Lakeflow pipelines and jobs

*Week 5 · Azure Databricks · Day 24* · [Slides (PDF)](../../slides/week05/day24-lakeflow-pipelines-and-jobs.pdf) · [Concept notes](../../notes/week05/day24-lakeflow-pipelines-and-jobs.md)

Declare the whole bronze-to-gold flow as a Lakeflow pipeline with data-quality expectations, then schedule it as a job.

## Objectives

- Declare streaming tables and materialized views
- Enforce data quality with expectations
- Apply CDC with AUTO CDC
- Orchestrate tasks with Lakeflow Jobs

## Lab: Scheduled medallion pipeline

Time: about 2 hours.

1. Create a pipeline with bronze, silver and gold for orders
2. Add expectations: known customer, positive total, valid channel
3. Add dim_customer with AUTO CDC as SCD type 2
4. Run it and read the data-quality metrics
5. Create a job: pipeline task, then a notebook that writes a run summary
6. Schedule it daily and add an email notification on failure

### Done when

- [ ] Graph shows bronze → silver → gold
- [ ] Expectations report failed rows
- [ ] Job runs on schedule

## Checkpoint: What the expectations should report

| Expectation | Rows flagged |
| --- | --- |
| known_customer (customer in customers) | 280 if you check against silver.customers |
| positive_total | 0: no negative order totals in the data |
| dim_customer current rows (base customers fed in as first inserts) | 20,777 |

Why more than day 22’s 20,738? AUTO CDC orders changes across all files, and treats an update after a delete as an upsert, so some deleted customers come back.

## Reference: today's demo (Pipeline graph with quarantined orders)

```
Pipeline: cartwise_medallion        mode: triggered
bronze_orders ──> silver_orders ──> gold_daily_sales
bronze_customers_cdc ──> dim_customer (SCD2)

Data quality, silver_orders:
  known_customer   passed / failed shown in the pipeline UI
  positive_total   dropped rows counted
```

## Code in this repo

- [`databricks/pipelines/`](../../databricks/pipelines/)
- [`databricks/resources/medallion.yml`](../../databricks/resources/medallion.yml)

Previous: [Day 23](../day23/README.md) · Next: [Day 25](../day25/README.md)
