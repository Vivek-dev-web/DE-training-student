# Day 12: Performance, cost and governance

*Week 3 · Snowflake advanced and dbt · Day 12* · [Slides (PDF)](../../slides/week03/day12-performance-cost-and-governance.pdf) · [Concept notes](../../notes/week03/day12-performance-cost-and-governance.md)

Make Snowflake fast, cheap and safe: read the query profile, size warehouses, then mask and filter sensitive data.

## Objectives

- Read a query profile and find the expensive step
- Explain pruning, clustering and the three caches
- Choose warehouse size and multi-cluster settings
- Mask columns by role
- Filter rows by role

## Lab: Tune, then govern

Time: about 2 hours.

1. Build orders_5x and record the sales-by-city query time at XS and S
2. Read each profile: partitions scanned, spilling, longest step
3. Turn the result cache back on and rerun: note the time
4. Mask email and phone for every role but transformer
5. Create a role for the Pune store managers and limit them to Pune stores
6. Write tuning_and_governance.md with your evidence

### Done when

- [ ] Two profiles compared
- [ ] reporter sees masked emails
- [ ] Pune role sees 6 stores only

## Checkpoint: Checkpoint

| Check | Expected |
| --- | --- |
| orders_5x rows | 500,000 |
| Rerun with result cache | Near-instant, no warehouse credits |
| Pune manager: distinct stores in orders | 6 |
| reporter: email column | *****@mail.example |

## Reference: today's demo (Tune a slow query)

```
CREATE TABLE raw.cartwise.orders_5x AS
SELECT o.* REPLACE (o.order_id || '-' || g.n AS order_id)
FROM raw.cartwise.orders o, (SELECT SEQ4() n FROM TABLE(GENERATOR(ROWCOUNT => 5))) g;

ALTER SESSION SET USE_CACHED_RESULT = FALSE;     -- so timings are honest
SELECT s.city, SUM(o.order_total) FROM raw.cartwise.orders_5x o
JOIN raw.cartwise.stores s USING (store_id)
WHERE o.order_ts >= '2026-09-01' GROUP BY 1;
```

## Code in this repo

- [`setup/snowflake_bootstrap.sql`](../../setup/snowflake_bootstrap.sql)
- [`snowflake/`](../../snowflake/)

Previous: [Day 11](../day11/README.md) · Next: [Day 13](../day13/README.md)
