# Day 19 concept notes: PySpark performance tuning

*Week 4 · PySpark* · Reading time about 13 minutes ·
[Slides](../../slides/week04/day19-pyspark-performance-tuning.pdf) · [Lab](../../labs/day19/README.md)

A Spark job that takes two hours on a cluster costs real money every night, and one that runs out of memory
fails at 3 a.m. Tuning is not about memorising configuration settings; it is about understanding where the time
goes and removing the waste. Today you deliberately write a slow job on ten times the Cartwise data, then fix it
one change at a time, measuring each change.

## 1. The method

1. **Measure first.** Record the run time and save the plan (`explain()`) and the Spark UI's stage view.
2. **Find the expensive part.** Usually one stage dominates. Look at its shuffle size, its task time distribution
   and whether it spills to disk.
3. **Change one thing.** Then measure again. Two changes at once tell you nothing about either.
4. **Write it down.** A table of change, time before, time after and why it helped is the deliverable, and the
   habit that makes tuning repeatable.

Most gains come from a short list, roughly in this order: do less work (filter early, read fewer columns), avoid
Python row-by-row code, avoid or shrink shuffles, keep partitions evenly sized, and write sensibly sized files.

## 2. Partitions: the unit of parallelism

Each partition is processed by one task on one core. Too few partitions and cores sit idle while a few large tasks
run. Too many and the overhead of scheduling thousands of tiny tasks dominates. A common target is partitions of
roughly 100 to 200 MB, and at least two or three times as many partitions as cores.

You control the count with two methods that behave very differently:

| | `repartition(n)` | `coalesce(n)` |
| --- | --- | --- |
| Shuffles data | Yes, full shuffle | No, merges neighbouring partitions |
| Can increase the count | Yes | No |
| Even partition sizes | Yes | Not guaranteed |
| Use for | Evening out data before a heavy step, or partitioning by a key | Reducing output files at the end |

`repartition("store_id")` partitions by a column so later work on the same key avoids another shuffle.
`coalesce(1)` produces a single output file, but by pushing all the data through one task; fine for a small
result, a disaster for a big one.

After a shuffle, the partition count is `spark.sql.shuffle.partitions` (default 200) unless adaptive query
execution changes it.

## 3. Adaptive query execution

Spark 3 introduced **adaptive query execution (AQE)**, on by default in current versions
(`spark.sql.adaptive.enabled`). The optimiser no longer has to commit to a plan based on estimates; it re-plans
between stages using statistics from the stages that actually ran. It does three things automatically:

- **Coalesces shuffle partitions**: 200 mostly empty partitions after a shuffle become a handful of reasonably
  sized ones.
- **Handles skewed joins**: a partition far larger than its peers is split into several tasks.
- **Switches join strategy**: a join planned as a shuffle join becomes a broadcast join if one side turns out to
  be small after filtering.

AQE removes much of the manual partition tuning that older Spark guides spend pages on. It cannot fix a Python
UDF, an unnecessary shuffle in your logic or badly sized output files.

## 4. Data skew

**Skew** means one key holds far more rows than the others. In a join or aggregation all rows for a key go to the
same task, so one task processes a huge partition while the rest finish quickly and wait. The symptom in the
Spark UI is unmistakable: in the stage's task list, the maximum duration is many times the median, and the stage
cannot finish until that one task does.

Fixes, from simplest to most involved:

1. **Let AQE handle it** (`spark.sql.adaptive.skewJoin.enabled`, on by default).
2. **Broadcast the small side**, so there is no shuffle and therefore no skewed partition. When the other table is
   small, as Cartwise stores are, this is the real fix.
3. **Salting**: add a random number (the salt) to the hot key on the large side and replicate the small side once
   per salt value, so the hot key's rows spread across several tasks:

```python
salted = skewed.withColumn("salt", (F.rand() * 16).cast("int"))
stores_salted = stores.crossJoin(spark.range(16).withColumnRenamed("id", "salt"))
joined = salted.join(stores_salted, ["store_id", "salt"])
```

Salting is worth recognising for joins between two large tables where neither side can be broadcast. For
aggregations, the equivalent is aggregating by key and salt first, then by key.

Skew often has a data cause worth fixing at the source: millions of rows with a null or default key such as
`"UNKNOWN"`. Filter or handle those rows separately.

## 5. Caching

Every action re-runs its plan from the source. When the same intermediate DataFrame feeds several actions,
**caching** keeps it in executor memory (spilling to disk if needed) after it is first computed:

```python
silver = spark.read.parquet("out/silver/sales").cache()
silver.count()                                    # materialises the cache
daily = silver.groupBy("day").agg(F.sum("line_total"))
cities = silver.groupBy("city").agg(F.sum("line_total"))
silver.unpersist()                                # free the memory
```

