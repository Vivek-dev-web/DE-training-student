# Day 45 concept notes: Capstone review and career prep

*Week 9 · Comparative study and capstone* · Reading time about 11 minutes ·
[Slides](../../slides/week09/day45-capstone-review-and-career-prep.pdf) · [Lab](../../labs/day45/README.md)

Building a platform is half the job; explaining it is the other half. Today you present your capstone, review another
team's architecture, and turn nine weeks of work into interview answers and a certification plan. These skills
decide promotions and job offers as much as technical ability does.

## 1. A 15-minute demo that works

| Time | Content |
| --- | --- |
| 2 minutes | **The problem**: which Cartwise question, for whom, and why it matters |
| 5 minutes | **Architecture and live run**: one diagram, then trigger the pipeline from test |
| 5 minutes | **Numbers and lessons**: row counts, data quality results, run time, cost, what you would change |
| 3 minutes | **Questions** |

Principles that make it land:

- **Start with the business problem, not the tools.** "Finance needs daily sales they can reconcile to the paisa"
  is a reason to listen; "we used ADF, Databricks and dbt" is not.
- **One diagram.** Sources on the left, layers in the middle, consumers on the right, with the orchestration and
  deployment path shown. If it needs a legend to read, simplify it.
- **Show it running.** Trigger the pipeline live from test and show the result arriving. Have a recording or
  screenshots ready in case the live run is slow, but try the real thing first.
- **Numbers make claims credible.** "232,544 lines reconciled to the legacy output, 385 malformed events quarantined,
  run time 6 minutes, about 40 rupees per run" is far stronger than "it works well".
- **Say what you would change.** Naming limitations shows judgement; hiding them invites the hardest questions.
- **Know your audience.** A mixed audience needs the business outcome first and the technical detail on request.

## 2. Reviewing someone else's architecture

The peer review is practice for design reviews you will take part in throughout your career. A useful review:

1. **Reads the repository and diagram** before forming opinions.
2. **Traces one record** from source to report. This finds gaps faster than reading code top to bottom.
3. **Looks for one reliability risk**: what happens on a rerun, a late file, a failed step, a schema change? Would a
   failure be noticed?
4. **Looks for one cost saving**: idle compute, oversized clusters, full reloads that could be incremental, data
   copied that could be shared.
5. **Checks the basics**: secrets out of Git, tests on keys, deployment through the pipeline.

Write three strengths and three suggestions, each with evidence (a file, a line, a number). Tone matters: comment on
the design, not the people; explain why each suggestion matters; separate "this will break" from "I would have done it
differently". Post the review on the team's pull request, where it becomes part of the project's history.

## 3. Turning the course into interview answers

Interviewers increasingly ask about real experience rather than definitions. You now have evidence for the most
common questions:

| Question | Your evidence |
| --- | --- |
| How do you handle late-arriving data? | Incremental loads on `updated_at`; 1,485 late Cartwise orders caught |
| How do you make a pipeline idempotent? | Day 31: reruns overwrite windows; a second run copied 0 rows |
| SCD type 2: what are the trade-offs? | Built three ways: dbt snapshot, Delta `MERGE`/AUTO CDC, ADF data flow |
| Snowflake or Databricks? | Your day 41 benchmark and recommendation |
| How do you ensure data quality? | Validator gate, dbt tests, Lakeflow expectations, quarantine counts |
| How do you deploy a data platform? | Your week 8 multi-stage release with approvals and rollback |
| How would you migrate legacy ETL? | Day 43: inventory, mapping, reconciliation to the legacy totals |

Answer with a structure such as **situation, task, action, result**: what the problem was, what you had to achieve,
what you did (and why that option), and the measurable outcome. Use numbers. Then mention what you would do
differently; interviewers value self-awareness.

Be honest about scale. Cartwise is small, synthetic data. Say so, and explain what would change at production scale
(partitioning, clustering, cost, streaming latency). Knowing the limits of your experience is more convincing than
overstating it.

### A portfolio

Hiring managers like to see work. Copy **your own** code (not the course material) into a public repository with a
clear README: the problem, an architecture diagram, how to run it, results and lessons. Remove every secret and
check history for old ones before making it public. A short write-up or blog post explaining one design decision,
such as why AUTO CDC and `MERGE` gave different customer counts, demonstrates understanding better than code alone.

## 4. Certifications

Certifications do not replace experience, but they structure revision, help with screening and are often required by
consultancies and partners.

| Certification | Fits |
| --- | --- |
| SnowPro Core | Weeks 2–3 |
| Databricks Certified Data Engineer Associate | Weeks 4–5 |
| dbt Certified Developer | Weeks 3 and 5 |
| Microsoft DP-700: Fabric Data Engineer Associate | Week 10, plus ADF from weeks 6–7 |

Microsoft's previous data engineering exam, DP-203 (Azure Data Engineer Associate), was retired on 31 March 2025;
DP-700 is its Fabric-based successor. Vendors update exams regularly, so read each one's current exam guide before
booking, and practise on the platform rather than only with question banks. A sensible order is the platform you use
most at work first, while the course is fresh.

## 5. Keep learning

The field changes quickly: product names change, features move from preview to general availability, new patterns
appear. Habits that keep you current:

- Read release notes for the platforms you use, monthly.
- Rebuild small pieces of this course when a major feature changes.
- Follow a few good newsletters, engineering blogs and community forums rather than many.
- Contribute: answer questions, write about what you learn, review others' work.

Week 10 applies everything you have learned to Microsoft Fabric.

## Common mistakes

- Opening a demo with tools instead of the business problem.
- Architecture diagrams nobody can read in ten seconds.
- No numbers, or no limitations, in the presentation.
- Reviews that are vague ("looks good") or personal.
- Interview answers that recite definitions instead of experience.
- Publishing a portfolio repository with secrets in its history.

## Check your understanding

1. What should the first two minutes of a capstone demo cover?
2. Why trace one record from source to report in a review?
3. What structure makes interview answers clear?
4. Why be explicit about the scale of the course data?
5. Which exam replaced DP-203?

<details><summary>Answers</summary>

1. The business problem: which question, for whom, and why it matters.
2. It reveals gaps and broken handoffs faster than reading code top to bottom.
3. Situation, task, action, result, with numbers, plus what you would do differently.
4. It is honest, and explaining what changes at scale shows understanding.
5. DP-700, the Fabric Data Engineer Associate exam.

</details>

## Interview questions

- Walk me through a data platform you built. What would you change?
- Tell me about a time you found a data quality problem. How did you handle it?
- How do you keep your skills current?

## Go deeper

- [Data engineering interview questions](https://github.com/OBenner/data-engineering-interview-questions), a large
  collection by topic
- [Data engineering roadmap](https://github.com/lvgalvao/data-engineering-roadmap), a learning path with exercises
- Exam pages: [SnowPro Core](https://learn.snowflake.com/en/certifications/snowpro-core/),
  [Databricks Data Engineer Associate](https://www.databricks.com/learn/certification/data-engineer-associate),
  [dbt certification](https://www.getdbt.com/certifications),
  [Microsoft DP-700](https://learn.microsoft.com/en-us/credentials/certifications/fabric-data-engineer-associate/)
