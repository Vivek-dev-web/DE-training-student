# Day 16 concept notes: Spark architecture

*Week 4 · PySpark* · Reading time about 12 minutes ·
[Slides](../../slides/week04/day16-spark-architecture.pdf) · [Lab](../../labs/day16/README.md)

On day 3 you saw where pandas stops: one machine's memory and one CPU core. Apache Spark is the most widely used
answer to that limit. It runs one program across many machines, and the same code runs on your laptop, on
Databricks next week and on Fabric in week 10. Today is about how Spark thinks, because almost every Spark
performance problem comes from not knowing what happens underneath a few lines of DataFrame code.

## 1. Why Spark

**Distributed.** Spark splits data into pieces called **partitions** and processes them in parallel on many
cores across many machines. Twice the machines can process roughly twice the data in the same time, as long as
the work divides well.

**In memory where it can.** Older systems such as Hadoop MapReduce wrote intermediate results to disk between
every step. Spark keeps them in memory when it can, which makes multi-step and repeated work much faster.

**One engine, many workloads.** Batch transformations, SQL, streaming and machine learning all use the same
DataFrame API and the same optimiser. A team learns one tool, not four.

Spark is not always the right tool. For data that fits comfortably on one machine, pandas, DuckDB or a warehouse
query is usually simpler and often faster: Spark has real start-up and coordination overhead. Spark earns its
keep when data is large, when work must run in parallel, or when the platform (Databricks, Fabric) is built
around it.

## 2. Who does what

| Part | Job |
| --- | --- |
| **Driver** | Runs your program, builds and optimises the plan, schedules tasks, collects results |
| **Executor** | A worker process that runs tasks and holds cached data |
| **Partition** | One slice of the data, processed by one task at a time |
| **Task** | One unit of work on one partition |
| **Stage** | A group of tasks that can run without moving data between executors |
| **Job** | Everything one action triggers |
| **Cluster manager** | Starts executors on machines (Databricks manages this for you) |

The driver is the brain and the executors are the hands. Your Python code runs on the driver; the data never
passes through it unless you ask for it, for example with `collect()`. That is why collecting a large DataFrame
crashes the driver: you asked one machine to hold what the whole cluster was spreading out.

On a laptop, `master("local[*]")` runs the driver and a single executor in one process, with one worker thread
per CPU core. The concepts are identical to a cluster; only the scale differs.

## 3. Starting Spark locally

```python
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("cartwise")
    .master("local[*]")
    .config("spark.sql.shuffle.partitions", "8")
    .getOrCreate()
)
```

The **SparkSession** is your entry point to everything: reading data, running SQL, setting configuration. PySpark
needs a Java runtime (17 or 21 for current versions), because Spark itself runs on the JVM and Python talks to it.

`spark.sql.shuffle.partitions` sets how many partitions Spark creates after a shuffle. The default is 200,
designed for clusters; on a laptop with eight cores, 200 tiny tasks add overhead, so the course uses 8. Day 19
shows how adaptive query execution tunes this automatically.

## 4. Transformations, actions and laziness

Spark operations are of two kinds.

**Transformations** describe a new DataFrame from an existing one: `filter`, `select`, `withColumn`, `groupBy`,
`join`. They return immediately and do no work. Spark only records them in a plan.

**Actions** ask for a result: `count`, `show`, `collect`, `write`. Only an action makes Spark execute the plan.

```python
orders = spark.read.csv("data/cartwise_data/orders/*.csv", header=True, inferSchema=True)
completed = orders.filter("order_status = 'Completed'")      # no work yet
by_channel = completed.groupBy("channel").count()             # still none
by_channel.show()                                             # now it runs
by_channel.explain()                                          # the physical plan
```

Laziness is what lets Spark optimise. Before running anything, the **Catalyst optimiser** sees the whole plan and
rewrites it: pushing filters down to the file reader so fewer rows are read, reading only the columns that are
used, choosing join strategies and combining steps. You write what you want; Spark decides how.

