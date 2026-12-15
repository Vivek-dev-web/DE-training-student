# Day 42: Orchestration and open formats

*Week 9 · Comparative study and capstone · Day 42* · [Slides (PDF)](../../slides/week09/day42-orchestration-and-open-formats.pdf) · [Concept notes](../../notes/week09/day42-orchestration-and-open-formats.md)

Which tool should orchestrate, and can two platforms share one copy of the data? A hands-on look at both questions.

## Objectives

- Compare orchestrators on the same job
- Explain Delta, Iceberg and UniForm
- Share a Unity Catalog Iceberg table with Snowflake
- Choose an orchestrator for a given team

## Lab: Interoperability demo and orchestration matrix

Time: about 2 hours.

1. Create a managed Iceberg table from gold.daily_sales in Databricks
2. Set up the service principal and grants Unity Catalog needs for external access
3. Create the catalog integration and catalog-linked database in Snowflake
4. Query the table from Snowflake and compare totals with Databricks
5. Rebuild one ADF pipeline as a Lakeflow job and compare effort
6. Fill in the orchestration decision matrix for three team profiles

### Done when

- [ ] Snowflake query returns Databricks data
- [ ] Totals match
- [ ] Decision matrix committed

## Checkpoint: Decision matrix to complete

| Team | Orchestrator | Why |
| --- | --- | --- |
| SQL analysts on Snowflake only | … | … |
| Python engineers on Databricks | … | … |
| Many SaaS and on-premises sources | … | … |

There is no single right answer; the reasoning is marked.

## Reference: today's demo (Snowflake reads a Databricks table)

```
-- in Snowflake
SHOW SCHEMAS IN DATABASE uc_cartwise;      -- gold
SELECT city, SUM(sales) FROM uc_cartwise.gold.daily_sales_ice GROUP BY city ORDER BY 2 DESC LIMIT 3;
-- Kochi … Hyderabad … Delhi
-- no data copied: Snowflake read the Iceberg files in ADLS
```

## Code in this repo

- [`benchmarks/`](../../benchmarks/)

Previous: [Day 41](../day41/README.md) · Next: [Day 43](../day43/README.md)
