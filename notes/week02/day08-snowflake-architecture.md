# Day 8 concept notes: Snowflake architecture

*Week 2 · Foundations and Snowflake core* · Reading time about 12 minutes ·
[Slides](../../slides/week02/day08-snowflake-architecture.pdf) · [Lab](../../labs/day08/README.md)

Today you open your first cloud data platform, and you set it up the way a platform team would: roles,
warehouses and cost controls before any data arrives. Setting these up later, once tables and users exist, is
always harder and usually incomplete.

## 1. Three independent layers

Snowflake separates a database into three layers that scale independently.

**Storage.** Table data is stored in cloud object storage (Azure Blob Storage for an Azure account) in Snowflake's
own compressed, columnar format, split into **micro-partitions** of roughly 50 to 500 MB of uncompressed data.
For each micro-partition Snowflake records metadata such as the minimum and maximum value of every column. You
never manage files, indexes or vacuuming; Snowflake does.

**Compute.** Queries run on **virtual warehouses**: clusters of compute you create, start, stop and resize. A
warehouse holds no data permanently; it reads micro-partitions from storage, caches them locally while it runs,
and can be suspended at any time without losing anything. Many warehouses can read the same tables at once.

**Cloud services.** The coordination layer handles authentication and access control, parses and optimises SQL,
keeps the metadata and transaction state, and serves the **result cache**: if the same query runs again on
unchanged data within 24 hours, the result comes back without using a warehouse at all.

The separation is what makes Snowflake easy to run. Loading and reporting can use different warehouses so a big
load never slows a dashboard. Storage grows without anyone provisioning disks. Compute can be zero when nobody is
working.

## 2. How queries go fast without indexes

Snowflake has no indexes to create or maintain. Instead it uses the micro-partition metadata to skip data. A
query filtering on `order_ts` between two dates only reads the micro-partitions whose minimum and maximum
`order_ts` overlap that range. This is called **pruning**, and it works best when rows with similar values sit in
the same micro-partitions. Data loaded in date order, as Cartwise orders are, prunes well on date. You will see
pruning statistics in query profiles on day 12, along with clustering keys for when natural order is not enough.

## 3. Virtual warehouses and cost

Compute is billed in **credits**. A warehouse consumes credits for every second it runs (with a minimum of 60
seconds each time it starts), and each size up doubles the rate: X-Small 1 credit per hour, Small 2, Medium 4,
and so on. The money value of a credit depends on your edition, cloud and region; check Snowflake's pricing page
rather than memorising a number.

```sql
CREATE WAREHOUSE wh_load
  WAREHOUSE_SIZE = 'XSMALL'
  AUTO_SUSPEND = 60          -- seconds of idle time before it stops
  AUTO_RESUME = TRUE         -- starts automatically when a query arrives
  INITIALLY_SUSPENDED = TRUE;
```

Three habits keep costs predictable:

- **Suspend quickly.** `AUTO_SUSPEND = 60` stops paying a minute after the last query. Leaving a warehouse running
  overnight is the most common way to burn a trial.
- **Size by workload, not by habit.** A bigger warehouse runs a query roughly twice as fast for twice the rate, so
  a large query can cost about the same on a bigger size and finish sooner. Small, frequent queries just waste
  the extra capacity. Start at X-Small and size up only when a query profile shows it helps.
- **Separate workloads.** One warehouse each for loading, transforming and reporting means each can be sized,
  suspended and monitored on its own, and the cost of each job is visible.

**Scaling up** (a bigger size) helps a single large query. **Scaling out** (multi-cluster warehouses, an
Enterprise feature) adds clusters of the same size to serve many concurrent users. They solve different problems.

## 4. Role-based access control

Snowflake grants privileges to **roles**, and roles to users or to other roles. Users never get privileges
directly. This keeps access manageable as people join and leave: you change role membership, not hundreds of
individual grants.

Snowflake creates several system roles:

- **ACCOUNTADMIN**: top of the tree, including billing. Use it for account-level settings only, never for daily
  work.
- **SECURITYADMIN** and **USERADMIN**: manage roles, users and grants.
- **SYSADMIN**: owns warehouses, databases and the objects in them.
- **PUBLIC**: granted to everyone.

You then create **functional roles** for jobs and connect them to the tree:

```sql
USE ROLE SECURITYADMIN;
CREATE ROLE loader;         -- loads raw data
CREATE ROLE transformer;    -- runs dbt, reads raw, writes analytics
CREATE ROLE reporter;       -- reads analytics only

GRANT ROLE loader      TO ROLE SYSADMIN;
GRANT ROLE transformer TO ROLE SYSADMIN;
GRANT ROLE reporter    TO ROLE transformer;   -- transformers can do everything reporters can
```

