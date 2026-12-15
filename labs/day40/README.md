# Day 40: dbt, Snowflake and release management

*Week 8 · Deployment with Git and Azure DevOps · Day 40* · [Slides (PDF)](../../slides/week08/day40-dbt-snowflake-and-release-management.pdf) · [Concept notes](../../notes/week08/day40-dbt-snowflake-and-release-management.md)

Put it all together: one multi-stage release that moves every component from dev to test to prod, with approvals and a way back.

## Objectives

- Build only changed dbt models with state comparison
- Version Snowflake object changes
- Design a multi-stage release with approvals
- Plan rollbacks
- Write release notes from work items

## Lab: Graded lab 7

Time: about 2 hours.

1. Add slim CI with a saved prod manifest
2. Add Snowflake change scripts for roles, warehouses and policies
3. Combine week 8 stages into one multi-stage pipeline: build, test, prod
4. Add a prod environment with an approval and a branch check
5. Promote one change to prod, then roll it back
6. Generate release notes from linked work items

### Done when

- [ ] Merged PR reaches test automatically
- [ ] Prod deploys after approval
- [ ] Rollback rehearsed and documented

## Checkpoint: Graded lab 7 rubric

| Criterion | Points |
| --- | --- |
| Merged PR deploys every component to test | 30 |
| Prod gated by approval; master pipeline green | 25 |
| Slim CI and Snowflake scripts | 20 |
| Rollback rehearsed and documented | 15 |
| Release notes from work items | 10 |

Total 100.

## Reference: today's demo (Promote one change to prod)

```
Commit: "Add gross margin to fct_sales" (work item #42)
  Build  ✓  (6 min)
  Test   ✓  dbt slim CI built 3 models · smoke test passed
  Prod   ⏸  waiting for approval: release owner
         ✓  approved · deployed · pl_daily green in prod
```

## Code in this repo

- [`pipelines/release.yml`](../../pipelines/release.yml)
- [`pipelines/templates/`](../../pipelines/templates/)
- [`build/`](../../build/)
- [`adf-config/`](../../adf-config/)
- [`snowflake/`](../../snowflake/)

## Quiz

Quiz 8 runs at the end of today: [`quizzes/quiz08.md`](../../quizzes/quiz08.md).

Previous: [Day 39](../day39/README.md) · Next: [Day 41](../day41/README.md)
