# Quiz 3: Week 3: Snowflake advanced and dbt

Day 15 · 20 minutes · 15 questions · one answer each.

**1. A stream on customers_cdc shows rows until…**

- A. A DML statement that reads it commits
- B. Someone runs SELECT on it
- C. Midnight
- D. The warehouse suspends

**2. Why is customers_current 20,738 and not 20,734 after the 7 CDC files?**

- A. Duplicate inserts
- B. Time zone shift
- C. Rounding
- D. In 4 cases a later update in the same file hides a delete

**3. A dynamic table refreshes based on…**

- A. Stream offsets you manage
- B. Its target lag
- C. Manual calls only
- D. A cron expression

**4. Which policy hides email from roles that are not allowed to see it?**

- A. Masking policy
- B. Row access policy
- C. Network policy
- D. Password policy

**5. A row access policy for store managers filters…**

- A. Stages
- B. Warehouses
- C. Rows by a mapping table
- D. Columns

**6. Snowpark DataFrame code runs…**

- A. Inside Snowflake's warehouse
- B. In ADF
- C. In Databricks
- D. On your laptop

**7. In dbt, ref('stg_orders') gives you…**

- A. A test
- B. A copy of the data
- C. Dependency order and the right schema per target
- D. A hard-coded table name

**8. Where are sources such as raw.cartwise.orders declared?**

- A. profiles.yml
- B. A sources .yml file
- C. packages.yml
- D. dbt_project.yml

**9. An incremental model with unique_key order_item_id…**

- A. Appends duplicates
- B. Merges new and changed rows on that key
- C. Rebuilds every run
- D. Deletes old rows

**10. dbt snapshots implement…**

- A. SCD type 2
- B. Partitioning
- C. SCD type 1
- D. Clustering

**11. Which command runs seeds, models, snapshots and tests in DAG order?**

- A. dbt compile
- B. dbt test
- C. dbt run
- D. dbt build

**12. A test with severity warn…**

- A. Reports without failing
- B. Is skipped
- C. Fails the run
- D. Deletes bad rows

**13. What does generate_schema_name control?**

- A. Table names
- B. Warehouse size
- C. Test names
- D. Which schema each model lands in

**14. Clustering keys help most on…**

- A. Temporary tables
- B. Small tables
- C. Large tables filtered on the key
- D. Views

**15. Which dbt package gives date_spine and generic tests such as accepted_range?**

- A. dbt_utils
- B. dbt_snowflake
- C. dbt_core
- D. dbt_expectations only
