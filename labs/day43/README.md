# Day 43: Legacy migration patterns

*Week 9 · Comparative study and capstone · Day 43* · [Slides (PDF)](../../slides/week09/day43-legacy-migration-patterns.pdf) · [Concept notes](../../notes/week09/day43-legacy-migration-patterns.md)

Move a legacy ETL job to the modern stack: assess it, map its parts, rebuild it and prove the numbers match.

## Objectives

- Assess a legacy estate
- Choose lift-and-shift, re-platform or re-architect
- Map SSIS, DataStage and Informatica components to modern tools
- Reconcile old and new outputs
- Plan a cut-over

## Lab: Migrate a package and reconcile

Time: about 2 hours.

1. Read the supplied package spec in labs/day43/legacy_spec.md
2. Inventory and classify its components
3. Choose a target: ADF + Databricks, or ADF + dbt on Snowflake
4. Rebuild it and run it on the same input
5. Reconcile counts and sums by day; diff a sample
6. Write a migration note: mapping table, issues found, cut-over plan

### Done when

- [ ] Every component mapped
- [ ] Totals match the legacy output
- [ ] Migration note committed

## Checkpoint: Reconciliation targets (Completed orders)

| Measure | Expected |
| --- | --- |
| Order lines | 232,544 |
| Orders | 93,053 |
| Revenue | 51,314,271.81 INR |

Your legacy reference output must give the same figures.

## Reference: today's demo (Map one SSIS package live)

```
Package: Load_FactSales.dtsx
  Execute SQL   truncate staging              -> dbt handles: incremental model
  Data Flow     OLE DB source orders          -> source('cartwise','orders')
    Lookup      customer (no match -> error)  -> join + relationships test + quarantine
    Lookup      product                       -> join
    Derived col line_total                    -> SQL expression
    SCD         dim_customer                  -> snapshot snap_customers
  Send Mail on failure                        -> ADF failure path + Azure Function
```

## Code in this repo

- [`labs/day43/legacy_spec.md`](../../labs/day43/legacy_spec.md)

Previous: [Day 42](../day42/README.md) · Next: [Day 44](../day44/README.md)
