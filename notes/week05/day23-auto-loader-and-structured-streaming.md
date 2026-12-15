# Day 23 concept notes: Auto Loader and Structured Streaming

*Week 5 · Azure Databricks* · Reading time about 12 minutes ·
[Slides](../../slides/week05/day23-auto-loader-and-structured-streaming.pdf) · [Lab](../../labs/day23/README.md)

Files keep arriving. Cartwise clickstream lands in `landing/` throughout the day, and next year there will be
thousands of files. Re-reading the whole folder every run gets slower and more expensive each day, and keeping a
hand-made list of loaded files breaks on the first rerun. Today you load only new files, exactly once, with Auto
Loader, then clean the stream with a watermark.

## 1. The incremental file problem

A batch job that reads `landing/clickstream/*` reads all 90 files every time. Three bad options follow:

- **Re-read everything and overwrite**: correct, but cost grows with history forever.
- **Re-read everything and append**: fast to write, and duplicates everything on the second run.
- **Track loaded files yourself** in a control table: works until a job fails between loading and recording, and
  then you either skip or duplicate a file.

What you want is what Snowflake's `COPY` load metadata gave you on day 9: the platform remembers which files it has
processed and only takes new ones. On Databricks that is **Auto Loader**, built on Structured Streaming.

## 2. Auto Loader

Auto Loader is the `cloudFiles` streaming source. You give it the real format and a folder:

```python
bronze = (
    spark.readStream
    .format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "/Volumes/cartwise/bronze/_schemas/clickstream")
    .option("cloudFiles.inferColumnTypes", "true")
    .load("abfss://landing@<storage>.dfs.core.windows.net/clickstream/")
    .withColumn("_source_file", F.col("_metadata.file_path"))
    .withColumn("_loaded_at", F.current_timestamp())
)
```

**How it finds new files.** By default it lists the folder efficiently and compares with what it has already
seen. For very large or busy folders, **file notification mode** subscribes to storage events through an Azure
queue, so it never needs to list at all.

**What it remembers.** Every discovered file is recorded in the stream's **checkpoint**. A file is processed once,
even if the job fails and restarts, and the same file name arriving again is ignored unless you configure
otherwise.

**Schemas.** Auto Loader infers the schema from a sample of files and stores it in `schemaLocation`, so the next run
does not infer again. When a file contains a new column, the default behaviour (`addNewColumns`) stops the stream
with an error that records the new column; restarting picks up the evolved schema. That deliberate stop is a
feature: a schema change is something someone should notice. Other modes rescue, ignore or fail.

**Rescued data.** Values that do not fit the schema (a malformed line, a type mismatch, an unexpected field)
are not dropped. They land in the **`_rescued_data`** column as JSON. Bronze keeps every line; silver filters on
`_rescued_data IS NULL` and reports the rest. On Cartwise clickstream, 385 of 200,975 lines have rescued data: the
same 385 malformed lines your validator found on day 2 and Spark quarantined on day 17.

**Lineage.** The `_metadata` column gives each row its source file path, size and modification time, the lakehouse
version of week 1's `source_file` column.

## 3. Writing the stream: checkpoints and triggers

```python
(bronze.writeStream
    .option("checkpointLocation", "/Volumes/cartwise/bronze/_checkpoints/clickstream")
    .trigger(availableNow=True)
    .toTable("cartwise.bronze.clickstream"))
```

The **checkpoint location** is required and belongs to exactly one stream. It holds the record of processed input
and any state, and it is what makes processing exactly-once across restarts. Two streams sharing a checkpoint
corrupt each other; deleting a checkpoint makes the stream start from the beginning.

The **trigger** decides when the stream runs:

| Trigger | Behaviour | Cost |
| --- | --- | --- |
| Batch read (not streaming) | Reads everything every time | Grows with history |
| `availableNow=True` | Processes everything new since the last run, then stops | Pay only while it runs |
| `processingTime="1 minute"` | Runs a micro-batch every minute, forever | Compute always on |
| Real-time or continuous modes | Lowest latency | Highest cost and complexity |

