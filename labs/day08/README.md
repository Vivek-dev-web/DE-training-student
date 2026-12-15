# Day 8: Snowflake architecture

*Week 2 · Foundations and Snowflake core · Day 8* · [Slides (PDF)](../../slides/week02/day08-snowflake-architecture.pdf) · [Concept notes](../../notes/week02/day08-snowflake-architecture.md)

Set up a Snowflake account the way a platform team would: roles, warehouses and cost controls first.

## Objectives

- Describe Snowflake’s storage, compute and services layers
- Size and configure a virtual warehouse
- Design a role hierarchy for loaders, transformers and readers
- Protect the trial’s credits with a resource monitor

## Lab: Build your Snowflake environment

Time: about 2 hours.

1. Start the Snowflake trial: Enterprise edition, Azure, Central India
2. Run the bootstrap script, then read every statement in it
3. Create a user for yourself with default role transformer
4. Prove each role can do only its job (loader cannot read ANALYTICS)
5. Attach the resource monitor to all three warehouses
6. Commit the script with your changes

### Done when

- [ ] Three roles, three warehouses, two databases
- [ ] Resource monitor attached
- [ ] A failed query proves a missing grant

## Checkpoint: Expected checks

```
USE ROLE loader;
SELECT * FROM analytics.information_schema.tables;
-- SQL access control error: Insufficient privileges ...   <- expected

USE ROLE transformer;
USE WAREHOUSE wh_transform;
SELECT CURRENT_ROLE(), CURRENT_WAREHOUSE();
-- TRANSFORMER | WH_TRANSFORM
```

## Reference: today's demo (Run the bootstrap script)

```
-- setup/snowflake_bootstrap.sql (run as ACCOUNTADMIN, about 1 minute)
!source setup/snowflake_bootstrap.sql

SHOW WAREHOUSES;          -- wh_load, wh_transform, wh_report: all SUSPENDED
SHOW ROLES LIKE '%ER';    -- loader, transformer, reporter
SHOW RESOURCE MONITORS;   -- rm_weekly, quota 40
```

## Code in this repo

- [`setup/snowflake_bootstrap.sql`](../../setup/snowflake_bootstrap.sql)
- [`snowflake/`](../../snowflake/)

Previous: [Day 7](../day07/README.md) · Next: [Day 9](../day09/README.md)
