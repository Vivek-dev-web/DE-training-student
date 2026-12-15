# Day 39 concept notes: CI/CD for Databricks, Functions and infrastructure

*Week 8 · Deployment with Git and Azure DevOps* · Reading time about 12 minutes ·
[Slides](../../slides/week08/day39-ci-cd-for-databricks-functions-and-infrastructure.pdf) ·
[Lab](../../labs/day39/README.md)

Yesterday deployed Data Factory. Today deploys the rest of the platform from the same release: the Databricks
pipeline and job as a **bundle**, the Azure Function app through a **staging slot**, and the Azure resources
themselves with **Bicep**. Each uses a different tool, and all follow the same principles: everything as code,
validated before deployment, deployed by a service identity, identical across environments except for parameters.

## 1. Databricks bundles

A **bundle** describes Databricks resources (jobs, pipelines, their libraries, schedules and permissions) as YAML
files in the repository, deployed with the Databricks CLI. Databricks renamed the feature from **Databricks Asset
Bundles** to **Declarative Automation Bundles**; documentation and examples use both names.

```yaml
# databricks/databricks.yml
bundle: { name: cartwise }
include: [ resources/*.yml ]
targets:
  dev:  { mode: development, default: true, workspace: { host: https://adb-111.azuredatabricks.net } }
  test: { workspace: { host: https://adb-222.azuredatabricks.net },
          run_as: { service_principal_name: <test-sp-app-id> } }
  prod: { mode: production, workspace: { host: https://adb-333.azuredatabricks.net },
          run_as: { service_principal_name: <prod-sp-app-id> } }
```

```yaml
# databricks/resources/medallion.yml
resources:
  pipelines:
    cartwise_medallion:
      catalog: ${var.catalog}
      schema: silver
      libraries: [ { glob: { include: ../pipelines/** } } ]
  jobs:
    cartwise_daily:
      tasks:
        - task_key: medallion
          pipeline_task: { pipeline_id: "${resources.pipelines.cartwise_medallion.id}" }
        - task_key: summary
          depends_on: [ { task_key: medallion } ]
          python_wheel_task: { package_name: cartwise_transforms, entry_point: cartwise-summary }
```

Key ideas:

- **Targets** are environments. Each sets the workspace, variables (such as the catalog), and who the job runs as.
- **`mode: development`** prefixes resource names with your user name and pauses schedules, so several developers can
  deploy the same bundle to a shared workspace without colliding. **`mode: production`** enforces safer settings.
- **`run_as`** makes test and production jobs run as a **service principal**, not as the person who deployed them.
  Jobs that run as a person break when that person leaves, and have that person's permissions.
- **Artifacts**: the bundle builds the `cartwise_transforms` wheel and uploads it, so code and job definition always
  match.
- **References** such as `${resources.pipelines.cartwise_medallion.id}` connect resources without hard-coded IDs.

The three commands are the same on a laptop and in a pipeline:

```bash
databricks bundle validate -t test   # check configuration and permissions
databricks bundle deploy   -t test   # create or update everything
databricks bundle run      -t test cartwise_daily   # optional smoke test
```

In Azure DevOps the CLI authenticates through the Azure CLI task's service connection when `DATABRICKS_HOST` is set,
so no Databricks token is stored. Treat the jobs and pipelines in test and production as read-only in the UI: like
ADF, any manual change is overwritten by the next deployment.

## 2. Azure Functions with a staging slot

A function app can have **deployment slots**: a production slot and one or more others, such as `staging`, each a
live copy of the app with its own URL. The safe release pattern is:

1. **Deploy to the staging slot**, which serves no production traffic.
2. **Smoke test** the staging URL: call `validate` with a known file and check the answer.
3. **Swap** staging and production. The swap is near-instant, the new code is already warm, and the old version now
   sits in staging.
4. If something goes wrong, **swap back**: a rollback in seconds.

