# Day 34: Monitoring, alerting and error handling

*Week 7 · ADF advanced features and integration · Day 34* · [Slides (PDF)](../../slides/week07/day34-monitoring-alerting-and-error-handling.pdf) · [Concept notes](../../notes/week07/day34-monitoring-alerting-and-error-handling.md)

Know a pipeline failed before the business does, and know why, from logs, alerts and audit tables.

## Objectives

- Use success, failure, completion and skipped paths
- Set retries and timeouts sensibly
- Send ADF logs to Log Analytics and query them with KQL
- Alert on failures
- Write errors to an audit table

## Lab: Error handling and alerting for the daily run

Time: about 2 hours.

1. Add try/catch with audit rows to pl_load_one
2. Set retries and timeouts on every copy and Databricks activity
3. Create a diagnostic setting to a Log Analytics workspace (resource-specific tables)
4. Write KQL for failed runs and run-duration trends; save a workbook
5. Create an alert rule and action group
6. Force a failure and collect the evidence

### Done when

- [ ] Failure logged, alerted and visible in KQL
- [ ] Workbook saved
- [ ] Run still shows Failed

## Checkpoint: Evidence to collect

| Where | What you should see |
| --- | --- |
| dbo.etl_audit | A FAILED row with the error text |
| Teams or email | Message naming the pipeline and run ID |
| Log Analytics | The run in ADFPipelineRun with Status Failed |
| ADF monitor | pl_daily red, with the Fail message |

## Reference: today's demo (Force a failure and catch it)

```
1  Rename landing/stores.csv to stores_missing.csv
2  Trigger pl_daily
3  cp_load fails -> audit row FAILED -> Teams message -> run ends Failed
4  Azure Monitor alert email arrives within a few minutes
5  KQL in Log Analytics shows the failed run with its RunId
```

## Code in this repo

- [`setup/azure_main.bicep`](../../setup/azure_main.bicep)
- [`adf/`](../../adf/)

Previous: [Day 33](../day33/README.md) · Next: [Day 35](../day35/README.md)
