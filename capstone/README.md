# Capstone (days 44–45)

Teams of 3–4. Pick one brief, build on everything in this repo, ship through pull requests and the release
pipeline, and demo on day 45.

| Brief | You deliver |
| --- | --- |
| Real-time stock-outs | Event-triggered clickstream + inventory pipeline that flags stores at risk within 24 hours |
| Customer 360 | Matched and merged customers, SCD2 history, masking for PII |
| Finance-grade sales mart | Reconciled daily sales, late-arrival handling, audit trail, CI/CD to prod |
| Cost-optimised lakehouse | The same marts at half the day 41 benchmark cost, with evidence |

## Day 44 — build

1. Confirm the brief and write the definition of done as Azure Boards work items.
2. Build a thin end-to-end slice by mid-morning (one source, landing → gold, one test).
3. Widen it: remaining sources, tests, monitoring and alerts.
4. Merge through pull requests only; `pipelines/ci.yml` must pass.
5. Deploy to test with `pipelines/release.yml` and run a smoke test.
6. Draft the demo: architecture, live run, numbers, lessons.

Done when: deployed to test, runs from a trigger, demo outline ready.

## Day 45 — review (100 points)

| Criterion | Points |
| --- | --- |
| Works end to end from a trigger | 25 |
| Data quality: tests, quarantine, reconciliation (`fct_sales` 232,544 lines · 51,314,271.81 INR) | 20 |
| Deployed through CI/CD | 20 |
| Monitoring and cost awareness | 15 |
| Presentation and live demo | 20 |

The capstone is 30% of the course mark.

Afterwards, copy your own code (not the course material) into a public repo as a portfolio piece, with no secrets.
