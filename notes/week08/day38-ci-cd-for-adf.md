# Day 38 concept notes: CI/CD for ADF

*Week 8 · Deployment with Git and Azure DevOps* · Reading time about 11 minutes ·
[Slides](../../slides/week08/day38-ci-cd-for-adf.pdf) · [Lab](../../labs/day38/README.md)

Data Factory has its own deployment model, and it trips up many teams: factories are edited in a browser, stored as
JSON in Git, but deployed as ARM templates. Today you automate it: build the factory from `main` in a pipeline,
deploy it to a test factory with test settings, and handle triggers so deployments do not fail or leave pipelines
running against the wrong data.

## 1. How ADF deployment works

| Factory | Git | Changed by |
| --- | --- | --- |
| Dev | Connected (collaboration branch `main`) | People: build and debug on feature branches, merge by pull request |
| Test | Not connected | Only the release pipeline |
| Prod | Not connected | Only the release pipeline, after approval |

In the dev factory, the repository holds every pipeline, dataset, linked service and trigger as JSON. To deploy, that
JSON is converted into an **ARM template** (Azure Resource Manager's deployment format) plus a **parameters file**,
and the template is deployed to the test or production factory.

Historically the conversion happened when someone clicked **Publish** in ADF Studio, which wrote the templates to an
`adf_publish` branch. That manual step is easy to forget and impossible to review. The modern approach is
**automated publish**: a pipeline builds the templates from `main` with an npm package.

The rule that makes it all work: **nobody edits test or production factories by hand.** Any manual change there is
overwritten by the next release, and until then the environments silently differ (**drift**).

## 2. Automated publish with npm

Microsoft's `@microsoft/azure-data-factory-utilities` package validates the factory JSON and exports ARM templates,
the same thing the Publish button does, but in a pipeline:

```json
// build/package.json
{
  "scripts": { "build": "node node_modules/@microsoft/azure-data-factory-utilities/lib/index" },
  "dependencies": { "@microsoft/azure-data-factory-utilities": "^1.0.0" }
}
```

```yaml
- script: |
    cd build && npm install
    npm run build validate $(Build.Repository.LocalPath)/adf $(devFactoryId)
    npm run build export   $(Build.Repository.LocalPath)/adf $(devFactoryId) "ArmTemplate"
  displayName: ADF validate and export
- publish: build/ArmTemplate
  artifact: adf
```

`validate` catches broken references (a pipeline pointing at a deleted dataset) on the pull request, before merge.
`export` produces `ARMTemplateForFactory.json`, a parameters file and `PrePostDeploymentScript.Ver2.ps1`, published
as a pipeline **artifact**. That artifact is built once and deployed to every environment, so test and production
receive exactly the same factory.

## 3. Per-environment values

The same factory definition must point at different resources in each environment: test storage, test Key Vault,
the test SQL server. The ARM template exposes these as **parameters**, and each environment gets a parameter file:

```json
// adf-config/test.parameters.json
{
  "factoryName":                                   { "value": "adf-abctest-cartwise" },
  "ls_adls_properties_typeProperties_url":         { "value": "https://stabctestcartwise.dfs.core.windows.net/" },
  "ls_keyvault_properties_typeProperties_baseUrl": { "value": "https://kv-abctest-cartwise.vault.azure.net/" },
  "default_properties_env_value":                  { "value": "test" }
}
```

- Parameter names come from the generated template; check `ArmTemplateParametersForFactory.json` the first time and
  match them exactly.
- **`arm-template-parameters-definition.json`** in the repository controls which properties become parameters.
  The default covers common ones such as linked service URLs; add others you need to vary.
- **Global parameters** (day 35), such as `env`, are overridden the same way, which is how pipelines know which
  environment they are in.
- **Secrets never go in parameter files.** Linked services reference Key Vault, and each environment has its own
  vault with the same secret names. The parameter file only changes which vault is used.

## 4. Triggers and clean-up

ARM deployment cannot update a trigger that is running, so the release must:

1. **Stop triggers** in the target factory.
2. **Deploy** the ARM template.
3. **Start triggers** again and **remove** pipelines, datasets and triggers that were deleted in `main` (an
   incremental ARM deployment adds and updates but never deletes).

Microsoft's `PrePostDeploymentScript.Ver2.ps1`, produced by the export, does steps 1 and 3:

```yaml
- task: AzurePowerShell@5            # stop triggers
  inputs:
    azureSubscription: sc-cartwise-test
    ScriptPath: $(Pipeline.Workspace)/adf/PrePostDeploymentScript.Ver2.ps1
    ScriptArguments: >-
      -armTemplate "$(Pipeline.Workspace)/adf/ARMTemplateForFactory.json"
      -ResourceGroupName rg-cartwise-test -DataFactoryName adf-abctest-cartwise
      -predeployment $true -deleteDeployment $false
- task: AzureResourceManagerTemplateDeployment@3   # deploy, with test.parameters.json
- task: AzurePowerShell@5            # start triggers and clean up: -predeployment $false -deleteDeployment $true
```

The course's `pipelines/templates/deploy-env.yml` contains the full sequence. Starting triggers after deployment
matters too: a release that leaves triggers stopped looks successful and then loads nothing.

## 5. Common ADF deployment problems

| Problem | Symptom | Prevention |
| --- | --- | --- |
| Triggers running | Deployment fails | Always run the pre-deployment step |
| Secrets in parameter files | Leaks into Git and logs | Key Vault references only |
| Manual changes in test or prod | Overwritten next release; environments drift | Change dev only, through pull requests |
| Missing parameter | Test factory points at dev storage | Check the generated parameter names; test after deploy |
| Deleted objects remain | Old pipelines keep running in prod | Run the clean-up step |
| Identity not granted | Test factory cannot reach test storage | Role assignments in Bicep for each environment |

That last row is why infrastructure (day 39) and factory content are deployed by the same release: each environment's
factory identity must already have access to that environment's storage, Key Vault and SQL.

## 6. Proving it worked

After the release, check the test factory: pipelines match `main`, the `env` global parameter is `test`, triggers are
started, a pipeline deleted in dev has gone, and running `pl_master` in test writes to **test** storage. The last check
is the one that matters: a deployment that points test at production data is worse than a failed one.

## Common mistakes

- Relying on someone clicking Publish.
- Editing the test or production factory directly.
- Forgetting the trigger stop and start steps.
- Hard-coded dev URLs that were never parameterised.
- Secrets in parameter files.
- Rebuilding the templates separately for production instead of promoting the same artifact.

## Check your understanding

1. Which factories are connected to Git, and why only those?
2. What does the npm package's `validate` step catch?
3. How does the test factory know to use test storage?
4. Why must triggers be stopped before deployment and started after?
5. Why do deleted pipelines need an explicit clean-up step?

<details><summary>Answers</summary>

1. Only dev; test and production are changed only by the release pipeline, so they match `main`.
2. Broken references and invalid definitions, before merge.
3. The release deploys the ARM template with `test.parameters.json`, which sets test URLs and global parameters.
4. Running triggers block deployment, and stopped triggers mean nothing runs afterwards.
5. Incremental ARM deployments add and update but never delete resources.

</details>

## Interview questions

- How do you implement CI/CD for Azure Data Factory?
- How do you handle environment-specific settings in ADF deployments?
- What can go wrong when deploying ADF, and how do you prevent it?

## Go deeper

- Microsoft Learn: [continuous integration and delivery in ADF](https://learn.microsoft.com/en-us/azure/data-factory/continuous-integration-delivery),
  [automated publishing for CI/CD](https://learn.microsoft.com/en-us/azure/data-factory/continuous-integration-delivery-improvements),
  [custom parameters in the ARM template](https://learn.microsoft.com/en-us/azure/data-factory/continuous-integration-delivery-resource-manager-custom-parameters),
  [sample pre- and post-deployment script](https://learn.microsoft.com/en-us/azure/data-factory/continuous-integration-delivery-sample-script)
- [ADF CI/CD and source control](https://github.com/AdamPaternostro/Azure-Data-Factory-CI-CD-Source-Control) by
  Adam Paternostro
- [Data Factory CI/CD example](https://github.com/DataEngineeringWithNick/DataFactoryCICD) by Data Engineering with
  Nick