Granting custom roles up to SYSADMIN matters: otherwise objects those roles create are invisible to the admins
who need to manage them.

The **principle of least privilege** applies: each role gets exactly what its job needs. The loader can write to
`RAW` but cannot read `ANALYTICS`; the reporter can read `ANALYTICS` but cannot change anything. The lab proves it
by running a query that must fail. A permission you have tested by watching it refuse is a permission you can
trust.

## 5. Databases, schemas and future grants

Objects live in a hierarchy: account, database, schema, then tables and views. The course uses two databases:
`RAW` for data as loaded and `ANALYTICS` for the models dbt builds. Separating them makes access simple (loaders
write to one, reporters read the other) and makes it obvious which data has been cleaned.

```sql
USE ROLE SYSADMIN;
CREATE DATABASE raw;
CREATE SCHEMA raw.cartwise;
CREATE DATABASE analytics;

GRANT USAGE ON DATABASE raw TO ROLE loader;
GRANT ALL ON SCHEMA raw.cartwise TO ROLE loader;
GRANT SELECT ON FUTURE TABLES IN SCHEMA raw.cartwise TO ROLE transformer;
```

To query a table, a role needs `USAGE` on its database and schema as well as `SELECT` on the table. Forgetting
the `USAGE` grants is the most common "but I granted SELECT" puzzle. **Future grants** apply automatically to
objects created later, so new tables loaded tomorrow are readable without anyone remembering to grant them.

## 6. Resource monitors

A **resource monitor** caps the credits warehouses can use in a period and acts at thresholds:

```sql
USE ROLE ACCOUNTADMIN;
CREATE RESOURCE MONITOR rm_weekly
  WITH CREDIT_QUOTA = 40
  FREQUENCY = WEEKLY
  START_TIMESTAMP = IMMEDIATELY
  TRIGGERS ON 75 PERCENT DO NOTIFY
           ON 90 PERCENT DO SUSPEND
           ON 100 PERCENT DO SUSPEND_IMMEDIATE;
ALTER WAREHOUSE wh_load SET RESOURCE_MONITOR = rm_weekly;
```

`SUSPEND` lets running queries finish; `SUSPEND_IMMEDIATE` cancels them. Set the monitor **before** anyone loads
data and attach it to every warehouse; an unmonitored warehouse is unlimited. The 40-credit figure is a teaching
value; size yours to the trial credit you have left. Snowsight's *Admin → Cost management* page shows where credits
went.

## 7. Infrastructure as a script

Everything above lives in `setup/snowflake_bootstrap.sql`. Keeping setup in a script, in Git, means a new
environment can be built identically in a minute, a reviewer can see every privilege granted, and mistakes can be
fixed and rerun. Clicking through the UI leaves no record. Read every statement in the script before you run it:
you should be able to explain why each grant exists.

## Common mistakes

- Working as ACCOUNTADMIN every day.
- Forgetting `USAGE` on the database or schema, then granting more and more until something works.
- Leaving `AUTO_SUSPEND` high or off.
- One warehouse for everything, so a heavy load slows every dashboard.
- Creating the resource monitor but not attaching it to warehouses.
- Starting the 30-day trial before the course needs it.

## Check your understanding

1. Why can a warehouse be suspended without losing data?
2. A query takes 8 minutes on X-Small. Roughly what happens to time and cost on Small?
3. Why grant custom roles to SYSADMIN?
4. A role has `SELECT` on a table but the query fails. What is the likely missing grant?
5. What is the difference between `SUSPEND` and `SUSPEND_IMMEDIATE`?

<details><summary>Answers</summary>

1. Data lives in the storage layer; warehouses only process and cache it.
2. If it scales well, about 4 minutes at double the rate, so similar cost, finished sooner.
3. So objects those roles create can be managed by system administrators.
4. `USAGE` on the database or schema.
5. `SUSPEND` lets running queries finish; `SUSPEND_IMMEDIATE` cancels them.

</details>

## Interview questions

- Explain Snowflake's architecture and why separating storage and compute matters.
- How would you design roles and warehouses for a team of loaders, engineers and analysts?
- How do you keep Snowflake costs under control?

## Go deeper

- Snowflake documentation: [key concepts and architecture](https://docs.snowflake.com/en/user-guide/intro-key-concepts),
  [virtual warehouses](https://docs.snowflake.com/en/user-guide/warehouses),
  [access control overview](https://docs.snowflake.com/en/user-guide/security-access-control-overview),
  [resource monitors](https://docs.snowflake.com/en/user-guide/resource-monitors)
- [Snowflake Quickstarts](https://quickstarts.snowflake.com/), free guided labs
- [Snowflake data engineering](https://github.com/mferle/snowflake-data-engineering), example code from the
  Manning book by Maja Ferle
