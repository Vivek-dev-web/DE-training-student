# Quiz 2: Week 2: Snowflake foundations

Day 10 · 20 minutes · 15 questions · one answer each.

**1. Snowflake separates storage from…**

- A. Security
- B. Compute (virtual warehouses)
- C. Networking
- D. Metadata

**2. Which object caps the credits a warehouse can spend?**

- A. Network rule
- B. Resource monitor
- C. Masking policy
- D. Stage

**3. Which role should own the warehouses and databases in the bootstrap script?**

- A. SYSADMIN (or a custom role under it)
- B. ACCOUNTADMIN for everything
- C. ORGADMIN
- D. PUBLIC

**4. What is the grain of fct_sales?**

- A. One row per order line
- B. One row per order
- C. One row per customer
- D. One row per day

**5. COPY INTO skips a file it has already loaded because…**

- A. The stage deletes it
- B. Load metadata remembers files for 64 days
- C. It checks file names in Git
- D. It hashes every row

**6. Which column type holds the semi-structured payments JSON?**

- A. BINARY
- B. GEOGRAPHY
- C. TEXT
- D. VARIANT

**7. LATERAL FLATTEN on payments.attempts produces…**

- A. A single array
- B. An error for nulls
- C. One row per payment
- D. One row per attempt

**8. Time Travel lets you…**

- A. Mask columns
- B. Query a table as it was earlier
- C. Schedule tasks
- D. Clone to another account

**9. A zero-copy clone costs extra storage when…**

- A. Never
- B. It is created
- C. Either side changes data
- D. It is queried

**10. Which kind of table is best for a short-lived staging copy that needs no Fail-safe?**

- A. Hybrid
- B. Transient
- C. External
- D. Permanent

**11. A star schema puts descriptive attributes in…**

- A. Fact tables
- B. Dimension tables
- C. Views only
- D. Bridge tables only

**12. Why use a file format object instead of options in every COPY?**

- A. Encryption
- B. Faster loads
- C. Reuse and one place to change parsing rules
- D. It is required

**13. What does VALIDATION_MODE = RETURN_ERRORS do?**

- A. Retries errors
- B. Deletes bad files
- C. Loads good rows only
- D. Checks files without loading them

**14. Auto-suspend on a warehouse saves money by…**

- A. Compressing data
- B. Stopping billing when idle
- C. Lowering storage price
- D. Caching results

**15. The result cache returns a query instantly when…**

- A. Always
- B. The same query runs on unchanged data
- C. The table is clustered
- D. The warehouse is large
