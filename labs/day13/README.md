# Day 13: Snowpark and Snowflake AI

*Week 3 · Snowflake advanced and dbt · Day 13* · [Slides (PDF)](../../slides/week03/day13-snowpark-and-snowflake-ai.pdf) · [Concept notes](../../notes/week03/day13-snowpark-and-snowflake-ai.md)

Run Python inside Snowflake with Snowpark, and try Cortex AI functions on Cartwise data.

## Objectives

- Connect to Snowflake from Python with Snowpark
- Write DataFrame transformations that run in Snowflake
- Register Python UDFs and stored procedures
- Call a Cortex AI function from SQL and know what it costs

## Lab: Snowpark procedure plus an AI experiment

Time: about 2 hours.

1. Load the 4 supplier pages into a VARIANT table and flatten them into SUPPLIERS
2. Write and register STD_PHONE and test it on all six phone formats
3. Register CLEAN_SUPPLIERS and call it
4. Rebuild the day 10 sales-by-channel result in Snowpark
5. Optional: classify 20 products with a Cortex function and note credits used
6. Commit the Python code and SQL

### Done when

- [ ] 80 suppliers, every phone in +91-NNNNN-NNNNN form
- [ ] Snowpark totals match SQL
- [ ] Code committed

## Checkpoint: Expected sales by channel (all statuses)

| Channel | Orders |
| --- | --- |
| Store | 55,424 |
| App | 24,837 |
| Online | 19,739 |

Sum of order_total, all statuses: 55,098,957.40 INR.

## Reference: today's demo (Standardise supplier phones)

```
SELECT phone, STD_PHONE(phone) FROM raw.cartwise.suppliers LIMIT 6;
-- +91 98765 43210      +91-98765-43210
-- 09876543210          +91-98765-43210
-- 987-654-3210         +91-98765-43210
CALL CLEAN_SUPPLIERS();   -- 80 suppliers cleaned
```

## Code in this repo

- [`snowflake/`](../../snowflake/)

Previous: [Day 12](../day12/README.md) · Next: [Day 14](../day14/README.md)
