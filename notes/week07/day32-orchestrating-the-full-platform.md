# Day 32 concept notes: Orchestrating the full platform

*Week 7 · ADF advanced features and integration* · Reading time about 12 minutes ·
[Slides](../../slides/week07/day32-orchestrating-the-full-platform.pdf) · [Lab](../../labs/day32/README.md)

You now have pieces on four platforms: ingestion in ADF, a lakehouse pipeline in Databricks, a warehouse in
Snowflake, and dbt models. Today they become one daily run, started by one trigger, with one run ID you can follow
through every tool. Being able to answer "what happened to last night's run, everywhere?" is what separates a
platform from a collection of jobs.

## 1. The daily run

```
pl_daily (ADF, tumbling window, one run per day)
  1  pl_master              ingest all sources to bronze             (day 28)
  2  Databricks Job         Lakeflow pipeline: bronze -> silver -> gold  (day 24)
  3  Copy to Snowflake      silver Parquet -> RAW.CARTWISE (staged copy)
     or Snowpipe            auto-ingest as files land
  4  dbt build              Snowflake marts                          (day 15)
  5  Azure Function         post a run summary to Teams              (day 29)
  run_id = @{pipeline().RunId} passed to every step
```

ADF is the **outer orchestrator**: it owns the schedule, the order across systems, retries at the system level and
the overall success or failure. Each platform keeps its own internal orchestration: Databricks runs its pipeline's
tables in dependency order, dbt runs its models in DAG order. Layered orchestration like this keeps each tool doing
what it is good at and keeps the master pipeline short.

Design the dependency conditions on purpose. Transformation should run only if ingestion **succeeded**; the
notification should run whatever happened (**completed**), so failures are announced too.

## 2. Running Databricks from ADF

The **Databricks Job activity** runs a job that already exists in the workspace, the `cartwise_daily` job from day 24
deployed by the bundle, and passes parameters to it:

```
Activity: Databricks Job
  linked service : ls_databricks   (authenticated with the factory's managed identity)
  job            : cartwise_daily
  parameters     : run_id   = @{pipeline().RunId}
                   run_date = @{pipeline().parameters.window_start}
```

Running a job rather than a notebook keeps the definition of the Databricks work in Databricks (and in the bundle
in Git), with its own retries, task graph and history. ADF only says when. The older Notebook activity runs a
single notebook on a new job cluster; it still works, but it splits the workload definition across two tools.

The factory's managed identity must be allowed to use the workspace and run the job. Granting that to an identity
instead of storing a personal access token in ADF is the same "no secrets" rule as day 26.

## 3. Getting data into Snowflake

Two patterns, each with its place.

**Push with ADF: staged copy plus MERGE.** ADF's Snowflake connector writes through a staging area in Blob storage,
because Snowflake loads files rather than row-by-row inserts. The copy lands silver data in a staging table, then a
Script activity on Snowflake merges it into the target:

```
Copy  cp_silver_to_snowflake
  source : Parquet  silver/orders/order_date=@{run_date}/
  sink   : Snowflake RAW.CARTWISE.ORDERS_STAGE
  enableStaging : true   (interim Blob storage)
Script on Snowflake:  MERGE INTO raw.cartwise.orders USING raw.cartwise.orders_stage ...
```

Authenticate with a **key pair** whose private key lives in Key Vault, not a password. This pattern suits scheduled
batches where ADF should control timing and see the row counts.

**Pull with Snowpipe: auto-ingest.** Snowflake can watch an ADLS container itself:

- A **storage integration** creates an identity for Snowflake in your Entra tenant, which you grant read access on
  the container. No keys are exchanged.
- A **notification integration** connects Snowflake to an Azure Storage queue that receives Event Grid
  "blob created" events.
- An **external stage** points at the container through the storage integration.
- A **pipe** with `AUTO_INGEST = TRUE` runs a `COPY INTO` for each new file as the notification arrives.

Snowpipe uses serverless Snowflake compute and loads files within about a minute of landing, with the same load
metadata as day 9, so each file loads once. It suits continuous feeds such as clickstream. The trade-off is that
loading happens outside the master pipeline, so the daily run must check that expected files have loaded (for
example with `COPY_HISTORY`) before dbt builds on them.

