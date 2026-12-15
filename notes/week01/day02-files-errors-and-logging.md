# Day 2 concept notes: Files, errors and logging

*Week 1 · Python for data engineering* · Reading time about 13 minutes ·
[Slides](../../slides/week01/day02-files-errors-and-logging.pdf) · [Lab](../../labs/day02/README.md)

Most data arrives as files: a vendor drops a CSV, an app writes JSON lines, a Spark job writes Parquet. Today
you learn to read all of them safely, to notice when one is broken, and to say so in a way both people and
machines can act on. The validator you build today comes back on day 29 as an Azure Function that Data
Factory calls before loading anything.

## 1. Why validate files at all

A bad file that is loaded into a warehouse does not stay in one place. It flows into staging tables, then into
facts and dimensions, then into dashboards, models and emails. By the time someone notices that revenue doubled
on 1 July, the cause is three layers away and several jobs have already used the wrong numbers.

Checking a file **at the door** is cheap: a few seconds of Python before the load. Cleaning up afterwards means
finding every downstream table that used the file, deleting or correcting rows and re-running jobs. A validator
does not need to fix anything. Its job is to answer one question clearly: *is this file safe to load, and if not,
why not?*

## 2. Finding files with pathlib

`pathlib.Path` represents a file system path as an object rather than a string. It works the same on Windows,
macOS and Linux, and it reads naturally:

```python
from pathlib import Path

data = Path("data/cartwise_data")
for f in sorted((data / "orders").glob("orders_*.csv")):
    print(f.name, f.stat().st_size)

stores = data / "stores.csv"
print(stores.exists(), stores.suffix, stores.stem)   # True .csv stores
```

- `/` joins path parts, using the right separator for the operating system.
- `glob("orders_*.csv")` finds files by pattern; `rglob` searches subfolders too.
- `.name`, `.stem` and `.suffix` give you the file name, the name without extension and the extension.
- `sorted(...)` matters: the order `glob` returns files in is not guaranteed, and date-named files processed out
  of order cause subtle bugs.

Older code uses `os.path.join` and string slicing. It works, but `pathlib` is shorter and harder to get wrong.

## 3. Four formats, four failure modes

Cartwise uses all four formats you will meet most often. Each has its own way of going wrong.

**CSV** (`stores.csv`, `orders/*.csv`) is plain text with a header row. It is easy to produce and easy to break:
values containing commas must be quoted, delimiters vary between vendors, and every value arrives as text. A
CSV can be "valid" and still wrong: a missing column, an extra column, or a number with a stray character.

**JSON** (`suppliers/page_1.json`) is one document. Parsers read the whole thing, so a single bad byte anywhere
makes the whole file unreadable. That is acceptable for small API responses, not for large exports.

**JSON lines** (`clickstream/events_*.jsonl`, `payments.jsonl`) is one JSON object per line. Because each line
stands alone, one broken line does not have to sink the file: you can read the good lines, count the bad ones
and report exactly where they are. This is why event and log data almost always uses JSON lines.

**Parquet** (`inventory/*.parquet`) is a binary, columnar, compressed format. The schema (column names and
types) is stored inside the file, so there is nothing to guess. Parquet files are much smaller than the
equivalent CSV and much faster to read for analytics, which is why Spark, Databricks, Snowflake and Fabric all
prefer it.

### Reading JSON lines one line at a time

```python
import json

good, bad = [], []
with open(path, encoding="utf-8") as fh:
    for n, line in enumerate(fh, start=1):
        if not line.strip():
            continue
        try:
            good.append(json.loads(line))
        except json.JSONDecodeError as err:
            bad.append({"line": n, "error": str(err)})

print(len(good), "ok,", len(bad), "malformed")
```

Reading line by line keeps memory flat however large the file is. `enumerate(..., start=1)` gives you human
line numbers for the report. On `events_2026-07-01.jsonl` this finds 2,178 valid events and 2 malformed lines,
planted on purpose to simulate an app that crashed mid-write.

### Reading Parquet with pyarrow

```python
import pyarrow.parquet as pq

table = pq.read_table("data/cartwise_data/inventory/inventory_2026-09-28.parquet")
print(table.schema)        # column names and types, straight from the file
print(table.num_rows)      # 30000
print(table.slice(0, 3).to_pylist())
```

For validation you often only need the schema: `pq.read_schema(path)` reads it without loading the data.

## 4. Timestamps and time zones

Dates cause more silent errors in data pipelines than almost anything else, and most of them come from time
zones.

A timestamp without a zone, such as `2026-07-01T07:00:00`, is **naive**: it does not say which clock it was read
from. A timestamp with a zone, such as `2026-07-01T00:01:45Z` (the `Z` means UTC), is **aware**. Cartwise mixes
both on purpose: orders are written in local store time with no zone, and clickstream events are in UTC.

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

order_ts = datetime.fromisoformat("2026-07-01T07:00:00")         # naive, local store time
order_ist = order_ts.replace(tzinfo=ZoneInfo("Asia/Kolkata"))    # say which clock it is
print(order_ist.astimezone(timezone.utc))                        # 2026-07-01 01:30:00+00:00

