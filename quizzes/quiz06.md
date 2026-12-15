# Quiz 6: Week 6: ADF and Azure Functions

Day 30 · 20 minutes · 15 questions · one answer each.

**1. Which integration runtime reaches an on-premises SQL Server?**

- A. Managed VNet IR only
- B. Self-hosted IR
- C. Azure IR
- D. Azure-SSIS IR

**2. Linked services describe…**

- A. Alerts
- B. Data shapes
- C. Connections to stores and compute
- D. Schedules

**3. Why parameterise datasets with container, folder and file?**

- A. It is required
- B. One dataset serves every source in the framework
- C. Speed
- D. Security

**4. In pl_master, which activity reads dbo.etl_control?**

- A. Web
- B. Lookup
- C. Copy
- D. Get Metadata

**5. ForEach with isSequential false and batchCount 4…**

- A. Runs 4 times
- B. Runs up to 4 iterations in parallel
- C. Runs one at a time
- D. Retries 4 times

**6. How do you add a new source to the framework?**

- A. Insert one row into etl_control
- B. Clone pl_load_one
- C. Create a new trigger
- D. Edit pl_master

**7. Where should the Function key used by ADF be stored?**

- A. In Key Vault, referenced by the linked service
- B. In a global parameter
- C. In the pipeline JSON
- D. In Git

**8. Why does the validate function always return HTTP 200 with a status field?**

- A. HTTP codes are not allowed
- B. Speed
- C. Caching
- D. So ADF can branch on PASS or FAIL instead of treating it as an activity failure

**9. The Python v2 programming model declares triggers with…**

- A. function.json files
- B. Decorators in function_app.py
- C. ARM templates
- D. host.json

**10. A Fail activity is used to…**

- A. Send email
- B. End a run as failed with your own message and code
- C. Skip activities
- D. Retry

**11. Dependency condition Completed means the next activity runs…**

- A. Only on failure
- B. Only when skipped
- C. On success or failure
- D. Only on success

**12. Mapping data flows run on…**

- A. Azure Functions
- B. Spark clusters managed by ADF
- C. The self-hosted IR
- D. SQL Database

**13. In the SCD2 data flow, negative prices go to…**

- A. A reject file via conditional split
- B. dim_product
- C. Nowhere
- D. The audit table

**14. An Alter Row transformation…**

- A. Renames columns
- B. Filters nulls
- C. Sorts rows
- D. Marks rows for insert, update, delete or upsert

**15. Which store does each pipeline run write audit rows to?**

- A. Log Analytics
- B. Key Vault
- C. A CSV in landing
- D. dbo.etl_audit in Azure SQL