```yaml
- task: AzureFunctionApp@2
  inputs: { connectedServiceNameARM: sc-cartwise-test, appType: functionAppLinux,
            appName: func-cartwise-test, deployToSlotOrASE: true, slotName: staging,
            package: $(Pipeline.Workspace)/func/func.zip }
- script: curl -f -X POST -d @smoke.json "https://func-cartwise-test-staging.azurewebsites.net/api/validate?code=$(fnKey)"
- task: AzureAppServiceManage@0
  inputs: { azureSubscription: sc-cartwise-test, Action: Swap Slots, WebAppName: func-cartwise-test, ... }
```

Settings can be marked **slot-specific** so they stay with a slot during a swap, for example a setting that points
staging at test data. Slot support depends on the hosting plan, so check yours; where slots are not available, a
zip deployment followed by an immediate smoke test is the fallback. The package itself is built once in the Build
stage (`functions/build_package.sh` vendors the validator into it) and promoted unchanged.

## 3. Infrastructure with Bicep and what-if

The Bicep template from day 21 creates every Azure resource. In the release pipeline it runs first, because later
steps depend on what it creates:

```bash
az deployment group what-if -g rg-cartwise-test -f setup/azure_main.bicep -p setup/test.bicepparam
az deployment group create  -g rg-cartwise-test -f setup/azure_main.bicep -p setup/test.bicepparam
```

**What-if** shows what a deployment would do: resources to create, change or delete, property by property. It is the
infrastructure equivalent of a code diff. On an unchanged template it reports no changes, which is a good smoke test
of the pipeline itself. A what-if that unexpectedly shows deletions is a reason to stop.

Bicep deployments are **declarative and idempotent**: running the same template twice leaves the same result. The
default **incremental** mode never deletes resources that are not in the template; complete mode does, and is rarely
what you want for shared resource groups. **Deployment stacks** add managed deletion and protection for resources a
template owns, worth knowing for larger platforms.

For production, gate infrastructure changes behind an approval (day 40). Deleting a storage account is not reversible
the way swapping a slot is. Resource **locks** on critical resources add one more layer of protection.

## 4. Order of deployment

Within each environment, the release deploys in dependency order:

1. **Infrastructure** (Bicep): resources and role assignments.
2. **Snowflake** change scripts (day 40).
3. **ADF** factory content (day 38).
4. **Databricks** bundle.
5. **Function app**.
6. **dbt build**.
7. **Smoke test**: run the daily pipeline, or part of it, and check results.

The course's `pipelines/templates/deploy-env.yml` implements this sequence once and is used for both test and
production, with only parameters changing. Writing the steps once is what guarantees that production is deployed
exactly the way test was.

## Common mistakes

- Production jobs running as a person instead of a service principal.
- Editing deployed jobs in the Databricks UI.
- Deploying functions straight to production with no smoke test.
- Skipping what-if, or ignoring unexpected deletions in it.
- Infrastructure deployed by hand and code by pipeline, so environments drift.
- Separate, slightly different deployment scripts for test and production.

## Check your understanding

1. What does a bundle target define?
2. Why do test and production jobs use `run_as` with a service principal?
3. How does a staging slot make function releases safer?
4. What does Bicep what-if show?
5. Why is infrastructure deployed before the factory and the bundle?

<details><summary>Answers</summary>

1. The workspace, variables, mode and identity for one environment.
2. So jobs keep working when people leave and have only the permissions the service principal is given.
3. New code is deployed and tested in a slot without traffic, then swapped in; swapping back is a fast rollback.
4. The resources a deployment would create, change or delete, property by property.
5. Later steps depend on the resources and role assignments it creates.

</details>

## Interview questions

- How do you deploy Databricks jobs and pipelines across environments?
- How would you release an Azure Function with minimal risk?
- How do you manage infrastructure changes safely in a CI/CD pipeline?

## Go deeper

- Azure Databricks: [bundles overview](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/),
  [bundle deployment modes](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/deployment-modes),
  [CI/CD with Azure DevOps](https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops)
- Microsoft Learn: [Azure Functions deployment slots](https://learn.microsoft.com/en-us/azure/azure-functions/functions-deployment-slots),
  [Bicep what-if](https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deploy-what-if)
- [Azure Databricks DevOps](https://github.com/AdamPaternostro/Azure-Databricks-Dev-Ops) by Adam Paternostro
