# Day 49: Warehouse, Real-Time Intelligence and Direct Lake

*Week 10 · Microsoft Fabric · Day 49* · [Slides (PDF)](../../slides/week10/day49-warehouse-real-time-intelligence-and-direct-lake.pdf) · [Concept notes](../../notes/week10/day49-warehouse-real-time-intelligence-and-direct-lake.md)

Serve Cartwise three ways in Fabric: a T-SQL warehouse, live clickstream in KQL, and a Direct Lake report.

## Objectives

- Build tables in a Fabric Warehouse with T-SQL
- Query across lakehouse and warehouse
- Stream events into an Eventhouse and query them with KQL
- Build a Direct Lake semantic model and report

## Lab: Warehouse, KQL dashboard and report

Time: about 2 hours.

1. Create warehouse wh_cartwise and build dim_store and fct_daily_sales with CTAS
2. Query across lakehouse and warehouse in one statement
3. Create an eventhouse and an eventstream; replay one day of clickstream
4. Write three KQL queries and pin them to a Real-Time Dashboard
5. Create a Direct Lake semantic model on the gold tables
6. Build a sales report and check its totals

### Done when

- [ ] Warehouse tables built
- [ ] Events arriving in the eventhouse
- [ ] Report totals match

## Checkpoint: Expected

| Check | Value |
| --- | --- |
| fct_daily_sales total | 51,314,271.81 INR |
| Busiest day | 2026-08-15 |
| Replayed events for 2026-09-28 | Matches that file’s valid lines |

## Reference: today's demo (Live events to a KQL query)

```
Eventstream es_clickstream
  Source      : custom endpoint (replay script sends events_2026-09-28.jsonl)
  Destination : Eventhouse eh_cartwise / table clickstream
python labs/day49/replay.py --endpoint <connection string> --speed 50x
KQL: clickstream | count     -> grows as events arrive
```

## Code in this repo

- [`fabric/`](../../fabric/)

Previous: [Day 48](../day48/README.md) · Next: [Day 50](../day50/README.md)
