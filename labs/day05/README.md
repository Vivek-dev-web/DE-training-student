# Day 5: Code quality and packaging

*Week 1 · Python for data engineering · Day 5* · [Slides (PDF)](../../slides/week01/day05-code-quality-and-packaging.pdf) · [Concept notes](../../notes/week01/day05-code-quality-and-packaging.md)

Turn this week’s validator into a tested, installable package. Graded lab 1 and quiz 1 today.

## Objectives

- Model results with dataclasses and type hints
- Lay out a Python project with pyproject.toml
- Expose a command-line interface
- Write unit tests with pytest and fixtures
- Keep code consistent with ruff and commit it with Git

## Lab: Graded lab 1: package the validator

Time: about 2 hours.

1. Move your day 2 code into the src/ layout
2. Use a CheckResult dataclass with type hints throughout
3. Add the cartwise-validate command
4. Write at least 10 tests, including broken CSV, JSON lines and Parquet samples
5. Pass ruff format and ruff check
6. Run it against clickstream/ and orders/, then commit and push

### Done when

- [ ] pip install -e . works on a fresh .venv
- [ ] pytest passes
- [ ] Every planted issue in clickstream/ and orders/ is reported

## Reference: today's demo (From script to package)

```
$ pip install -e ".[dev]"
$ ruff format . && ruff check .
All checks passed!
$ pytest -q
..........                                       [100%]
10 passed in 0.41s
$ cartwise-validate cartwise_data/stores.csv stores
{"file": "stores.csv", "dataset": "stores", "rows": 60, "errors": [], "status": "PASS"}
```

## Code in this repo

- [`python/cartwise_validator/`](../../python/cartwise_validator/)

## Quiz

Quiz 1 runs at the end of today: [`quizzes/quiz01.md`](../../quizzes/quiz01.md).

Previous: [Day 4](../day04/README.md) · Next: [Day 6](../day06/README.md)
