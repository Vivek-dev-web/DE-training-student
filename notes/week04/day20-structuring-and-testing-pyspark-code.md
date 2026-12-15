# Day 20 concept notes: Structuring and testing PySpark code

*Week 4 · PySpark* · Reading time about 12 minutes ·
[Slides](../../slides/week04/day20-structuring-and-testing-pyspark-code.pdf) · [Lab](../../labs/day20/README.md)

Notebooks are excellent for exploring and terrible for production. Code in cells runs in whatever order someone
clicked, mixes reading, logic and writing, and cannot be tested without the real data. Today you turn the week's
work into `cartwise_transforms`: a library of tested functions, driven by configuration and built as a wheel,
which runs unchanged on Databricks next week and on Fabric in week 10.

## 1. Transformations as pure functions

The core design rule: **a transformation takes DataFrames in and returns a DataFrame out, and does nothing else.**
No reading files, no writing tables, no printing, no reading configuration inside it.

```python
# src/cartwise_transforms/clickstream.py
from pyspark.sql import DataFrame
from pyspark.sql import functions as F

VALID_EVENTS = ["page_view", "search", "product_view", "add_to_cart",
                "remove_from_cart", "checkout_start", "purchase"]

def clean_events(df: DataFrame) -> DataFrame:
    """Drop corrupt and duplicate events, keep known event types, add event_date."""
    return (df.filter(F.col("_corrupt_record").isNull())
              .drop("_corrupt_record")
              .dropDuplicates(["event_id"])
              .filter(F.col("event_type").isin(VALID_EVENTS))
              .withColumn("event_date", F.to_date("event_ts")))
```

Functions like this are:

- **Testable**: give them a five-row DataFrame built in the test and check the result.
- **Reusable**: the same function runs on a laptop reading CSV, on Databricks reading Delta and inside a Lakeflow
  pipeline.
- **Composable**: a job is a sequence of function calls that reads like the pipeline diagram.

Input and output live at the edges, in thin modules (`io.py`) and job scripts. This split, often called
"functional core, imperative shell", is the same as day 5's `checks.py` and `cli.py`.

The course library is organised by domain: `clickstream.py` (`clean_events`, `corrupt_lines`, `sessions`),
`payments.py` (`flatten_payments`, `payment_attempts`), `sales.py` (`orphan_orders`, `build_sales_lines`,
`store_daily`, `rolling_7d`), `customers.py` (`latest_change`, `apply_changes`), plus `schemas.py` for the
explicit schemas and `io.py` for reading.

## 2. Testing with a SparkSession fixture

Starting Spark takes several seconds, so tests share one session for the whole run through a **session-scoped
pytest fixture** in `conftest.py`:

```python
# tests/conftest.py
import pytest
from pyspark.sql import SparkSession

@pytest.fixture(scope="session")
def spark():
    s = (SparkSession.builder.master("local[1]")
         .config("spark.sql.shuffle.partitions", "1")
         .config("spark.sql.session.timeZone", "UTC")
         .getOrCreate())
    yield s
    s.stop()
```

`local[1]` and one shuffle partition make tests fast and deterministic. Setting the time zone means date logic
gives the same answer on every laptop and in CI.

A good test builds a tiny DataFrame by hand that contains exactly the cases you care about:

```python
from pyspark.sql import functions as F
from cartwise_transforms.clickstream import clean_events

def test_drops_duplicates_bad_lines_and_unknown_types(spark):
    df = spark.createDataFrame(
        [("e1", "page_view", None), ("e1", "page_view", None),
         ("e2", "teleport", None), (None, None, '{"broken')],
        "event_id string, event_type string, _corrupt_record string",
    ).withColumn("event_ts", F.current_timestamp())

    out = clean_events(df)

    assert [r.event_id for r in out.collect()] == ["e1"]
```

Four rows test three behaviours: duplicates removed, unknown types removed, corrupt lines removed. Guidelines that
keep a Spark test suite useful:

- **Small, hand-built inputs**, written in the test so the reader sees the case. Never read the real dataset in a
  unit test.
- **One behaviour per test**, named for what it checks.
- **Compare results, not plans.** Collect and compare rows, sorted if order is not guaranteed, or use
  `pyspark.testing.assertDataFrameEqual` (Spark 3.5+), which compares schema and rows and gives readable diffs.
- **Test edge cases**: nulls, empty inputs, ties in window ordering, the first and last day of a range, a
  late-arriving row.
- **Test the schema** of outputs that other jobs depend on; a renamed column is a breaking change.

Most of the run time of a Spark test suite is starting Spark once. Twelve or more meaningful tests should still
finish in well under a minute.