Laziness has two practical consequences. Errors in a transformation (a misspelt column, say) may only appear when
an action runs, possibly many lines later. And every action re-runs the plan from the start unless you cache
(day 19), so calling `count()` after each line "to check" can multiply run time.

## 5. Narrow and wide transformations

This is the most important idea for Spark performance.

**Narrow transformations** need only the rows in one partition: `filter`, `select`, `withColumn`. Each task works
on its own partition and nothing moves between executors. Spark chains narrow steps together in one stage.

**Wide transformations** need rows from many partitions together: `groupBy`, `join` (unless one side is
broadcast), `distinct`, `orderBy`. To count orders by channel, all the `Store` rows from every partition must
meet in one place. Spark does that with a **shuffle**: every executor writes its rows out, sorted by destination,
and the next stage's tasks read the pieces they need over the network.

A shuffle is the boundary between stages, and it is expensive: data is serialised, written to disk, sent over the
network and read back. Most of Spark tuning (day 19) is having fewer shuffles, moving less data through them and
keeping their partitions evenly sized.

## 6. Reading the Spark UI

While a session runs, the **Spark UI** at `http://localhost:4040` shows what really happened:

- **Jobs**: one per action, with its stages and duration.
- **Stages**: each stage's tasks, how long each took and how much data it read, wrote and shuffled. A stage where
  one task takes far longer than the others points to skew (day 19).
- **SQL / DataFrame**: the query plan as a diagram. An **Exchange** node is a shuffle.
- **Storage**: what is cached and how much memory it uses.
- **Executors**: memory, cores and garbage collection per executor.

Count orders by channel over 90 daily files and you see two stages. The first has one task per input split and
does the reading, filtering and a partial count on each partition. The second reads the shuffled partial results
and combines them. Learning to predict that shape from the code, and then confirm it in the UI, is the skill
this day builds. Databricks shows the same UI, so the habit transfers directly.

## Common mistakes

- Using Spark for small data that pandas or SQL would handle in seconds.
- Calling `collect()` or `toPandas()` on large DataFrames.
- Adding `count()` after every step to "check", re-running the whole plan each time.
- Leaving 200 shuffle partitions for tiny local data.
- Blaming Spark for slowness without looking at the stages in the UI.
- Forgetting that transformations are lazy, then being surprised where an error appears.

## Check your understanding

1. What runs on the driver, and what runs on executors?
2. Why does `filter` not start a new stage while `groupBy` does?
3. When does Spark read the files in `spark.read.csv(...)`?
4. What does an Exchange node in the plan mean?
5. Why is `collect()` dangerous on a large DataFrame?

<details><summary>Answers</summary>

1. Your program, planning and scheduling run on the driver; tasks on partitions run on executors.
2. `filter` is narrow and works partition by partition; `groupBy` is wide and needs a shuffle.
3. When an action needs the data (with `inferSchema`, also once up front to guess types).
4. A shuffle: data is redistributed between executors.
5. It brings every row to the driver, which may run out of memory.

</details>

## Interview questions

- Explain Spark's architecture: driver, executors, stages and tasks.
- What is the difference between a transformation and an action? Why is Spark lazy?
- What is a shuffle, and why is it expensive?

## Go deeper

- Apache Spark documentation: [cluster mode overview](https://spark.apache.org/docs/latest/cluster-overview.html),
  [PySpark getting started](https://spark.apache.org/docs/latest/api/python/getting_started/index.html),
  [monitoring and the web UI](https://spark.apache.org/docs/latest/web-ui.html)
- [DE Mastery, Apache Spark track](https://adavoudi.info/de-mastery/) by Alireza Davoudi: free modules on Spark
  architecture, lazy evaluation and the DAG, and the physical plan
- [Learning Apache Spark](https://github.com/MingChen0919/learning-apache-spark), 70+ notebooks of PySpark
  examples (MIT)
- [Spark with Python](https://github.com/tirthajyoti/Spark-with-Python), notebooks covering the basics (MIT)
