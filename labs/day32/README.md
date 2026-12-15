# Day 32: Orchestrating the full platform

*Week 7 · ADF advanced features and integration · Day 32* · [Slides (PDF)](../../slides/week07/day32-orchestrating-the-full-platform.pdf) · [Concept notes](../../notes/week07/day32-orchestrating-the-full-platform.md)

One daily run across ADF, Databricks, Snowflake and dbt, with one run ID you can trace through all of them.

## Objectives

- Trigger Databricks jobs from ADF
- Load Snowflake from ADLS with ADF and with Snowpipe
- Run dbt from the orchestration
- Pass one run ID through every tool

## Lab: Wire up the daily run

Time: about 2 hours.

1. Create a Databricks linked service with managed identity and grant it access
2. Add the Databricks Job activity after pl_master
3. Load silver orders into Snowflake with a staged copy and a MERGE
4. Set up Snowpipe auto-ingest for clickstream
5. Run dbt as a Databricks job task, then post a summary from your function
6. Tag Snowflake queries with the run ID (QUERY_TAG) and find them

### Done when

- [ ] One run touches all four tools
- [ ] Run ID found in every tool
- [ ] Snowpipe loads a dropped file

## Checkpoint: Finding one run everywhere

```
-- Snowflake
SELECT query_text, query_tag FROM snowflake.account_usage.query_history
WHERE query_tag = '7f3c…' ORDER BY start_time;

-- Databricks
Jobs > cartwise_medallion_job > runs > parameter run_id = 7f3c…

-- ADF
Monitor > Pipeline runs > filter Run ID = 7f3c…
```

ACCOUNT_USAGE views can lag by up to about 45 minutes; use INFORMATION_SCHEMA for a quick check.

## Reference: today's demo (The master pipeline end to end)

```
pl_daily  run_id 7f3c…   window 2026-09-28
  pl_master                 Succeeded   10 sources
  Databricks Job            Succeeded   cartwise_medallion_job  (run_id param 7f3c…)
  cp_silver_to_snowflake    Succeeded   rows copied …
  dbt build (job task)      Succeeded   PASS=… WARN=…
  af_notify                 Succeeded   Teams message posted
```

## Code in this repo

- [`adf/`](../../adf/)

Previous: [Day 31](../day31/README.md) · Next: [Day 33](../day33/README.md)
