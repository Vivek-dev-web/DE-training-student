# Day 50: Governance, CI/CD and DP-700

*Week 10 · Microsoft Fabric · Day 50* · [Slides (PDF)](../../slides/week10/day50-governance-ci-cd-and-dp-700.pdf) · [Concept notes](../../notes/week10/day50-governance-ci-cd-and-dp-700.md)

Secure the Fabric workspace, deploy it like everything else you built, and get ready for the DP-700 exam.

## Objectives

- Apply workspace roles and item permissions
- Restrict data with OneLake security and labels
- Connect a workspace to Azure Repos
- Promote content with deployment pipelines
- Plan DP-700 preparation

## Lab: Graded lab 8

Time: about 2 hours.

1. Assign roles: you admin, a partner viewer; test what each sees
2. Add a OneLake data access role limiting a group to gold tables
3. Connect ws-cartwise-dev to Azure Repos and commit all items
4. Create ws-cartwise-test and a deployment pipeline with rules
5. Deploy to test, run the pipelines and refresh the report
6. Check the Capacity Metrics app and note this week’s CU use

### Done when

- [ ] Workspace in Git
- [ ] Test deployed through the pipeline
- [ ] Report totals match day 41

## Checkpoint: Graded lab 8 rubric

| Criterion | Points |
| --- | --- |
| Workspace in Git with clean commits | 20 |
| Deployment pipeline with rules to test | 30 |
| Direct Lake report totals match the day 41 benchmark | 25 |
| Roles and OneLake security working | 15 |
| Capacity use reviewed | 10 |

Total 100.

## Reference: today's demo (Promote dev to test)

```
dp_cartwise  Development -> Test
  Compare: 9 items new, 0 changed
  Rule: lh_cartwise connection -> test storage account
  Deploy  ✓
ws-cartwise-test: run pl_master ✓  nb_build_gold ✓  report totals match
```

## Code in this repo

- [`fabric/`](../../fabric/)

## Quiz

Quiz 9 runs at the end of today: [`quizzes/quiz09.md`](../../quizzes/quiz09.md).

Previous: [Day 49](../day49/README.md)
