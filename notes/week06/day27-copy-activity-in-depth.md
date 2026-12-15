# Day 27 concept notes: Copy activity in depth

*Week 6 · Azure Data Factory and Azure Functions* · Reading time about 12 minutes ·
[Slides](../../slides/week06/day27-copy-activity-in-depth.pdf) · [Lab](../../labs/day27/README.md)

The Copy activity is the workhorse of ADF: most pipelines are copies wrapped in control flow. Today you copy a
database table into the lake as date-partitioned Parquet and page through a REST API, making both reusable with
parameters, tolerant of bad rows and reasonably fast.

## 1. How a copy works

A Copy activity reads from a **source** dataset and writes to a **sink** dataset, running on an integration
runtime. Between them it can **map** columns (by name or explicitly), convert types and formats (CSV to Parquet,
JSON to SQL), and compress. The run produces an **output** object with what happened: `rowsRead`, `rowsCopied`,
`rowsSkipped`, `dataRead`, `dataWritten`, throughput, duration and the DIUs used. That output is what later
activities, audit rows and alerts read.

## 2. Parameters and expressions

Hard-coding a file name into a dataset means one dataset per file. Instead, datasets take **parameters** and build
their location from them:

```json
"parameters": {
  "container": { "type": "string" },
  "folder":    { "type": "string" },
  "file":      { "type": "string" }
},
"location": {
  "type": "AzureBlobFSLocation",
  "fileSystem": "@dataset().container",
  "folderPath": "@dataset().folder",
  "fileName":   "@dataset().file"
}
```

Parameters flow downwards: a trigger passes values to pipeline parameters, the pipeline passes them to activities,
and activities pass them to datasets. Values are built with the **expression language**, written with `@`:

- `@pipeline().parameters.run_date` reads a pipeline parameter.
- `@dataset().folder` reads a dataset parameter.
- `@activity('cp_orders').output.rowsCopied` reads another activity's output.
- `@concat(...)`, `@formatDateTime(utcNow(), 'yyyy-MM-dd')`, `@addDays(...)`, `@if(...)`, `@equals(...)` and
  `@coalesce(...)` build values.
- `@{...}` embeds an expression inside a string: `'orders_@{pipeline().parameters.run_date}.parquet'`.

Pipeline **parameters** are inputs fixed for a run. **Variables** can change during a run (Set Variable, Append
Variable). **Global parameters** are factory-wide constants, such as the environment name, that CI/CD can override
per environment.

## 3. SQL to Parquet by date

A typical daily extract reads one day from a database and writes one file into a dated folder:

```
Source query:  SELECT * FROM dbo.orders
               WHERE CAST(order_ts AS date) = '@{pipeline().parameters.run_date}'
Sink folder:   @concat('orders/order_date=', pipeline().parameters.run_date)
Sink file:     @concat('orders_', pipeline().parameters.run_date, '.parquet')
```

- A **query** source lets you filter and shape at the source, so you copy only what you need.
- The `order_date=YYYY-MM-DD` folder name is the partition convention Spark and Databricks understand (day 17).
- **Parquet** keeps column types; CSV loses them and needs parsing again later.

For 2026-07-01 this gives 857 rows, while that day's CSV file held 848: nine orders dated 1 July arrived late in
later files. Copying by business date from the database and copying by file give different answers. Know which one
your pipeline promises.

Copy writes Parquet with types mapped from SQL Server types. Check decimals and timestamps the first time: precision
and time zone handling differ between systems, and a silent rounding or shift is much harder to find later.

## 4. REST APIs and pagination

The REST connector reads JSON from HTTP APIs and follows pages with **pagination rules**. The simplest rule follows
a link in each response:

```
REST linked service : base URL https://<storage>.blob.core.windows.net/api/
Relative URL        : suppliers/page_1.json
Pagination rules    : AbsoluteUrl = $.next_page
Collection reference: $['data']        (one row per element of the data array)
```

Copy requests the first page, reads `next_page` with a JSONPath expression, requests that URL, and stops when the
value is missing or null, exactly what your Python client did on day 4. Other rules handle query-parameter paging
(`?page=1`, `?page=2`), headers, ranges with an end condition and offset/limit styles.

