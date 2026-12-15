# Day 38: CI/CD for ADF

*Week 8 · Deployment with Git and Azure DevOps · Day 38* · [Slides (PDF)](../../slides/week08/day38-ci-cd-for-adf.pdf) · [Concept notes](../../notes/week08/day38-ci-cd-for-adf.md)

Build the factory from main with the npm package, then deploy it to test with its own settings and triggers handled safely.

## Objectives

- Explain ADF’s Git and publish model
- Build ARM templates in a pipeline with the npm package
- Override settings per environment
- Stop and start triggers around a deployment

## Lab: ADF release pipeline

Time: about 2 hours.

1. Create a test resource group with its own storage, Key Vault and factory
2. Add build/package.json and the build stage
3. Write test.parameters.json from the generated template
4. Add the test stage with pre/post deployment script
5. Merge a pipeline change and watch it reach test
6. Run pl_master in test and check it reads test storage

### Done when

- [ ] Build publishes an ARM artifact
- [ ] Test factory matches main
- [ ] pl_master in test writes to test storage

## Checkpoint: Checkpoint

| Check | Expected |
| --- | --- |
| Test factory global parameter env | test |
| Triggers after deployment | Started |
| Pipeline deleted in dev | Removed from test by clean-up |

## Reference: today's demo (Deploy the factory to test)

```
Pipeline run: adf-release #21
  Build   validate ✓  export ✓  artifact: adf
  Test    stop triggers ✓   ARM deploy ✓   start triggers ✓   clean-up ✓
adf-cartwise-test > Author: pipelines match main, env = test
```

## Code in this repo

- [`pipelines/release.yml`](../../pipelines/release.yml)
- [`pipelines/templates/`](../../pipelines/templates/)
- [`build/`](../../build/)
- [`adf-config/`](../../adf-config/)
- [`snowflake/`](../../snowflake/)

Previous: [Day 37](../day37/README.md) · Next: [Day 39](../day39/README.md)
