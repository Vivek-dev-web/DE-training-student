# Quiz 7: Week 7: Advanced ADF

Day 35 · 20 minutes · 15 questions · one answer each.

**1. A tumbling window trigger differs from a schedule trigger because it…**

- A. Cannot run daily
- B. Has no parameters
- C. Needs an event
- D. Has fixed, non-overlapping windows with state, retries and backfill

**2. A storage event trigger fires on…**

- A. Blob created or deleted events
- B. SQL changes
- C. Manual runs
- D. A timer

**3. Running pl_orders_incremental twice in a row copies how many rows the second time?**

- A. Half
- B. It fails
- C. All rows
- D. 0

**4. Why look up the new watermark before the copy rather than after?**

- A. Speed
- B. It is required
- C. Rows arriving during the copy are not skipped next time
- D. Style

**5. A managed virtual network in ADF gives you…**

- A. On-premises access
- B. Faster triggers
- C. Free compute
- D. Private endpoints from the Azure IR to your stores

**6. Which identity should ADF use for ADLS and Azure SQL?**

- A. Its system-assigned managed identity
- B. A shared admin user
- C. Account keys
- D. SAS tokens

**7. Where do ADF run logs go for queries and alerts across runs?**

- A. Azure SQL
- B. Git
- C. Key Vault
- D. Log Analytics through diagnostic settings

**8. Which KQL operator groups failures by pipeline?**

- A. extend
- B. summarize count() by PipelineName
- C. project
- D. take

**9. Retry policy on an activity helps with…**

- A. Missing permissions
- B. Bad data
- C. Wrong SQL
- D. Transient errors such as throttling

**10. Data Integration Units (DIUs) control…**

- A. Copy activity compute power
- B. Trigger frequency
- C. Function scale
- D. Data flow cluster size

**11. The cheapest way to avoid re-copying unchanged files is…**

- A. Bigger DIUs
- B. More parallel ForEach
- C. A data flow
- D. Incremental copy by last modified time or watermark

**12. A global parameter such as env is useful because…**

- A. It speeds runs
- B. It replaces linked services
- C. It is secret
- D. Every pipeline reads it and CI/CD can override it per environment

**13. The ADF change data capture resource (preview) is…**

- A. A top-level resource that continuously moves changes without a pipeline
- B. A dataset
- C. A linked service type
- D. A trigger

**14. pl_daily runs the Databricks job after ingest with dependency…**

- A. Completed
- B. Succeeded
- C. Failed
- D. Skipped

**15. Which is a valid way to reuse logic across pipelines?**

- A. Triggers
- B. Global variables only
- C. Execute Pipeline with parameters, as pl_master calls pl_load_one
- D. Copy-paste activities
