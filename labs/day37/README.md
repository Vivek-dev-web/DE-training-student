# Day 37: Azure DevOps and CI pipelines

*Week 8 · Deployment with Git and Azure DevOps · Day 37* · [Slides (PDF)](../../slides/week08/day37-azure-devops-and-ci-pipelines.pdf) · [Concept notes](../../notes/week08/day37-azure-devops-and-ci-pipelines.md)

Every pull request is checked automatically: lint, unit tests and a dbt build in a throwaway schema.

## Objectives

- Plan work in Azure Boards
- Write a YAML pipeline with stages and jobs
- Use variable groups linked to Key Vault
- Connect to Azure with workload identity federation
- Block merges with build validation

## Lab: PR pipeline and capstone backlog

Time: about 2 hours.

1. Create a service connection with workload identity federation, scoped to your resource group
2. Create variable group vg-snowflake-ci linked to Key Vault
3. Write azure-pipelines/ci.yml: install, lint, tests, dbt build in a PR schema
4. Add it as build validation on main
5. Open a PR with a deliberate test failure, then fix it
6. Create the capstone epic and user stories in Boards

### Done when

- [ ] CI runs on every PR
- [ ] A failing PR can’t be completed
- [ ] Capstone backlog ready

## Checkpoint: Expected CI timings (Microsoft-hosted agent)

| Step | Typical |
| --- | --- |
| Install | 1–2 min |
| Lint | < 30 s |
| Unit tests incl. Spark start | 1–2 min |
| dbt build in CI schema | 2–4 min |

Times vary with agent load.

## Reference: today's demo (A failing PR blocked by CI)

```
PR #14  feature/fct-sales-margin -> main
  Build validation: ci-pr  ✗ failed
    Lint         ✓
    Unit tests   ✓
    dbt build    ✗  FAIL not_null_fct_sales_gross_margin  (12 rows)
  Complete button: disabled until checks pass
```

## Code in this repo

- [`pipelines/ci.yml`](../../pipelines/ci.yml)
- [`.github/workflows/checks.yml`](../../.github/workflows/checks.yml)

Previous: [Day 36](../day36/README.md) · Next: [Day 38](../day38/README.md)
