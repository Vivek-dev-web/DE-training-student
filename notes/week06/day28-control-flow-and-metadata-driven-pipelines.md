# Day 28 concept notes: Control flow and metadata-driven pipelines

*Week 6 · Azure Data Factory and Azure Functions* · Reading time about 13 minutes ·
[Slides](../../slides/week06/day28-control-flow-and-metadata-driven-pipelines.pdf) ·
[Lab](../../labs/day28/README.md)

Cartwise has ten sources. You could build ten pipelines, but then you maintain ten copies of the same logic, and
the eleventh source means building another. Today you build the pattern most mature data teams use instead: one
generic pipeline driven by a **control table**. Adding a source becomes one `INSERT`, and every run leaves an
**audit trail**.

## 1. The control activities

Copy moves data; control activities decide what runs, how often and in what order:

| Activity | Does |
| --- | --- |
| Lookup | Reads rows from a table, query or file (up to 5,000 rows or 4 MB) |
| ForEach | Runs inner activities once per item of an array, in parallel or in sequence |
| If Condition | Runs one of two branches based on an expression |
| Switch | Runs one of several branches based on a value, with a default |
| Until | Repeats until a condition is true, with a timeout |
| Get Metadata | Returns file lists, sizes, last modified times, whether a file exists |
| Execute Pipeline | Calls a child pipeline with parameters, optionally waiting for it |
| Set Variable / Append Variable | Hold values during a run |
| Wait | Pauses |
| Fail | Ends the run as failed with your own message and error code |
| Script / Stored Procedure | Runs SQL, for example to write audit rows |

Activities connect through **dependency conditions**: run on *Succeeded*, *Failed*, *Completed* or *Skipped*. A
pipeline's final status is decided by its leaf activities, so a well-placed Fail activity after error handling
makes a handled failure still show as failed, which is what monitoring needs.

## 2. Metadata-driven design

The idea: separate **what** to load from **how** to load it.

- **What** lives in a control table, `dbo.etl_control`: one row per source with its name, type (`FILE`, `SQL`,
  `REST`), source path or query, file format, sink container and path, load type (`FULL` or `INCREMENTAL`), the
  watermark column and last value, priority and an `is_active` flag.
- **How** lives in a small number of generic pipelines that read those rows and act on them.

```
pl_master
  Lookup   lkp_sources   SELECT * FROM dbo.etl_control WHERE is_active = 1 ORDER BY priority
  ForEach  fe_sources    items = @activity('lkp_sources').output.value, batchCount = 4
    Execute Pipeline pl_load_one
      source_name = @item().source_name
      source_type = @item().source_type
      ...
```

`pl_master` decides which sources run. `pl_load_one` loads exactly one source, whatever its type. The benefits are
large: one tested implementation, consistent logging, new sources without new code, and the ability to switch a
source off by updating one row. The cost is indirection: when something fails, you need the audit table and run
parameters to see which source it was, which is why auditing is part of the pattern, not an extra.

## 3. Lookup and ForEach

**Lookup** with *First row only* turned off returns an array in `output.value`. **ForEach** iterates over it; inside
the loop, `@item()` is the current row, so `@item().source_name` reads its column.

- **`isSequential: false`** runs iterations in parallel, up to **`batchCount`** at once (maximum 50). Parallelism
  speeds things up but can overload a source database; size it to what the source can bear.
- Inside a parallel ForEach, **do not use Set Variable** to hold per-item values: variables are pipeline-wide, and
  parallel iterations overwrite each other. Pass values as parameters into a child pipeline instead, which is one
  reason the per-source work lives in `pl_load_one`.
- ForEach cannot contain another ForEach directly. Nesting is done by calling a child pipeline, another reason for
  the master and child split.

## 4. Branching with Switch and If

`pl_load_one` uses a **Switch** on the source type, with one small branch per type:

```
Switch  sw_type    on: @pipeline().parameters.source_type
  FILE -> validate with the Azure Function (day 29), then Copy landing -> bronze
  SQL  -> Copy query -> bronze Parquet
  REST -> Copy with pagination -> bronze JSON
  default -> Fail  "Unknown source type <type>"
```

