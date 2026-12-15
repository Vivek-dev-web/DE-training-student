# Day 2: Files, errors and logging

*Week 1 · Python for data engineering · Day 2* · [Slides (PDF)](../../slides/week01/day02-files-errors-and-logging.pdf) · [Concept notes](../../notes/week01/day02-files-errors-and-logging.md)

Read every Cartwise file format safely, handle bad data and build a file validator.

## Objectives

- Find and loop over files with pathlib
- Read CSV, JSON, JSON lines and Parquet files
- Handle time zones and parse timestamps correctly
- Catch specific errors and log what happened
- Produce a machine-readable pass/fail report for a file

## Lab: Build validate_file.py

Time: about 2 hours.

1. Take two arguments: the file path and the dataset name
2. Load the expected columns for that dataset from rules.json
3. CSV: check the header, that there is at least one row, and that numeric columns parse
4. JSON lines: count malformed lines and keep their line numbers
5. Parquet: compare the schema’s column names with rules.json
6. Write a JSON report with file, dataset, rows, errors and status, and exit with code 1 on FAIL

### Done when

- [ ] All four formats are checked
- [ ] The report is valid JSON
- [ ] Exit code is 1 when status is FAIL

## Checkpoint: Expected results

| File | Rows | Status |
| --- | --- | --- |
| stores.csv | 60 | PASS |
| orders/orders_2026-07-01.csv | 848 | PASS |
| clickstream/events_2026-07-01.jsonl | 2,178 valid + 2 malformed | FAIL |
| inventory/inventory_2026-09-28.parquet | 30,000 | PASS |

Your list of malformed line numbers is the proof the check works.

## Reference: today's demo (Validate one clickstream file)

```
$ python validate_file.py cartwise_data/clickstream/events_2026-07-01.jsonl clickstream

2026-12-14 10:02:11 INFO validator checking events_2026-07-01.jsonl
2026-12-14 10:02:11 WARNING validator 2 malformed lines
{"file": "events_2026-07-01.jsonl", "dataset": "clickstream",
 "rows": 2178, "errors": ["2 malformed lines: 1043, 1877"],
 "status": "FAIL"}
```

## Code in this repo

- [`python/cartwise_validator/`](../../python/cartwise_validator/)

Previous: [Day 1](../day01/README.md) · Next: [Day 3](../day03/README.md)