The **collection reference** tells Copy which array holds the records, so each supplier becomes a row. For an API
that returns relative links (as the Cartwise mock does), host the pages so links are absolute or use a query
parameter rule. Test pagination on a small API before trusting it with a large one: a rule that never sees a null
can loop until it hits the page limit.

Authentication options include anonymous, basic, service principal, managed identity (for Azure APIs) and API keys
in headers, with the key read from Key Vault.

## 5. Fault tolerance

By default, one incompatible row fails the whole copy. **Fault tolerance** changes that:

- **Skip incompatible rows**: rows that cannot be written to the sink (a type conversion failure, a primary key
  violation in SQL, too many columns) are skipped and the copy continues.
- **Session log**: skipped rows, with the reason, are written to a folder you choose, so nothing disappears
  without evidence.
- **Check the output**: compare `rowsRead` with `rowsCopied` and `rowsSkipped` after every run, and alert when
  skipped rows appear.

The same principle as day 9's `ON_ERROR`: decide per source whether partial data is acceptable, and never skip
silently. A finance extract should probably fail; a clickstream extract can skip and report.

## 6. Performance

| Setting | Effect |
| --- | --- |
| DIUs (data integration units) | More CPU, memory and network for the copy on the Azure IR; costs proportionally more |
| Parallel copies | How many files or partitions are read and written at once |
| Source partitioning | Splits a large SQL table into ranges (dynamic range on a column, or physical partitions) read in parallel |
| Staged copy | Lands data in interim Blob storage first; required by some sinks such as Snowflake, and helpful across networks |
| File size and count | Many tiny files are slow to copy, just as they are slow to read in Spark |

ADF chooses DIUs and parallelism automatically, and the defaults are fine for most copies. Tune only when a copy is
slow or large, and use the run output's **duration breakdown** (queue, pre-copy script, time to first byte,
transfer) to see whether the bottleneck is the source, the network or the sink. A slow source query is not fixed
by adding DIUs.

## 7. Making copies safe to rerun

Copies run again after failures and backfills, so design them to be **idempotent**: write to a path determined by
the run's parameters (the date folder) and overwrite it, rather than appending to a shared location. Rerunning
2026-07-01 then replaces that day's file instead of duplicating it. For SQL sinks, use upserts or a pre-copy
script that deletes the target slice before writing. Day 31 adds watermarks for incremental extracts.

## Common mistakes

- One dataset per file instead of parameterised datasets.
- Hard-coded dates instead of trigger and pipeline parameters.
- Pagination rules that never terminate.
- Fault tolerance turned on with no session log and no alert on skipped rows.
- Adding DIUs to fix a slow source query.
- Appending to a shared folder, so reruns create duplicates.
- Never checking how decimals and timestamps were mapped.

## Check your understanding

1. How does a value get from a trigger into a dataset's file name?
2. Why might copying 2026-07-01 from SQL give more rows than that day's CSV file?
3. How does the AbsoluteUrl pagination rule know when to stop?
4. What do you lose if you skip incompatible rows without a session log?
5. Why write each run to its own dated path?

<details><summary>Answers</summary>

1. Trigger to pipeline parameter, pipeline parameter to activity, activity to dataset parameter, used in an
   expression.
2. Late-arriving orders dated 1 July were delivered in later files but are in the database under their order date.
3. It stops when the JSONPath to the next link returns nothing or null.
4. Any record of which rows were skipped and why.
5. A rerun overwrites the same slice instead of duplicating it.

</details>

## Interview questions

- How do you build reusable, parameterised pipelines in ADF?
- How would you copy a large SQL table into the lake efficiently?
- How do you handle bad rows in a Copy activity?

## Go deeper

- Microsoft Learn: [Copy activity overview](https://learn.microsoft.com/en-us/azure/data-factory/copy-activity-overview),
  [expressions and functions](https://learn.microsoft.com/en-us/azure/data-factory/control-flow-expression-language-functions),
  [REST connector and pagination](https://learn.microsoft.com/en-us/azure/data-factory/connector-rest),
  [fault tolerance](https://learn.microsoft.com/en-us/azure/data-factory/copy-activity-fault-tolerance),
  [Copy activity performance guide](https://learn.microsoft.com/en-us/azure/data-factory/copy-activity-performance)
- [Azure Data Factory by example](https://github.com/Apress/azure-data-factory-by-example), example code from the
  Apress book by Richard Swinbank
