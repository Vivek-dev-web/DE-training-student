# Day 35: ADF performance, cost and reuse

*Week 7 · ADF advanced features and integration · Day 35* · [Slides (PDF)](../../slides/week07/day35-adf-performance-cost-and-reuse.pdf) · [Concept notes](../../notes/week07/day35-adf-performance-cost-and-reuse.md)

Make the daily run faster and cheaper, package what you built for reuse, and see where Fabric Data Factory fits.

## Objectives

- Tune copies with DIUs, parallelism and partitions
- Size data flow clusters and TTL
- Use global parameters and templates
- Read cost per run
- Plan a path to Fabric Data Factory

## Lab: Graded lab 6

Time: about 2 hours.

1. Generate 10x data and run pl_daily; record time and consumption
2. Tune copies and data flows; record each change
3. Move environment values into global parameters
4. Save pl_load_one as a template
5. Run the master pipeline on a new day of data end to end
6. Force a failure: confirm alert and audit row

### Done when

- [ ] Before/after table of changes
- [ ] Master pipeline green on new data
- [ ] Failure alerted and audited

## Checkpoint: Graded lab 6 rubric

| Criterion | Points |
| --- | --- |
| Master pipeline runs end to end on a new day | 30 |
| Forced failure: alert plus audit row | 25 |
| Measured tuning with consumption numbers | 25 |
| Global parameters and template | 20 |

Total 100.

## Reference: today's demo (Cut a run’s cost on 10x data)

```
Before:  pl_daily  42 min   copy DIU 4 (auto)   data flow 8 cores, TTL 0
After :  pl_daily  19 min   parallel copies 8   data flow TTL 10 min, 1 cluster reused
Monitor > Pipeline run > Consumption: activity runs, DIU-hours, vCore-hours
```

## Code in this repo

- [`setup/azure_main.bicep`](../../setup/azure_main.bicep)
- [`adf/`](../../adf/)

## Quiz

Quiz 7 runs at the end of today: [`quizzes/quiz07.md`](../../quizzes/quiz07.md).

Previous: [Day 34](../day34/README.md) · Next: [Day 36](../day36/README.md)
