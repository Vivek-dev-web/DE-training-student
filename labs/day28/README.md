# Day 28: Control flow and metadata-driven pipelines

*Week 6 · Azure Data Factory and Azure Functions · Day 28* · [Slides (PDF)](../../slides/week06/day28-control-flow-and-metadata-driven-pipelines.pdf) · [Concept notes](../../notes/week06/day28-control-flow-and-metadata-driven-pipelines.md)

Build one generic pipeline that loads every Cartwise source from a control table, and audits each run.

## Objectives

- Use parameters, variables and expressions
- Combine Lookup and ForEach
- Branch with If and Switch, loop with Until
- Call child pipelines
- Write audit rows for every run

## Lab: Metadata-driven ingestion framework

Time: about 2 hours.

1. Run control/etl_control.sql in Azure SQL
2. Build pl_load_one with a Switch for FILE, SQL and REST
3. Build pl_master: Lookup, ForEach, Execute Pipeline
4. Write one audit row per source per run
5. Run it and check every source landed in bronze
6. Add a new source with one INSERT and run again

### Done when

- [ ] All 10 sources load
- [ ] Audit table has a row per source
- [ ] New source loads without editing pipelines

## Checkpoint: Expected audit rows

| Source | Rows written |
| --- | --- |
| stores | 60 |
| products | 1,500 |
| customers | 20,000 |
| orders_sql (first run) | 100,000 |
| suppliers_api | 80 |

File sources with many files report rows per copy; sum them per run.

## Reference: today's demo (Add a source with one INSERT)

```
INSERT INTO dbo.etl_control (source_name, source_type, source_container,
  source_path, file_format, sink_container, sink_path, load_type, priority)
VALUES ('stores_copy', 'FILE', 'landing', 'stores.csv', 'CSV',
        'bronze', 'stores_copy/', 'FULL', 15);

-- trigger pl_master: the new source loads with no pipeline change
SELECT source_name, status, rows_written FROM dbo.etl_audit ORDER BY audit_id DESC;
```

## Code in this repo

- [`adf/`](../../adf/)
- [`data/control/`](../../data/control/)

Previous: [Day 27](../day27/README.md) · Next: [Day 29](../day29/README.md)
