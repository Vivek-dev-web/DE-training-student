# Day 37 concept notes: Azure DevOps and CI pipelines

*Week 8 · Deployment with Git and Azure DevOps* · Reading time about 12 minutes ·
[Slides](../../slides/week08/day37-azure-devops-and-ci-pipelines.pdf) · [Lab](../../labs/day37/README.md)

Code review catches design problems; it rarely catches a broken import or a dbt test that fails on real data.
**Continuous integration (CI)** runs checks automatically on every pull request, so problems are found in minutes, on
the branch, before they reach main. Today you build the course's CI pipeline in Azure DevOps and make it a gate
that pull requests must pass.

## 1. Azure DevOps in one table

| Service | Use |
| --- | --- |
| Boards | Backlog, sprints and work items, linked to commits and pull requests |
| Repos | Git repositories and pull requests |
| Pipelines | CI and CD defined in YAML |
| Artifacts | Package feeds, for example your Python wheels |
| Environments | Deployment targets with approvals and checks (day 40) |

GitHub offers equivalents (Issues, Actions, Packages, Environments). The concepts transfer directly; the course
repository itself runs its checks with a small GitHub Actions workflow.

**Boards** is worth using properly for the capstone: an **epic** for the project, **user stories** for deliverables
("as a finance analyst I can see daily gross margin by store"), and **tasks** for the work. Linking commits and pull
requests to stories gives traceability from a business request to the code that delivered it.

## 2. YAML pipelines

A pipeline is a YAML file in the repository, versioned and reviewed like any other code:

```yaml
trigger: none
pr:
  branches: { include: [ main ] }

pool: { vmImage: ubuntu-latest }

steps:
  - task: UsePythonVersion@0
    inputs: { versionSpec: '3.11' }
  - script: pip install -e "python/cartwise_validator[dev]" -e "python/cartwise_transforms[dev]" pytest ruff
    displayName: Install
  - script: ruff check . && ruff format --check .
    displayName: Lint
  - script: pytest -q --junitxml=test-results.xml
    displayName: Unit tests
  - task: PublishTestResults@2
    condition: succeededOrFailed()
    inputs: { testResultsFiles: 'test-results.xml' }
```

The structure from the top down:

- **Triggers**: `trigger` runs on pushes to branches; `pr` runs on pull requests. A CI pipeline runs on pull requests
  into main.
- **Pool**: where it runs. **Microsoft-hosted agents** are fresh virtual machines for each run, nothing to maintain.
  **Self-hosted agents** run on your own machines, for private networks or special tools.
- **Stages, jobs and steps**: a pipeline has stages (Build, Test, Prod), stages have jobs (which can run in
  parallel on separate agents), jobs have steps (a script or a task).
- **Tasks** are packaged steps (`UsePythonVersion@0`, `AzureCLI@2`, `PublishTestResults@2`) with inputs.
- **Conditions** decide when a step runs; `succeededOrFailed()` publishes test results even when tests fail.

**Fail fast**: put the quickest checks first. Lint takes seconds and catches many mistakes; there is no point
waiting minutes for Spark tests on code that does not import. The course's `pipelines/ci.yml` runs Python checks,
dbt and infrastructure validation as separate jobs, so they run in parallel and report separately.

## 3. dbt in CI: a throwaway schema per pull request

Unit tests check Python logic. A dbt build checks SQL against a real warehouse: models compile, run and pass their
tests. Each pull request builds into its own schema so parallel PRs never interfere:

```yaml
variables:
  - group: vg-snowflake-ci            # linked to Key Vault
  - name: DBT_SCHEMA
    value: ci_pr_$(System.PullRequest.PullRequestId)

steps:
  - script: |
      pip install dbt-core dbt-snowflake
      cd dbt_cartwise && dbt deps && dbt build --target ci
    env:
      SF_ACCOUNT: $(SF_ACCOUNT)
      SF_USER: $(SF_USER)
      SF_PRIVATE_KEY_PATH: $(Agent.TempDirectory)/sf_key.p8
    displayName: dbt build in CI schema
```

The `ci` target in `profiles.example.yml` reads the schema name from `DBT_SCHEMA`. Drop CI schemas when pull requests
close (a scheduled clean-up job or a dbt macro does it) so they do not pile up. Day 40 makes this faster with **slim
CI**, which builds only changed models.