## 4. Where to run dbt

dbt is a command-line tool, so something has to run it:

| Option | How | Trade-off |
| --- | --- | --- |
| Databricks job dbt task | A job task runs `dbt build` from the repo | Easy if Databricks is already in the run |
| Container | An Azure Container Apps job started by ADF | Works with any adapter, more to set up |
| dbt platform (dbt Cloud) | ADF calls its API with a Web activity | Managed scheduler and UI, paid |
| Azure DevOps pipeline | Triggered by ADF | Good for CI, awkward for daily production runs |

The course runs dbt as a Databricks job task, which keeps it inside a job ADF already calls. Whatever you choose,
the dbt run must fail the orchestration when a test with `error` severity fails, and its logs and artifacts must be
kept somewhere you can find them.

## 5. One run ID everywhere

When the business reports wrong numbers, you need to follow one run across four tools. The technique is simple:
take ADF's `@{pipeline().RunId}` and pass it to everything.

- **Databricks**: as a job parameter, visible on the job run page and available to code.
- **Snowflake**: as the session `QUERY_TAG`, so every query in the run is tagged and searchable in `QUERY_HISTORY`.
  dbt can set query tags too.
- **Audit tables and logs**: as a column in `dbo.etl_audit` and in every log message.
- **Notifications**: in the Teams message, so the alert links straight to the evidence.

```sql
SELECT query_text, query_tag FROM snowflake.account_usage.query_history
WHERE query_tag = '7f3c…' ORDER BY start_time;
```

`ACCOUNT_USAGE` views can lag by up to about 45 minutes; `INFORMATION_SCHEMA.QUERY_HISTORY` is immediate for recent
queries. This idea, a **correlation ID**, comes from distributed systems engineering, and it costs almost nothing
to add at the start. Retrofitting it after an incident is much harder.

## 6. Orchestrator choices

ADF is the orchestrator here because the platform is on Azure and ADF reaches every system. Other teams use Apache
Airflow (available in ADF and Fabric as a managed service), Databricks Jobs with external tasks, or dbt's scheduler.
The design principles are the same in each: one owner of the end-to-end schedule, clear dependencies, idempotent
steps, failures that stop downstream work and alert people, and a run ID that ties it all together.

## Common mistakes

- Defining Databricks work inside ADF instead of calling a job.
- Personal access tokens or passwords in linked services.
- Building dbt on Snowflake before checking that Snowpipe has loaded the day's files.
- Notifications only on success, so failures are silent.
- No correlation ID, so investigating a bad run means matching timestamps by hand.
- One giant pipeline instead of layered orchestration.

## Check your understanding

1. What does ADF own in the daily run, and what does each platform own?
2. Why call a Databricks job rather than a notebook?
3. What are the four Snowflake objects behind Snowpipe auto-ingest from ADLS?
4. When would you choose a staged copy over Snowpipe?
5. How do you find all Snowflake queries from one ADF run?

<details><summary>Answers</summary>

1. ADF owns the schedule and cross-system order; each platform orchestrates its own internal steps.
2. The job's definition, retries and history stay in Databricks and its bundle; ADF only triggers it.
3. A storage integration, a notification integration, an external stage and a pipe.
4. When the orchestrator must control timing and see row counts, typically for scheduled batches.
5. Set the run ID as the query tag and filter query history on it.

</details>

## Interview questions

- How would you orchestrate a pipeline that spans ADF, Databricks and Snowflake?
- Compare pushing data into Snowflake with ADF and pulling it with Snowpipe.
- How do you trace a single pipeline run across several systems?

## Go deeper

- Microsoft Learn: [run a Databricks job from ADF](https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job),
  [Snowflake connector in ADF](https://learn.microsoft.com/en-us/azure/data-factory/connector-snowflake)
- Snowflake documentation: [automating Snowpipe for Azure Blob Storage](https://docs.snowflake.com/en/user-guide/data-load-snowpipe-auto-azure),
  [configuring an Azure storage integration](https://docs.snowflake.com/en/user-guide/data-load-azure-config)
- [dbt: about deployment options](https://docs.getdbt.com/docs/deploy/deployments)
- [Football data engineering](https://github.com/airscholar/FootballDataEngineering), an end-to-end Azure
  example project