event_ts = datetime.fromisoformat("2026-07-01T00:01:45Z")        # aware, already UTC
```

The rule most teams follow: **store and compare timestamps in UTC; convert to local time only for display.**
India is UTC+05:30, so an order at 02:00 local time on 2 July belongs to 1 July in UTC. A daily report that
mixes the two will put some orders on the wrong day. On Windows, `zoneinfo` may need `pip install tzdata`.

## 5. Errors: catch what you expect, nothing more

Python signals problems by raising exceptions. Handling them well comes down to a few rules.

**Catch specific exceptions.** `except json.JSONDecodeError` says "I expect some lines to be malformed and I
know what to do about it". A bare `except:` or `except Exception:` says "hide anything that goes wrong", including
typos in your own variable names and the user pressing Ctrl+C. Bugs caught that way surface weeks later as wrong
numbers instead of an error today.

```python
try:
    rows = read_rows(path)
except FileNotFoundError:
    log.error("file not found: %s", path)
    raise
```

**Raise your own exceptions for business rules.** A file with the wrong header is not a Python error, but it is
a failure of your contract with the sender. A small custom exception makes that explicit:

```python
class ValidationError(Exception):
    """The file does not meet the agreed contract."""
```

**Let `with` clean up.** Files, database connections and locks opened in a `with` block are closed even when an
exception is raised inside it.

**Decide between failing and reporting.** For a validator, a malformed line is an expected finding: record it
and carry on so the report is complete. A missing file or an unreadable Parquet footer means you cannot check
anything: fail straight away with a clear message.

## 6. Logging instead of printing

`print` writes text to the screen. `logging` writes *records*: each has a level, a time, the name of the part
of the program that produced it and the message. That matters once your code runs somewhere other than your
terminal, such as inside Azure Functions or a Databricks job, where logs are collected and searched centrally.

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("validator")

log.info("checking %s", path)
log.warning("%d malformed lines", len(bad))
```

- **Levels** let you choose how much to see: `DEBUG` for detail while developing, `INFO` for normal progress,
  `WARNING` for something odd but survivable, `ERROR` for a failure.
- **Pass values as arguments** (`log.info("checking %s", path)`) rather than f-strings. The message is only
  formatted if it is actually emitted, and log tools can group messages by their template.
- **Call `basicConfig` once**, at the entry point of the program, not inside library functions.

## 7. A machine-readable report and an exit code

A validator has two audiences. People want to read what went wrong; machines (Data Factory, Azure DevOps, a
shell script) need to decide whether to continue. Give each what it needs:

```json
{"file": "events_2026-07-01.jsonl", "dataset": "clickstream", "rows": 2178,
 "errors": ["2 malformed lines: 881, 1046"], "status": "FAIL"}
```

- A **JSON report** with fixed keys is easy to log, store and parse.
- An **exit code** is how programs signal success to whatever ran them: `0` means success, anything else means
  failure. `sys.exit(1)` on `FAIL` lets a pipeline stop without parsing your output.

Splitting the code into an entry point (`validate_file.py`), the checks (`checks.py`) and the expected columns
(`rules.json`) keeps each part small. The rules live in data, not code, so adding a dataset means editing
`rules.json`, not writing a new function. You will test `checks.py` on day 5 without touching files on disk.

## Common mistakes

- Using `json.load` on a JSON lines file, which fails on the first line break.
- Swallowing errors with a bare `except`, then reporting `PASS` for a file that was never read.
- Comparing naive and aware timestamps (Python raises `TypeError`) or silently mixing local and UTC times.
- Reporting "2 malformed lines" without saying which lines, so nobody can find them.
- Forgetting the exit code, so the pipeline continues after a `FAIL`.

## Check your understanding

1. Why can a JSON lines file survive a broken line when a JSON file cannot?
2. An order was placed at 03:00 on 2 July, India time. Which UTC date does it belong to?
3. What is wrong with `except Exception: pass` in a validator?
4. Why should log messages use `%s` arguments rather than f-strings?
5. Why does the validator return both a JSON report and an exit code?

<details><summary>Answers</summary>

1. Each line is a separate JSON document, so you can parse the good ones and count the bad ones.
2. 1 July: 03:00 IST is 21:30 UTC on the previous day.
3. It hides every error, including bugs in your own code, so the file may be reported as fine when it was never
   checked.
4. The message is only built if it is emitted, and log tools can group identical templates.
5. The report explains the problem to people; the exit code lets a pipeline stop without parsing text.

</details>

## Interview questions

- How would you design a validation step for files that arrive from external vendors?
- What is the difference between CSV, JSON lines and Parquet, and when would you choose each?
- How do you handle time zones in a pipeline that serves users in several countries?

## Go deeper

- Python documentation: [pathlib](https://docs.python.org/3/library/pathlib.html),
  [json](https://docs.python.org/3/library/json.html),
  [zoneinfo](https://docs.python.org/3/library/zoneinfo.html),
  [Logging HOWTO](https://docs.python.org/3/howto/logging.html),
  [Errors and exceptions tutorial](https://docs.python.org/3/tutorial/errors.html)
- [Apache Arrow: reading and writing Parquet in Python](https://arrow.apache.org/docs/python/parquet.html)
- [JSON Lines format](https://jsonlines.org/)
- [Data Engineering with Python](https://github.com/PacktPublishing/Data-Engineering-with-Python), example code
  from the Packt book by Paul Crickard (MIT)
