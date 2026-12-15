# Day 46: Fabric foundations and OneLake

*Week 10 · Microsoft Fabric · Day 46* · [Slides (PDF)](../../slides/week10/day46-fabric-foundations-and-onelake.pdf) · [Concept notes](../../notes/week10/day46-fabric-foundations-and-onelake.md)

Meet Microsoft Fabric and point it at the lake you already built, without copying a single file.

## Objectives

- Explain Fabric’s SaaS model and capacity units
- Name the main Fabric items and when to use each
- Describe OneLake and shortcuts
- Start a trial and create a lakehouse
- Query existing ADLS data through shortcuts

## Lab: Cartwise lakehouse on shortcuts

Time: about 2 hours.

1. Start the Fabric trial with your work or school account
2. Create workspace ws-cartwise-dev on the trial capacity
3. Create lakehouse lh_cartwise
4. Add shortcuts to silver orders, customers, order_items and stores
5. Query them in the SQL analytics endpoint and in a notebook
6. Compare counts with Databricks and write down what Fabric needed that Azure did not

### Done when

- [ ] Workspace on trial capacity
- [ ] Four shortcut tables
- [ ] Counts match Databricks

## Checkpoint: Expected counts through shortcuts

| Table | Rows |
| --- | --- |
| orders | 100,000 |
| order_items | 249,850 |
| customers | 20,738 (day 22 MERGE result) |
| stores | 60 |

## Reference: today's demo (Shortcut to ADLS and query it)

```
Workspace  ws-cartwise-dev  (Trial capacity)
  Lakehouse  lh_cartwise
    Tables/orders     (shortcut -> ADLS silver/orders)     100,000 rows
    Tables/customers  (shortcut -> ADLS silver/customers)   20,738 rows
SQL endpoint:  SELECT COUNT(*) FROM orders;   -- 100000
```

## Code in this repo

- [`fabric/`](../../fabric/)

Previous: [Day 45](../day45/README.md) · Next: [Day 47](../day47/README.md)
