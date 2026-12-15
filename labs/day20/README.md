# Day 20: Structuring and testing PySpark code

*Week 4 · PySpark · Day 20* · [Slides (PDF)](../../slides/week04/day20-structuring-and-testing-pyspark-code.pdf) · [Concept notes](../../notes/week04/day20-structuring-and-testing-pyspark-code.md)

Turn this week’s notebook code into a tested library that runs unchanged on Databricks next week.

## Objectives

- Write transformations as pure functions
- Test them with pytest and a SparkSession fixture
- Drive jobs from configuration
- Build a wheel
- Explain micro-batches, checkpoints and watermarks

## Lab: Graded lab 3: cartwise_transforms

Time: about 2 hours.

1. Move this week’s logic into src/cartwise_transforms/: clickstream, payments, sales, customers
2. Keep every function DataFrame in, DataFrame out
3. Write at least 12 tests with a SparkSession fixture
4. Add a job script driven by conf/local.yaml
5. Build a wheel with python -m build
6. From a fresh copy of the raw files, produce the same silver outputs as day 18

### Done when

- [ ] pytest passes
- [ ] Wheel builds
- [ ] Silver counts match day 18

## Checkpoint: Graded lab 3 rubric

| Criterion | Points |
| --- | --- |
| Functions are pure and reusable | 20 |
| 12+ meaningful tests passing | 25 |
| Config-driven job runs end to end | 20 |
| Outputs match day 18 checkpoints | 25 |
| Wheel builds; code is ruff-clean | 10 |

Total 100.

## Reference: today's demo (Test a transformation in 30 seconds)

```
$ pip install -e ".[dev]"
$ pytest -q
.........                                         [100%]
9 passed in 21.4s
$ python -m build
Successfully built cartwise_transforms-0.1.0-py3-none-any.whl
```

## Code in this repo

- [`python/cartwise_transforms/`](../../python/cartwise_transforms/)

## Quiz

Quiz 4 runs at the end of today: [`quizzes/quiz04.md`](../../quizzes/quiz04.md).

Previous: [Day 19](../day19/README.md) · Next: [Day 21](../day21/README.md)
