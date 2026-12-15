# Day 39: CI/CD for Databricks, Functions and infrastructure

*Week 8 · Deployment with Git and Azure DevOps · Day 39* · [Slides (PDF)](../../slides/week08/day39-ci-cd-for-databricks-functions-and-infrastructure.pdf) · [Concept notes](../../notes/week08/day39-ci-cd-for-databricks-functions-and-infrastructure.md)

Deploy the lakehouse code, the function app and the Azure resources themselves from one pipeline.

## Objectives

- Describe jobs and pipelines as a bundle
- Deploy a bundle to dev, test and prod targets
- Deploy an Azure Function with a staging slot
- Deploy Bicep with a what-if check

## Lab: One pipeline for three kinds of deployment

Time: about 2 hours.

1. Move the day 24 pipeline and job into a bundle; validate it locally
2. Create a test Databricks workspace (or reuse dev with a test catalog) and a service principal
3. Add a stage that runs bicep what-if, then deploy
4. Add a stage that deploys the bundle to test and runs the job
5. Add a stage that deploys the function app
6. Merge a change to each and watch all three reach test

### Done when

- [ ] Bundle validates and deploys
- [ ] Job runs green in test
- [ ] what-if output in the pipeline log

## Checkpoint: Checkpoint

| Check | Expected |
| --- | --- |
| databricks bundle validate -t test | Validation OK |
| Job cartwise_daily in test | Runs as the service principal |
| Bicep what-if on an unchanged template | No changes |

## Reference: today's demo (Bundle deploy to test)

```
$ databricks bundle deploy -t test
Uploading cartwise_transforms-0.1.0-py3-none-any.whl...
Deploying resources...
Deployment complete!
$ databricks bundle run -t test cartwise_daily
Run URL: https://adb-222.azuredatabricks.net/#job/…/run/…
TERMINATED SUCCESS
```

## Code in this repo

- [`pipelines/release.yml`](../../pipelines/release.yml)
- [`pipelines/templates/`](../../pipelines/templates/)
- [`build/`](../../build/)
- [`adf-config/`](../../adf-config/)
- [`snowflake/`](../../snowflake/)

Previous: [Day 38](../day38/README.md) · Next: [Day 40](../day40/README.md)