Building against production data in CI raises a question: which data? Options include a zero-copy **clone** of
production (Snowflake, day 10), a sampled dataset, or deferring unchanged models to production (day 40). Whatever you
choose, CI should use a role that can read but never write production.

## 4. Secrets and connections

**Variable groups** hold shared variables for pipelines. Linked to a **Key Vault**, they expose secrets as variables
that are **masked** in logs (`***`) and never stored in YAML. Secrets are not passed to scripts automatically; you
map them explicitly through `env:`, which makes their use visible in review.

**Service connections** let pipelines act on Azure. Use **workload identity federation**: Azure trusts a short-lived
token that Azure DevOps issues for each pipeline run, so there is **no stored secret** at all, nothing to expire and
nothing to leak. Older service connections stored a client secret that someone had to rotate.

Scope each connection to the least it needs: the resource group of one environment, not the whole subscription.
Separate connections for test and production mean a test pipeline physically cannot change production.

## 5. Build validation: CI as a gate

CI that only reports is easy to ignore. Make it a gate: add the pipeline as **build validation** in the branch policy
on main (day 36). A pull request cannot be completed until the pipeline passes. A failing dbt test, a lint error or a
broken unit test blocks the merge, and the author fixes it on the branch.

Two practical rules keep the gate respected:

- **Keep CI fast**, ideally under ten minutes. Slow CI gets bypassed or batched into huge pull requests. Cache
  dependencies, run jobs in parallel and build only what changed.
- **Keep CI reliable.** A flaky test that fails randomly teaches people to rerun until green, and then real failures
  are rerun too. Fix or remove flaky tests immediately.

## 6. What CI should check for a data platform

| Check | Catches |
| --- | --- |
| Lint and format (ruff, sqlfluff) | Style issues, unused code, obvious bugs |
| Unit tests (pytest, Spark tests) | Logic errors in Python and PySpark functions |
| dbt build in a CI schema | SQL that does not compile, models that fail, data tests that fail |
| Bicep build, ADF validate, bundle validate | Invalid infrastructure or factory definitions |
| Secret scanning | Keys committed by mistake |

Together they mean a merged change has already been compiled, tested and validated, so the release pipeline on the
following days only has to deploy.

## Common mistakes

- CI that runs but does not block merges.
- Secrets written into YAML or echoed in scripts.
- Service connections with stored secrets, or scoped to the whole subscription.
- All PRs building into the same dbt schema.
- CI that takes 40 minutes, so people stop waiting for it.
- Tolerating flaky tests.

## Check your understanding

1. What runs a pipeline on a pull request into main?
2. Why should lint run before unit tests?
3. Why does each pull request get its own dbt schema?
4. What does workload identity federation remove?
5. What makes CI a gate rather than a report?

<details><summary>Answers</summary>

1. The `pr` trigger with `main` in its branch filter.
2. It is fast and catches many errors, so failures are reported in seconds.
3. Parallel pull requests would otherwise overwrite each other's models.
4. Stored client secrets in service connections.
5. Build validation in the branch policy: the pull request cannot complete until it passes.

</details>

## Interview questions

- What would you put in a CI pipeline for a dbt and PySpark project?
- How do you manage secrets in Azure DevOps pipelines?
- How do you keep CI fast and trustworthy?

## Go deeper

- Microsoft Learn: [YAML pipeline schema](https://learn.microsoft.com/en-us/azure/devops/pipelines/yaml-schema/),
  [variable groups linked to Key Vault](https://learn.microsoft.com/en-us/azure/devops/pipelines/library/link-variable-groups-to-key-vaults),
  [workload identity federation service connections](https://learn.microsoft.com/en-us/azure/devops/pipelines/library/connect-to-azure),
  [build validation](https://learn.microsoft.com/en-us/azure/devops/repos/git/branch-policies#build-validation)
- [dbt: continuous integration](https://docs.getdbt.com/docs/deploy/continuous-integration)
- [Airflow testing CI workflow](https://github.com/marcosmarxm/airflow-testing-ci-workflow), an example of CI for
  data pipelines
