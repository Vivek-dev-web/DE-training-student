# Quiz 5: Week 5: Azure Databricks

Day 25 · 20 minutes · 15 questions · one answer each.

**1. In Unity Catalog the three-level name is…**

- A. database.table.column
- B. account.catalog.table
- C. workspace.schema.table
- D. catalog.schema.table

**2. What lets Databricks read ADLS without keys?**

- A. A public container
- B. A SAS token in a notebook
- C. An access connector with a storage credential and external location
- D. A mount with an account key

**3. Delta MERGE is used on day 22 to…**

- A. Vacuum files
- B. Upsert and delete customers from CDC
- C. Append only
- D. Create schemas

**4. Time Travel in Delta reads…**

- A. Git history
- B. Only the current version
- C. A table VERSION AS OF or TIMESTAMP AS OF
- D. Snowflake history

**5. Auto Loader tracks which files it has processed using…**

- A. Event Hubs offsets
- B. Its checkpoint
- C. ADF
- D. File names in a table you maintain

**6. A watermark in Structured Streaming…**

- A. Sets cluster size
- B. Bounds how late events can arrive so state can be dropped
- C. Encrypts data
- D. Names the stream

**7. Lakeflow Spark Declarative Pipelines were previously called…**

- A. Photon
- B. Auto Loader
- C. Workflows
- D. Delta Live Tables

**8. AUTO CDC (formerly APPLY CHANGES) with STORED AS SCD TYPE 2…**

- A. Keeps history with start and end columns
- B. Deletes history
- C. Only appends
- D. Overwrites rows

**9. An expectation with ON VIOLATION DROP ROW…**

- A. Warns only
- B. Drops bad rows and records metrics
- C. Fails the pipeline
- D. Quarantines the table

**10. A materialized view in a pipeline is best for…**

- A. Append-only ingestion
- B. Raw files
- C. Secrets
- D. Aggregates that are recomputed or incrementally refreshed

**11. Declarative Automation Bundles (formerly Asset Bundles) describe…**

- A. Jobs, pipelines and artifacts as code per target
- B. Clusters only
- C. Unity Catalog grants only
- D. Notebooks only

**12. OPTIMIZE on a Delta table…**

- A. Changes the schema
- B. Adds columns
- C. Deletes old versions
- D. Compacts small files

**13. dbt on Databricks uses which adapter?**

- A. dbt-spark only
- B. dbt-databricks
- C. dbt-duckdb
- D. dbt-snowflake

**14. A SQL warehouse in Databricks is meant for…**

- A. BI and SQL queries
- B. Running notebooks in Scala
- C. Training models
- D. Streaming jobs

**15. Which job task runs the wheel's cartwise-summary entry point?**

- A. sql_task
- B. python_wheel_task
- C. pipeline_task
- D. notebook_task
