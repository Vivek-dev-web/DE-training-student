# Day 48: Data Factory in Fabric

*Week 10 · Microsoft Fabric · Day 48* · [Slides (PDF)](../../slides/week10/day48-data-factory-in-fabric.pdf) · [Concept notes](../../notes/week10/day48-data-factory-in-fabric.md)

Rebuild your ADF ingestion in Fabric, mirror a database without pipelines, and clean data with Dataflow Gen2.

## Objectives

- Compare Fabric pipelines with ADF
- Use copy jobs for simple loads
- Mirror Azure SQL and Snowflake into OneLake
- Transform with Dataflow Gen2
- Rebuild the metadata-driven pattern

## Lab: Ingestion running in Fabric

Time: about 2 hours.

1. Mirror dbo.orders from Azure SQL into Fabric
2. Create a copy job loading stores and products into the lakehouse
3. Rebuild pl_master and pl_load_one as Fabric pipelines
4. Clean the supplier JSON with a Dataflow Gen2 into a lakehouse table
5. Run everything and compare row counts with ADF on day 28
6. Write ADF vs Fabric notes: what moved easily, what didn’t

### Done when

- [ ] Mirrored orders up to date
- [ ] Fabric pipeline loads all sources
- [ ] Comparison notes committed

## Checkpoint: Expected

| Item | Rows |
| --- | --- |
| Mirrored orders | 100,000 (plus your updates) |
| Copy job: stores / products | 60 / 1,500 |
| Dataflow Gen2: suppliers | 80 |

## Reference: today's demo (Mirror Azure SQL orders)

```
New item > Mirrored Azure SQL Database
  Connection : sql-cartwise-<you> / cartwise   (system-assigned managed identity enabled on the server)
  Tables     : dbo.orders
Status: Running   Rows replicated: 100,000
UPDATE TOP (10) dbo.orders SET order_status = 'Returned', updated_at = SYSUTCDATETIME() ...
-- a few moments later the mirrored table shows the change
```

## Code in this repo

- [`fabric/`](../../fabric/)

Previous: [Day 47](../day47/README.md) · Next: [Day 49](../day49/README.md)