The **default case fails loudly**. A control-table typo such as `FIEL` should stop the run with a clear message,
not silently load nothing. **If Condition** is the two-way version, used for decisions such as "did validation
pass?". Activity names must be unique across the whole pipeline, including inside branches, which affects how you
name and reference copy activities in different cases.

## 5. Auditing every run

Each source writes a row to `dbo.etl_audit` after it finishes, successfully or not:

```sql
INSERT INTO dbo.etl_audit
 (pipeline_run_id, source_name, status, rows_read, rows_written, started_at, ended_at)
VALUES ('@{pipeline().RunId}', '@{pipeline().parameters.source_name}', 'SUCCEEDED',
        @{activity('cp_file').output.rowsRead}, @{activity('cp_file').output.rowsCopied},
        '@{activity('cp_file').ExecutionStartTime}', '@{utcNow()}')
```

A failure path writes `FAILED` with the error message from `@activity('cp_file').error.message`, then a Fail
activity ends the run as failed. Rows read and written come straight from the Copy output.

The audit table answers the questions people actually ask: did yesterday's load run, which sources failed, how many
rows arrived, is volume trending up or down, how long did each source take. ADF's own run history covers similar
ground, but it is kept for a limited time (45 days) and is hard to join with business data. An audit table you own
is permanent and queryable from any tool. Day 34 adds Log Analytics for alerting.

Watch the quoting in SQL built from expressions: an error message containing an apostrophe breaks the statement.
Replace single quotes in messages, or pass values as stored procedure parameters instead of building SQL strings.

## 6. Until and polling

**Until** repeats activities until a condition holds, for example checking with Get Metadata whether a partner's
file has arrived. Always set its timeout and put a Wait inside so it does not check thousands of times. Better
still, avoid polling: a **storage event trigger** (day 31) starts the pipeline when the file lands.

## 7. Adding a source

With the framework in place, a new source is data, not code:

```sql
INSERT INTO dbo.etl_control (source_name, source_type, source_container, source_path, file_format,
                             sink_container, sink_path, load_type, priority)
VALUES ('stores_copy', 'FILE', 'landing', 'stores.csv', 'CSV', 'bronze', 'stores_copy/', 'FULL', 15);
```

The next run of `pl_master` loads it, with validation, auditing and error handling already included. Graded lab 5
on day 30 tests exactly this. Control-table changes should still go through review: keep the inserts as versioned
SQL scripts in Git, deployed like any other change, rather than typed into production by hand.

## Common mistakes

- One pipeline per source.
- Set Variable inside a parallel ForEach.
- A Switch with no failing default case.
- Unlimited parallelism against a fragile source database.
- No audit row on the failure path, so failures leave no trace.
- Building SQL strings from error messages without escaping quotes.
- Editing the control table by hand in production.

## Check your understanding

1. What lives in the control table, and what lives in the pipelines?
2. Why is per-source work done in a child pipeline rather than inside the ForEach?
3. What should the Switch's default case do, and why?
4. Why keep your own audit table when ADF has run history?
5. How do you add a new file source to the framework?

<details><summary>Answers</summary>

1. The table holds what to load (sources and settings); the pipelines hold how to load each type.
2. Parameters keep parallel iterations independent (variables are shared), and it avoids nesting limits.
3. Fail with a clear message, so a bad source type stops the run instead of loading nothing silently.
4. It is permanent, joinable with business data and shaped for your questions; run history is temporary.
5. Insert one row into the control table (through a reviewed script).

</details>

## Interview questions

- What is a metadata-driven pipeline, and what are its advantages and drawbacks?
- How do you run activities in parallel safely in ADF?
- How do you audit and monitor pipeline runs?

## Go deeper

- Microsoft Learn: [ForEach activity](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-for-each-activity),
  [Lookup activity](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-lookup-activity),
  [Switch activity](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-switch-activity),
  [metadata-driven copy task](https://learn.microsoft.com/en-us/azure/data-factory/copy-data-tool-metadata-driven)
- [Azure Data Factory cookbook](https://github.com/PacktPublishing/Azure-Data-Factory-Cookbook), example code from
  the Packt book (MIT)
- [Azure cloud data engineering](https://github.com/rritec/Azure-Cloud-Data-Engineering), training material with
  ADF examples
