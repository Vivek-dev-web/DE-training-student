# Day 40 concept notes: dbt, Snowflake and release management

*Week 8 · Deployment with Git and Azure DevOps* · Reading time about 12 minutes ·
[Slides](../../slides/week08/day40-dbt-snowflake-and-release-management.pdf) · [Lab](../../labs/day40/README.md)

The last deployment day puts it all together. dbt gets faster CI, Snowflake objects that dbt does not own get
versioned change scripts, and every component moves from dev to test to production in one multi-stage release with
approvals, an audit trail and a rehearsed way back. This is what "the platform is in production" really means.

## 1. Slim CI for dbt

Building every model on every pull request gets slow as a project grows. **Slim CI** builds only what changed and
what depends on it:

```yaml
- download: current
  artifact: prod-manifest          # manifest.json saved by the last production deployment
- script: |
    dbt build --target ci --select state:modified+ --defer --state ./prod-manifest
  displayName: dbt slim CI
```

- **`manifest.json`** describes every model, test and its compiled SQL. The production deployment saves it as an
  artifact.
- **`state:modified`** compares the branch with that manifest and selects models whose code or configuration
  changed. **`+`** adds everything downstream, because a change can break children.
- **`--defer`** makes references to unchanged models resolve to the **production** tables instead of building them in
  the CI schema. A change to one mart builds and tests that mart against real production inputs in a few minutes.

Slim CI keeps the "under ten minutes" promise from day 37 on large projects. A full build still runs on a schedule or
before releases, to catch anything state comparison could miss.

## 2. Versioned change scripts for Snowflake

dbt owns models: tables and views built from `SELECT` statements. Many Snowflake objects are not models: roles,
warehouses, grants, file formats, stages, streams, tasks, pipes, masking and row access policies. They need their own
deployment, and the common approach is **versioned migration scripts**:

```
snowflake/
  V1.0.1__file_formats_and_stages.sql
  V1.0.2__raw_tables.sql
  V1.1.0__cdc_stream_and_task.sql
  V1.1.1__governance_policies.sql
  V1.2.0__snowpipe_adls.sql
```

A tool such as **schemachange** runs each script **once**, in version order, and records what ran in a change history
table. On each release it applies only scripts newer than the last recorded version, in every environment, so test
and production end up with the same objects in the same order.

Rules that keep migrations safe:

- **Never edit a script that has already run.** Write a new, higher-numbered script to change things.
- **Prefer forward fixes over down-scripts.** Undoing a migration by running a "down" script is risky with data
  involved; a new script that corrects the problem is usually safer.
- **Make scripts re-runnable where possible** (`CREATE OR REPLACE`, `IF NOT EXISTS`) in case a run fails halfway.
- **Keep environment differences in variables**, not in separate scripts.

Snowflake also supports declarative approaches (defining objects as desired state, with tools computing the changes),
and Terraform has a Snowflake provider for account-level objects. Whatever the tool, the principle is the same as for
ADF and Databricks: no manual changes in test or production.

## 3. The multi-stage release

```
Stage Build : lint · tests · dbt compile · ADF validate and export · bundle validate · Bicep what-if
      |       artifacts: ARM template, wheel, function package, dbt manifest
Stage Test  : infrastructure -> Snowflake scripts -> ADF -> Databricks bundle -> Functions -> dbt build -> smoke test
      |       environment: test (no approval)
Stage Prod  : the same steps, production parameters
              environment: prod (approval by the release owner, business-hours check, main branch only)
```

Principles:

- **Build once, deploy many.** Artifacts are produced in Build and promoted unchanged. Rebuilding for production
  means production runs something that was never tested.
- **Same steps in every environment.** The course uses one template (`deploy-env.yml`) called with different
  parameters, so production is deployed exactly as test was.
- **Promote by success.** Production runs only after test succeeds, including its smoke test.
- **Smoke tests after every deployment**: run the daily pipeline or a subset, check row counts and that nothing
  points at the wrong environment.

