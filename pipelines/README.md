# Azure DevOps pipelines (week 8)

| File | Day | Runs on |
| --- | --- | --- |
| `ci.yml` | 37 | Every pull request into `main`: ruff, pytest (validator, PySpark, functions), dbt in a per-PR schema, Bicep compile |
| `release.yml` | 38–40 | Every merge to `main`: build once, deploy to test, then prod after approval |
| `templates/deploy-env.yml` | 38–40 | One environment: Bicep, Snowflake scripts, ADF (with trigger stop/start), Databricks bundle, Functions, dbt |

Before the first run create: service connections `sc-cartwise-test` and `sc-cartwise-prod` (workload identity
federation, scoped to their resource groups), variable group `vg-snowflake-ci` linked to Key Vault, and
environments `cartwise-test` and `cartwise-prod` (add the approval on prod).
