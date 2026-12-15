# Day 16: Spark architecture

*Week 4 · PySpark · Day 16* · [Slides (PDF)](../../slides/week04/day16-spark-architecture.pdf) · [Concept notes](../../notes/week04/day16-spark-architecture.md)

How Spark spreads work across a cluster, and how to watch it happen in the Spark UI, on your own laptop.

## Objectives

- Install and start PySpark locally
- Explain driver, executors, partitions and tasks
- Tell transformations from actions
- Read jobs, stages and tasks in the Spark UI

## Lab: Local Spark and 90 days of orders

Time: about 2 hours.

1. Install Java 17 and PySpark in your .venv
2. Start a session with 8 shuffle partitions
3. Read all orders and count them
4. Count completed orders by channel and look at the plan with explain()
5. Find the shuffle in the Spark UI and screenshot jobs, stages and SQL tabs
6. Annotate the screenshots: which stage is narrow, which is wide

### Done when

- [ ] Session starts with no errors
- [ ] Counts match the checkpoint
- [ ] Annotated screenshots committed

## Checkpoint: Expected counts

| Measure | Value |
| --- | --- |
| All orders | 100,000 |
| Completed | 93,053 |
| Cancelled | 3,943 |
| Returned | 3,004 |

## Reference: today's demo (Trace one action in the Spark UI)

```
orders.count()                         # job 0: read files
by_channel.show()                      # job 1: 2 stages, split by the shuffle

# open http://localhost:4040
#   Jobs   -> job 1 -> 2 stages
#   Stages -> stage 1: 90 tasks (one per file), stage 2: 8 tasks (shuffle partitions)
#   SQL    -> the physical plan with Exchange = shuffle
```

## Code in this repo

- [`python/cartwise_transforms/`](../../python/cartwise_transforms/)

Previous: [Day 15](../day15/README.md) · Next: [Day 17](../day17/README.md)