Cache only when a DataFrame is reused several times and is expensive to recompute. Caching something used once
costs memory and time for nothing, and caching huge DataFrames can push other work into spilling. Check the
Storage tab to see what is cached and its size, and `unpersist` when done. Reading from Parquet or Delta is
already efficient; caching the raw read rarely helps as much as people expect.

## 6. Built-in functions, pandas UDFs and Python UDFs

Your Python code runs on the driver to build the plan. Data processing runs in the JVM on executors, **unless**
you call a Python UDF. Then every row is serialised, sent to a Python worker process, processed one at a time and
sent back. That round trip is usually the single largest slowdown in a PySpark job.

| Approach | How it runs | Speed |
| --- | --- | --- |
| Built-in functions (`F.*`) | Inside the JVM, optimised by Catalyst | Fastest |
| pandas UDF (`@pandas_udf`) | Batches of rows via Apache Arrow, processed with pandas | Much faster than plain UDFs |
| Python UDF (`@udf`) | One row at a time through a Python worker | Slowest |

```python
# a pandas UDF processes a whole batch with vectorised pandas code
@pandas_udf("string")
def std_phone(s: pd.Series) -> pd.Series:
    d = s.str.replace(r"\D", "", regex=True).str[-10:]
    return "+91-" + d.str[:5] + "-" + d.str[5:]

# better still: the same logic with built-ins, no Python at all
digits = F.regexp_replace("phone", r"\D", "")
std = F.concat(F.lit("+91-"), F.substring(digits, -10, 5), F.lit("-"), F.substring(digits, -5, 5))
```

Always check whether built-ins can express the logic first. In the lab, replacing a Python UDF with built-ins is
usually the largest single gain.

## 7. Output files

How you write matters as much as how you compute. Spark writes one file per task per output partition, so a job
with 200 shuffle partitions writing into 90 date folders can create up to 18,000 small files. Every later read
pays to list and open each one: the **small files problem**.

- Aim for files of roughly 128 MB to 1 GB.
- `coalesce` or `repartition` before writing so each output folder gets a sensible number of files;
  `repartition("event_date")` gives one file per date partition.
- Partition folders by low-cardinality columns only.
- On Delta tables, `OPTIMIZE` compacts small files after the fact, and auto-compaction can do it during writes
  (week 5).

## 8. Reading the plan

`df.explain("formatted")` prints the physical plan. Look for: `Exchange` (a shuffle), `BroadcastHashJoin` versus
`SortMergeJoin`, `PushedFilters` on the file scan (filters applied while reading, good) and `BatchEvalPython` or
`ArrowEvalPython` (Python UDFs or pandas UDFs, worth questioning). Comparing plans before and after a change is
how you prove a fix did what you think.

## Common mistakes

- Tuning configuration before looking at the plan and the UI.
- Changing several things at once.
- `coalesce(1)` on large output.
- Caching everything "to be safe".
- Python UDFs for logic that built-ins express.
- Ignoring skew because the average task time looks fine.
- Thousands of tiny output files.

## Check your understanding

1. When would you use `repartition` rather than `coalesce`?
2. Name three things adaptive query execution does.
3. How do you recognise skew in the Spark UI?
4. Why is a Python UDF slow compared with a built-in function?
5. What causes the small files problem, and how do you avoid it?

<details><summary>Answers</summary>

1. To increase partitions, even out sizes or partition by a key before heavy work; `coalesce` only reduces.
2. Coalesces shuffle partitions, splits skewed join partitions and switches to broadcast joins at run time.
3. One task in a stage takes far longer, and usually reads far more data, than the median.
4. Each row is serialised to a Python worker and back, one at a time, outside the JVM optimiser.
5. Writing one file per task into many folders; control partitions before writing and compact afterwards.

</details>

## Interview questions

- A Spark job that used to take 20 minutes now takes two hours. How do you investigate?
- What is data skew, and how do you handle it?
- When should you cache a DataFrame?

## Go deeper

- Spark documentation: [performance tuning](https://spark.apache.org/docs/latest/sql-performance-tuning.html)
  (including adaptive query execution), [pandas UDFs](https://spark.apache.org/docs/latest/api/python/user_guide/sql/arrow_pandas.html)
- [Databricks: comprehensive guide to optimise workloads](https://www.databricks.com/discover/pages/optimize-data-workloads-guide)
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/): modules on partitioning and the small-file
  problem, memory, caching and AQE, and UDFs
- [Azure Databricks best practices](https://github.com/Azure/AzureDatabricksBestPractices), Microsoft's guide
  (CC-BY-4.0)