## 3. Configuration-driven jobs

The only differences between running locally and on Databricks are where data comes from and where it goes. Keep
those in configuration files, not code:

```yaml
# conf/local.yaml
inputs:
  clickstream: data/cartwise_data/clickstream/*.jsonl
  orders: data/cartwise_data/orders/*.csv
output_root: out/silver
quarantine_root: out/quarantine
```

`conf/databricks.yaml` holds the same keys with `abfss://` paths and Unity Catalog table names. A job script reads
the config and wires functions together:

```python
cfg = yaml.safe_load(open(sys.argv[1]))
events = read_events(spark, cfg["inputs"]["clickstream"])
clean_events(events).write.mode("overwrite").parquet(f"{cfg['output_root']}/clickstream")
```

The job is the imperative shell: short, boring and easy to read. Secrets never go in these files; on Databricks
they come from secret scopes backed by Key Vault (week 5).

## 4. Packaging as a wheel

The library is a normal Python package with a `src` layout and a `pyproject.toml`, as on day 5. `python -m build`
produces a **wheel**: a single `.whl` file containing the package, ready to install anywhere with `pip`. Databricks
clusters and jobs install wheels as libraries, Fabric environments accept them as custom libraries, and the
Databricks bundle in week 5 builds and deploys it automatically.

PySpark itself is declared as a **development** dependency, not a runtime one. Databricks and Fabric provide their
own Spark, and installing a second PySpark on a cluster causes version conflicts.

An entry point such as `cartwise-summary` in `[project.scripts]` lets a Databricks job run the wheel by name
(a `python_wheel_task`), with no notebook in between.

## 5. Structured Streaming in one page

Day 23 uses Spark **Structured Streaming**; today introduces the three ideas behind it.

**A stream is a table that keeps growing.** You write the same DataFrame code as for batch; Spark runs it
repeatedly on the new data. Each run is a **micro-batch**, triggered at an interval, once, or as soon as possible
(`availableNow` processes everything available and stops, which is ideal for scheduled incremental jobs).

**Checkpoints** record which input has been processed and the state of any running aggregations. If the job
stops, it restarts from the checkpoint and processes each input exactly once. Every streaming query needs its own
checkpoint location, and deleting it means starting over.

**Watermarks** bound how late data may arrive. An aggregation by 10-minute window cannot keep every window open
forever; a watermark of 30 minutes tells Spark it may finalise a window and drop its state once the newest event
seen is more than 30 minutes past it. Events later than that are dropped. Choosing the watermark is a business
trade-off between completeness and memory.

Because transformations are functions, `clean_events` works unchanged on a streaming DataFrame. That is the payoff
of today's structure.

## 6. What "done" looks like

Graded lab 3 checks that functions are pure and reusable, at least twelve meaningful tests pass, the
config-driven job runs end to end, outputs match day 18 (280 orphan orders, 199,615 unique events, 30,309 sessions,
249,850 sales lines) and the wheel builds with ruff-clean code.

## Common mistakes

- Functions that read or write data inside them.
- Unit tests that read the real dataset.
- A new SparkSession per test.
- Comparing unordered results without sorting.
- Hard-coded paths in library code.
- PySpark listed as a runtime dependency of the wheel.
- Sharing or deleting a streaming checkpoint location.

## Check your understanding

1. Why should a transformation function not read or write data?
2. Why is the SparkSession fixture session-scoped?
3. What changes between running the job locally and on Databricks?
4. Why is PySpark a development dependency of the wheel?
5. What does a checkpoint give a streaming query?

<details><summary>Answers</summary>

1. So it can be tested with small in-memory inputs and reused with any source and target.
2. Starting Spark is slow; one session for the whole run keeps tests fast.
3. Only the configuration: input paths, output locations and table names.
4. The platform provides Spark; installing another copy causes conflicts.
5. A record of processed input and state, so it restarts where it stopped and processes each input once.

</details>

## Interview questions

- How do you structure PySpark code for production?
- How do you unit test Spark transformations?
- Explain checkpoints and watermarks in Structured Streaming.

## Go deeper

- [PySpark testing utilities](https://spark.apache.org/docs/latest/api/python/getting_started/testing_pyspark.html)
- [Structured Streaming programming guide](https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html)
- [Databricks: unit testing for notebooks and code](https://docs.databricks.com/aws/en/notebooks/testing)
- [PySpark boilerplate](https://github.com/ekampf/PySpark-Boilerplate), an example project layout for packaged
  PySpark jobs
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/): modules on Structured Streaming and on
  testing and production Spark
