# Day 34 concept notes: Monitoring, alerting and error handling

*Week 7 · ADF advanced features and integration* · Reading time about 12 minutes ·
[Slides](../../slides/week07/day34-monitoring-alerting-and-error-handling.pdf) · [Lab](../../labs/day34/README.md)

Every pipeline fails eventually: a partner sends no file, a database is down for maintenance, a credential expires.
What matters is that **you** find out first, that you can see why within minutes, and that the failure did not
quietly produce wrong numbers. Today covers error handling inside pipelines, logs and queries in Log Analytics, and
alerts that reach people.

## 1. Dependency conditions and the false green

Every ADF activity connects to the next with a condition:

| Condition | Next activity runs when the previous one |
| --- | --- |
| Succeeded | Succeeded |
| Failed | Failed |
| Completed | Finished, either way |
| Skipped | Did not run |

The trap is how ADF decides a pipeline's final status. Roughly, a pipeline fails only if a **leaf** activity (one
with nothing after it) fails. Add a *Failed* path that writes an audit row, and that audit activity succeeds, so the
pipeline can finish green even though the copy failed. Monitoring then shows everything healthy while data is
missing: a **false green**, worse than a visible failure.

The fix is deliberate: after logging and alerting on the failure path, end with a **Fail activity** that carries
the original error. The run stays red, and the error is preserved.

## 2. The try/catch pattern

```
cp_load  --Succeeded-->  sp_audit_success
   |
   +------Failed----->  sp_audit_error  -->  af_notify (Teams)
                          -->  Fail "Load failed: @{activity('cp_load').error.message}"

retry: 2    retryIntervalInSeconds: 120    timeout: 0.01:00:00 (1 hour)
```

- **Retries** absorb transient failures: throttling, brief network errors, a database failover. Two or three
  retries with a pause between them clear most of these. They do not fix logic errors, missing files or bad
  credentials, which fail every attempt, so do not set retries high.
- **Timeouts** stop a stuck activity from running for days. The default activity timeout is very long, so set a
  realistic one on every copy and job activity, based on normal run times with headroom.
- **Fail activity** with an error code and message keeps the run red and gives operators a readable reason.
- **Audit rows** on both paths (day 28) record what happened in a table the business can query.

Error messages can contain quotes that break SQL built with expressions. Escape them
(`replace(activity('cp_load').error.message, '''', '''''')`) or pass values as stored procedure parameters.

## 3. Logs in Log Analytics

ADF's monitoring screens are good for looking at one run, but they keep history for a limited time (45 days) and
cannot answer questions across many runs. Send the factory's logs to a **Log Analytics workspace** with a
**diagnostic setting**:

- Choose pipeline runs, activity runs and trigger runs.
- Choose **resource-specific** tables (`ADFPipelineRun`, `ADFActivityRun`, `ADFTriggerRun`), which are easier to
  query than the single legacy table.
- Retention is set on the workspace, so you decide how long history is kept.

Logs are queried with **KQL** (Kusto Query Language), which reads as a pipeline of steps from top to bottom:

```kql
ADFPipelineRun
| where TimeGenerated > ago(7d)
| where Status == "Failed"
| project TimeGenerated, PipelineName, RunId, FailureType
| order by TimeGenerated desc

ADFPipelineRun
| where Status == "Succeeded"
| summarize avg_min = avg(datetime_diff('minute', End, Start)) by PipelineName, bin(TimeGenerated, 1d)
```

The second query shows a different kind of signal: run-duration **trends**. A daily run that creeps from 20 to 60
minutes over a month has not failed yet, and catching the trend early is much cheaper than fixing a missed SLA.
Save useful queries in a **workbook**, a dashboard of KQL results that operators can open every morning. Expect a
delay of several minutes before diagnostic logs appear.

The same workspace can collect logs from Databricks, Functions (through Application Insights), Key Vault and
storage, so one query language covers the whole platform. KQL appears again in week 10 for Fabric's Real-Time
Intelligence.

## 4. Alerts that reach people

**Azure Monitor alerts** turn signals into notifications:

| Type | Fires on | Use for |
| --- | --- | --- |
| Metric alert | A platform metric, such as *failed pipeline runs > 0* | Quick, broad coverage per factory |
| Log alert | The result of a KQL query, evaluated on a schedule | Precise rules: only `pl_daily`, only after retries, duration above a threshold |

An alert sends to an **action group**: email, SMS, push, a webhook, or a Logic App that posts to Teams. Good
alerting follows a few principles:

- **Alert on symptoms people care about** (the daily run failed, data is late) rather than every activity hiccup.
- **Include context**: pipeline name, run ID, error, and a link to the run. An alert that says only "failure" wastes
  the first ten minutes of every incident.
- **Avoid noise.** Alerts that fire constantly get muted, and then the real one is missed. Tune thresholds and
  route warnings and failures differently.
- **Make someone responsible**: every alert has an owner and a written first response.

## 5. Audit tables and data freshness

Technical monitoring answers "did the pipeline run?". The business asks "is the data right and up to date?". The
audit table from day 28 bridges the two: it records per source and per run whether it succeeded, how many rows moved
and any error. A simple status page or Power BI report on it lets analysts check freshness themselves.

Data **freshness** and **volume** checks catch problems that never raise an error: a source that sends an empty file
every day "succeeds" forever. Comparing each run's row count with recent averages, as dbt source freshness and
Lakeflow expectations do on their platforms, turns silent failures into visible ones.

## 6. When it fails: a short runbook

1. Find the run: alert, run ID, ADF monitor.
2. Read the error on the failing activity: source, sink or logic?
3. Check whether it is transient (retry succeeded later?) or persistent.
4. Fix the cause, then **rerun only the failed window** (tumbling window rerun, or rerun from failed activity).
5. Confirm downstream data with the audit table and row counts.
6. Write down what happened and what will stop it recurring.

## Common mistakes

- Failure paths that leave the pipeline green.
- High retry counts on errors that can never succeed.
- No timeouts, so stuck activities run for days.
- Relying on ADF's run history instead of a Log Analytics workspace.
- Alerts with no context, or so many alerts that people ignore them.
- Monitoring only failures, never durations, freshness or volumes.

## Check your understanding

1. How can a pipeline with a failed copy finish as succeeded?
2. Which failures do retries fix, and which do they not?
3. Why send ADF logs to Log Analytics?
4. When would you use a log alert instead of a metric alert?
5. Give an example of a silent failure that error-based monitoring misses.

<details><summary>Answers</summary>

1. A *Failed* path activity (such as an audit write) succeeds and becomes the leaf, so the pipeline is green.
2. Transient issues such as throttling or brief outages; not logic errors, missing files or bad credentials.
3. Longer retention and KQL queries across many runs, plus one place for logs from all platform services.
4. When the rule needs precision: specific pipelines, conditions after retries, or durations.
5. A source that delivers an empty file every day, so every run succeeds with zero rows.

</details>

## Interview questions

- How do you implement error handling and alerting in ADF?
- What would you monitor for a daily data pipeline, beyond failures?
- Walk me through how you would respond to a failed overnight load.

## Go deeper

- Microsoft Learn: [pipeline failure and error handling](https://learn.microsoft.com/en-us/azure/data-factory/tutorial-pipeline-failure-error-handling),
  [monitor ADF with Azure Monitor](https://learn.microsoft.com/en-us/azure/data-factory/monitor-using-azure-monitor),
  [Kusto Query Language overview](https://learn.microsoft.com/en-us/kusto/query/),
  [Azure Monitor alerts overview](https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-overview)
- [Google SRE book: monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/),
  free, and the source of the "alert on symptoms" principle
