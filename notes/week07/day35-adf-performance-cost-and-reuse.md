# Day 35 concept notes: ADF performance, cost and reuse

*Week 7 · ADF advanced features and integration* · Reading time about 11 minutes ·
[Slides](../../slides/week07/day35-adf-performance-cost-and-reuse.pdf) · [Lab](../../labs/day35/README.md)

The daily run works and is monitored. The last ADF day makes it faster and cheaper, packages what you built so
other teams can reuse it, and looks ahead to Data Factory in Microsoft Fabric. As on day 19, the method matters more
than any single setting: measure, change one thing, measure again.

## 1. Where the time goes

Before tuning, find the slow part. For each pipeline run, ADF shows every activity's duration, and for Copy
activities a breakdown: queue time, pre-copy script, time to first byte, transfer and the throughput achieved. The
run's **consumption** view shows activity runs, DIU-hours and data flow vCore-hours, which is what you pay for.

Typical findings:

- A Copy spends most of its time waiting for the **source** (a slow query or an overloaded database). More DIUs do
  nothing; fix the query or partition the read.
- Many small activities in a loop, each with start-up overhead, add up to minutes of orchestration.
- A data flow spends more time **starting its cluster** than processing data.
- Thousands of **tiny files** make every copy and read slow.

## 2. Tuning copies

| Lever | When it helps |
| --- | --- |
| DIUs | Large single files or tables; check the DIUs a copy actually used first |
| Parallel copies | Many files or partitions read and written at once |
| Dynamic range partitioning | One large SQL table split into ranges on a column and read in parallel |
| Binary copy | Moving files unchanged, without parsing their contents |
| Fewer, larger files | Thousands of small files are slow in ADF and everywhere downstream |
| Staged copy | Some sinks need it, and it can help across slow networks |

Every lever has a cost: more DIUs cost more per hour (though a faster copy may cost about the same in total), and
more parallelism puts more load on the source. Tune for the window you need to meet, not for the fastest possible
copy.

**Binary copy** deserves a mention because it is often overlooked. When files only need to move from landing to
bronze unchanged, copying them as binary skips parsing and schema mapping entirely, and the next layer parses them
once.

## 3. Data flow cost

Mapping data flows bill Spark vCore-hours, including cluster start-up:

- **Cluster size**: start with a small general-purpose cluster and scale up only if the monitoring view shows a
  stage that is slow because of compute.
- **Time to live (TTL)**: a TTL keeps the cluster warm after a data flow, so the next data flow in the same run
  starts in seconds instead of minutes. It costs while idle, so set it to cover the gap between data flows in a
  run, not hours.
- **Sequence data flows** in one pipeline on the same integration runtime so they reuse one warm cluster.
- **Partitioning**: data flows choose partitioning automatically; override it only where the monitor shows skew.

The biggest saving is often architectural: if a transformation could be a dbt model or a step in a Databricks job
that already runs, it may not need a data flow at all.

## 4. Reading cost per run

Cost becomes manageable when it is visible per run and per pipeline:

- The run's consumption numbers (activity runs, DIU-hours, vCore-hours) multiplied by current prices give the cost
  of one run.
- **Azure Cost Management** shows the factory's total over time; tagging resources by project and environment lets
  you split it.
- Comparing before and after on the same data (10x Cartwise in the lab) proves which changes paid off. Recording
  your own before-and-after table is part of graded lab 6.

## 5. Reuse: global parameters

**Global parameters** are factory-wide constants, such as the environment name, the lake account or the function
app name:

```
Manage > Global parameters
  env          : dev
  lake_account : st<you>devcartwise

Dataset URL: @concat('https://', pipeline().globalParameters.lake_account, '.dfs.core.windows.net/')
```

They remove hard-coded environment values from pipelines and datasets. During deployment (day 38) the release
pipeline overrides them per environment, so the same JSON runs in dev, test and production with different values.
Keep secrets out of global parameters: they are visible in the factory and in Git.

## 6. Reuse: templates and child pipelines

- **Child pipelines**, such as `pl_load_one`, keep each piece of logic in one place and are called by many parents
  with parameters. This is the most important reuse mechanism, and you already use it.
- **Pipeline templates**: a pipeline can be saved as a template and shared with other factories or teams, so the
  generic loader becomes a starting point rather than something rebuilt each time.
- **Microsoft's template gallery** includes common patterns such as bulk copy from a control table and incremental
  copy, useful for comparing with your own designs.

Reuse is the multiplier on everything you built this week. A metadata-driven loader with validation, auditing,
error handling and alerts, packaged as a template, turns a new project's ingestion from weeks of work into days.

## 7. From ADF to Data Factory in Fabric

Microsoft Fabric includes its own Data Factory experience, covered in week 10. The mapping:

| ADF today | In Fabric |
| --- | --- |
| Pipelines and activities | Fabric pipelines, very similar |
| Mapping data flows | Dataflow Gen2 (Power Query), a different engine and authoring style |
| Integration runtimes | Connections, and on-premises data gateways for private data |
| Managed Airflow (Workflow Orchestration Manager) | Apache Airflow jobs in Fabric |
| ARM-template CI/CD | Git integration and deployment pipelines |

ADF has no announced retirement, and many organisations will run both for years. Fabric is where new features tend
to land first. Pipelines built with clean patterns (parameters, control tables, child pipelines) move across with the
least friction; heavy use of mapping data flows needs the most rework.

## 8. Graded lab 6

Graded lab 6 checks the week as a whole: the master pipeline runs end to end on a new day, a forced failure produces
an alert and an audit row, tuning is measured with consumption numbers, and environment values live in global
parameters with the loader saved as a template.

## Common mistakes

- Raising DIUs without checking whether the source is the bottleneck.
- Parsing files that only need to be moved.
- Long TTLs on data flow clusters that sit idle for hours.
- Hard-coded environment values in datasets.
- Secrets in global parameters.
- Copy-pasting pipelines instead of calling child pipelines.
- Tuning without recording before-and-after numbers.

## Check your understanding

1. A copy spends 90% of its time before the first byte arrives. What is the likely bottleneck?
2. When is binary copy the right choice?
3. What does a data flow TTL trade off?
4. Why should environment values be global parameters?
5. Which ADF features need the most rework when moving to Fabric?

<details><summary>Answers</summary>

1. The source: a slow query or an overloaded database.
2. When files move unchanged, with no need to read their contents.
3. Faster starts for the next data flow against paying for an idle cluster.
4. So the same pipeline JSON runs in every environment, with values overridden at deployment.
5. Mapping data flows, which become Dataflow Gen2 with a different engine.

</details>

## Interview questions

- How would you reduce the run time and cost of an ADF pipeline?
- How do you make ADF pipelines reusable across projects and environments?
- What changes when moving from Azure Data Factory to Data Factory in Fabric?

## Go deeper

- Microsoft Learn: [Copy activity performance and scalability](https://learn.microsoft.com/en-us/azure/data-factory/copy-activity-performance),
  [plan and manage ADF costs](https://learn.microsoft.com/en-us/azure/data-factory/plan-manage-costs),
  [global parameters](https://learn.microsoft.com/en-us/azure/data-factory/author-global-parameters),
  [templates](https://learn.microsoft.com/en-us/azure/data-factory/solution-templates-introduction),
  [Data Factory in Fabric compared with ADF](https://learn.microsoft.com/en-us/fabric/data-factory/compare-fabric-data-factory-and-azure-data-factory)
- [Azure Data Factory samples](https://github.com/Azure/Azure-DataFactory), Microsoft's repository of templates
  and samples
