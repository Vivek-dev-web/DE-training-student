# Day 44: Capstone build

*Week 9 · Comparative study and capstone · Day 44* · [Slides (PDF)](../../slides/week09/day44-capstone-build.pdf) · [Concept notes](../../notes/week09/day44-capstone-build.md)

A full build day: your team delivers one capstone on the course platform, through your own release pipeline.

## Objectives

- Scope a deliverable that fits one day
- Work as a team through pull requests
- Deploy through the week 8 pipeline
- Prepare a 15-minute demo

## Lab: Build day

Time: about 2 hours.

1. Confirm brief and write the definition of done in Boards
2. Build a thin end-to-end slice by mid-morning
3. Widen it: remaining sources, tests, monitoring
4. Merge through pull requests only
5. Deploy to test and run a smoke test
6. Draft the demo: architecture, live run, numbers, lessons

### Done when

- [ ] Deployed to test
- [ ] Runs from a trigger
- [ ] Demo outline ready

## Reference: today's demo (What a good stand-up sounds like)

```
Team 2 — Customer 360
  Done   : match rules in dbt, snapshot, masking policy, CI green
  Today  : deploy to test failed on Key Vault access -> fixed with role assignment
  Left   : survivorship rule for duplicate emails, demo script
  Risk   : none blocking
```

## Code in this repo

- [`capstone/README.md`](../../capstone/README.md)
- [`dbt_cartwise/`](../../dbt_cartwise/)
- [`databricks/`](../../databricks/)
- [`adf/`](../../adf/)
- [`pipelines/`](../../pipelines/)

Previous: [Day 43](../day43/README.md) · Next: [Day 45](../day45/README.md)
