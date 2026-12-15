# Day 44 concept notes: Capstone build

*Week 9 · Comparative study and capstone* · Reading time about 10 minutes ·
[Slides](../../slides/week09/day44-capstone-build.pdf) · [Lab](../../labs/day44/README.md) ·
[Capstone briefs](../../capstone/README.md)

Today is a build day. Your team delivers one capstone on the platform you have built over eight weeks, through your
own release pipeline. The technical skills are already in place; what decides whether a team finishes is how it
scopes, splits and integrates the work. These notes are about that.

## 1. The four briefs

| Brief | You deliver |
| --- | --- |
| Real-time stock-outs | An event-triggered clickstream and inventory pipeline that flags stores at risk within 24 hours |
| Customer 360 | Matched and merged customers, SCD2 history and masking of personal data |
| Finance-grade sales mart | Reconciled daily sales, late-arrival handling, an audit trail and CI/CD to production |
| Cost-optimised lakehouse | The same marts at half the day 41 benchmark cost, with evidence |

Each brief exercises a different part of the course. Choose the one that matches your team's strengths or the role
you want next: the stock-outs brief is streaming-heavy, Customer 360 is modelling and governance, the finance mart is
reliability and release discipline, the cost brief is measurement and tuning.

## 2. Definition of done

Agree what "done" means before you start, and write it in Azure Boards:

- **Runs from a trigger**, not by hand: scheduled or event-driven.
- **Tested**: data tests and unit tests pass; known issues are documented with a reason.
- **Deployed through the pipeline**: to test at least, and to production for the finance brief.
- **Observable**: a failure would be noticed (alert, audit row) and could be traced (run ID).
- **Demonstrable**: the result can be shown live from the test environment.

A definition of done protects the team from the most common capstone failure: lots of clever pieces, none of which
work together at 3 p.m.

## 3. Thin slice first

The single most useful technique for a one-day build is the **thin vertical slice**: get one source all the way to one
output, end to end, as early as possible, then widen.

For Customer 360, a thin slice is: customers CSV in landing, through bronze and a staging model, a simple match rule on
email, one snapshot, a masked column, one dashboard query, deployed by the pipeline. It is crude, but it proves that
ingestion, transformation, governance and deployment connect. Everything after that is improvement, and the team
always has something to demo.

The opposite approach, building each layer completely before starting the next, leaves integration to the end, which
is exactly where surprises live: a permission missing in test, a column renamed between layers, a pipeline that works
on a laptop but not from a trigger. Aim for an end-to-end slice by mid-morning.

## 4. Roles for a team of three

| Role | Owns |
| --- | --- |
| Ingestion lead | ADF, Functions, Snowpipe or Auto Loader |
| Transformation lead | dbt or PySpark models and tests |
| Platform lead | CI/CD, monitoring, cost evidence and the demo script |

Roles are about ownership, not isolation. **Everyone reviews someone else's pull requests**, so knowledge spreads and no
change reaches main unreviewed. Agree interfaces early, such as table names and columns between ingestion and
transformation, so people can work in parallel without waiting.

## 5. Working as a team in one repository

Everything from week 8 applies, under time pressure:

- **Small pull requests, merged often.** Several merges a day beats one giant merge at the end.
- **CI stays green.** If main breaks, fixing it is everyone's first priority.
- **Short stand-ups** at fixed times: what is done, what is next, what is blocked. A blocker raised at 11 a.m. can be
  solved; the same blocker discovered at 3 p.m. cannot.

A good stand-up sounds like: "Done: match rules in dbt, snapshot, masking policy, CI green. Today: deploy to test
failed on Key Vault access, fixed with a role assignment. Left: survivorship rule for duplicate emails, demo script.
Risk: none blocking."

## 6. Cutting scope

Every team plans more than fits. Decide early what is essential and what is stretch, and move stretch goals to the
backlog **in the morning**, not at 2:45. A smaller scope that runs end to end, deployed and tested, scores better than
an ambitious design that only half works. Write the cut items down: "what we would do next" is a strong part of the
demo.

## 7. Deploy and demo from test

Deploy through your release pipeline and run the demo **from the test environment**, not from a laptop. It proves the
work is real: built from main, deployed by the pipeline, running with service identities and test settings. Run a
smoke test after each deployment so you are not discovering problems during the presentation.

Draft the demo during the day, not after it: the problem and audience, one architecture diagram, a live run, the
numbers (row counts, data quality results, run time, cost), and lessons learned. Day 45 covers presenting.

## 8. How the capstone is marked

| Criterion | Points |
| --- | --- |
| Works end to end from a trigger | 25 |
| Data quality: tests, quarantine and reconciliation | 20 |
| Deployed through CI/CD | 20 |
| Monitoring and cost awareness | 15 |
| Presentation and live demo | 20 |

The capstone is 30% of the course mark. Notice where the points are: most reward a working, tested, deployed,
observable system, not the number of features.

## Common mistakes

- Building each layer fully before connecting them.
- No written definition of done.
- Cutting scope too late.
- Pull requests merged without review, breaking main for everyone.
- Demoing from a laptop instead of test.
- Leaving the demo script until the evening.

## Check your understanding

1. What is a thin vertical slice, and why build it first?
2. Why agree interfaces such as table names early?
3. When should a team cut scope?
4. Why demo from the test environment?
5. Which marking criteria reward reliability rather than features?

<details><summary>Answers</summary>

1. One source to one output, end to end; it exposes integration problems early and guarantees something to demo.
2. So team members can build in parallel without waiting for each other.
3. Early, as soon as it is clear the plan will not fit, and well before the end of the day.
4. It proves the work was built from main, deployed by the pipeline and runs with real settings.
5. Working from a trigger, data quality, deployment through CI/CD, and monitoring.

</details>

## Interview questions

- Tell me about a data project you delivered end to end. What did you cut, and why?
- How do you split work in a small data team?
- How do you make sure a pipeline is production-ready?

## Go deeper

- [Data engineer handbook](https://github.com/DataExpert-io/data-engineer-handbook), a curated list of projects,
  books and resources
- [Data engineering projects](https://github.com/alanchn31/Data-Engineering-Projects), example end-to-end projects
  for ideas on scope
- [Beginner data engineering project](https://github.com/josephmachado/beginner_de_project) by Joseph Machado (MIT)