**`availableNow` on a schedule** is the sweet spot for most analytics feeds: streaming's exactly-once bookkeeping
with batch's pay-per-run cost. A job every 15 minutes gives near-real-time data without an always-on cluster.
Choose an always-on trigger only when the business genuinely needs results within seconds or a minute.

The lab demonstrates the guarantee directly: with 80 days in `landing/`, the first run reads them all; after copying
in 10 more days, the second run reads only those 10 files; a third run reads 0 rows. The stream's progress
(`numInputRows`) proves it.

## 4. Watermarks and streaming deduplication

Removing duplicates from a static table is easy: compare every row with every other. A stream never ends, so
"have I seen this `event_id` before?" would mean remembering every ID forever, and the state would grow without
limit.

A **watermark** puts a bound on it. `withWatermark("event_ts", "2 hours")` tells Spark that events will not arrive
more than two hours later than the newest event already seen. Spark can then discard state for anything older than
that threshold.

```python
silver = (
    spark.readStream.table("cartwise.bronze.clickstream")
    .filter("_rescued_data IS NULL")
    .withWatermark("event_ts", "2 hours")
    .dropDuplicatesWithinWatermark(["event_id"])
)
```

`dropDuplicatesWithinWatermark` (Spark 3.5 and later) removes duplicates that arrive within the watermark of each
other while keeping state small. The trade-off is explicit: a duplicate arriving more than two hours after the
original is **not** caught. Choose the watermark from how late real duplicates and late events arrive, measured from
your data, not guessed. For Cartwise, silver ends with 199,615 unique valid events, matching day 17. If yours
differs, the duplicates fall outside your watermark.

Watermarks matter for any stateful streaming operation: windowed aggregations (`groupBy(F.window(...))`),
stream-to-stream joins and deduplication. Stateless operations such as filters and `withColumn` need none.

## 5. Bronze to silver as streams

Reading one Delta table as a stream (`spark.readStream.table(...)`) and writing another is how incremental
processing continues through the layers: each run of the silver stream processes only what bronze added since its
last run. That chain is exactly what tomorrow's Lakeflow pipelines declare for you, without managing checkpoint
locations by hand.

## Common mistakes

- Re-reading the whole landing folder in a batch job every day.
- Reusing or deleting a checkpoint location.
- Ignoring `_rescued_data`, so malformed lines silently become nulls in silver.
- An always-on trigger for data nobody looks at more than daily.
- A watermark chosen without looking at how late data really arrives.
- Expecting streaming deduplication to catch duplicates outside the watermark.

## Check your understanding

1. How does Auto Loader know which files it has already loaded?
2. What happens to a malformed line in Auto Loader by default?
3. Why is `availableNow` on a schedule a good default?
4. Why does streaming deduplication need a watermark?
5. You copy 10 new files into landing and rerun. What should `numInputRows` show, and on the run after that?

<details><summary>Answers</summary>

1. Discovered files are recorded in the stream's checkpoint.
2. It is kept, with the unparseable content in `_rescued_data`.
3. It processes only new data with exactly-once guarantees, and compute runs only while there is work.
4. Without a bound, it would have to remember every key forever.
5. Only the rows in the 10 new files; then 0.

</details>

## Interview questions

- How would you ingest files that land continuously in cloud storage, exactly once?
- What is a watermark in Structured Streaming, and what trade-off does it make?
- When would you choose a continuous stream over a scheduled incremental job?

## Go deeper

- Azure Databricks: [what is Auto Loader?](https://learn.microsoft.com/en-us/azure/databricks/ingestion/cloud-object-storage/auto-loader/),
  [schema inference and evolution in Auto Loader](https://learn.microsoft.com/en-us/azure/databricks/ingestion/cloud-object-storage/auto-loader/schema),
  [Structured Streaming concepts](https://learn.microsoft.com/en-us/azure/databricks/structured-streaming/concepts)
- [Spark Structured Streaming programming guide](https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html)
- [Real-time streaming with Azure Databricks](https://github.com/malvik01/Real-Time-Streaming-with-Azure-Databricks),
  an end-to-end example project
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/): the two Structured Streaming modules