## 4. Environments, approvals and checks

An Azure DevOps **environment** represents a deployment target. Deployment jobs that target it inherit its controls:

- **Approvals**: named people or groups must approve before the stage runs. Production waits for a release owner.
- **Checks**: business-hours windows, **branch control** (only `main` can deploy to production), required templates,
  exclusive locks so two releases cannot deploy at once.
- **History**: every deployment is recorded with who approved it, which commit and which work items it contained.

Approvals are not bureaucracy for its own sake. They are the moment a human confirms the change is wanted now, and the
record auditors and regulated industries require.

## 5. Rollback

Every release plan needs a way back, decided **before** it is needed:

| Component | Rollback |
| --- | --- |
| ADF | Redeploy the previous ARM artifact |
| Databricks | Redeploy the previous bundle version; Delta `RESTORE` for data |
| Functions | Swap slots back |
| dbt models | Redeploy the previous commit and rebuild; Snowflake Time Travel for data |
| Snowflake scripts | A forward fix in a new script |
| Infrastructure | Redeploy the previous template, carefully: deletions do not come back |

Two lessons dominate. **Code is easy to roll back; data is not.** A model that wrote wrong numbers for three days
needs its data repaired too, which is where Time Travel, Delta history and idempotent backfills (day 31) pay off.
And **rehearse it**: a rollback never practised tends to fail on the night it is needed. Graded lab 7 makes you
promote a change and roll it back.

Many teams prefer **roll forward**: fix quickly and release again, because the pipeline makes releases cheap. Both
are valid, but someone must decide which, per incident, quickly.

## 6. Release notes from work items

Because commits and pull requests link to work items (day 36), each release knows which stories and bugs it contains.
Azure DevOps can list them per deployment, and the pipeline can generate release notes automatically: what changed,
why, and who approved it. Business users read release notes far more readily than commit logs.

## 7. Graded lab 7

Graded lab 7 checks the whole of week 8: a merged pull request deploys every component to test automatically,
production is gated by approval with the master pipeline green afterwards, slim CI and Snowflake scripts work, a
rollback is rehearsed and documented, and release notes come from work items.

## Common mistakes

- Building every dbt model on every pull request in a large project.
- Editing a migration script that has already run.
- Rebuilding artifacts for production.
- Different deployment steps for test and production.
- No smoke test after deployment.
- A rollback plan that has never been tried, or that ignores data.
- Approvals so routine that nobody reads what they approve.

## Check your understanding

1. What do `state:modified+` and `--defer` each do?
2. Why should a migration script never be edited after it has run?
3. What does "build once, deploy many" protect against?
4. Name two checks you would put on the production environment.
5. Why is rolling back data harder than rolling back code?

<details><summary>Answers</summary>

1. `state:modified+` selects changed models and their descendants; `--defer` reads unchanged parents from production.
2. Environments where it already ran would never get the change, and history would no longer describe reality.
3. Deploying to production something different from what was tested.
4. Any two of: an approval, branch control (main only), business hours, an exclusive lock.
5. Wrong data may already have been used downstream; it must be found and repaired, not just redeployed.

</details>

## Interview questions

- How would you design a CI/CD pipeline for a dbt project on Snowflake?
- How do you manage Snowflake objects that dbt does not create?
- What is your rollback strategy for a data platform release?

## Go deeper

- dbt: [node selection with state](https://docs.getdbt.com/reference/node-selection/methods#state),
  [defer](https://docs.getdbt.com/reference/node-selection/defer)
- [schemachange](https://github.com/Snowflake-Labs/schemachange), Snowflake Labs' migration tool
- Microsoft Learn: [environments and approvals](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/approvals),
  [deployment jobs](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/deployment-jobs)
- [dbt Labs: dbt project evaluator](https://github.com/dbt-labs/dbt-project-evaluator), checks worth adding to CI
