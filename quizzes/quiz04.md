# Quiz 4: Week 4: PySpark

Day 20 · 20 minutes · 15 questions · one answer each.

**1. Which part of a Spark application plans the work?**

- A. Executor
- B. Shuffle service
- C. Driver
- D. Worker disk

**2. Transformations are lazy. What triggers execution?**

- A. withColumn()
- B. select()
- C. An action such as count() or write
- D. filter()

**3. Why pass an explicit schema to spark.read.csv?**

- A. No inference pass and stable types
- B. Prettier output
- C. It is required
- D. Encryption

**4. mode PERMISSIVE with _corrupt_record lets you…**

- A. Drop bad JSON silently
- B. Keep bad lines in a column for quarantine
- C. Fix JSON automatically
- D. Fail fast

**5. Orders with no matching customer are found with a…**

- A. cross join
- B. full join
- C. left_anti join
- D. inner join

**6. Why broadcast stores in build_sales_lines?**

- A. To cache it on disk
- B. It is small, so each executor gets a copy and no shuffle is needed
- C. It is large
- D. To sort it

**7. A 7-day rolling sum per store needs…**

- A. A UDF
- B. groupBy only
- C. A window partitioned by store, ordered by date, with a row frame
- D. collect()

**8. Which change most often fixes a skewed join?**

- A. Adaptive query execution skew handling or salting
- B. Fewer partitions
- C. More driver memory
- D. Disabling caching

**9. What does cache() do?**

- A. Keeps a DataFrame in memory after the first action
- B. Writes to Delta
- C. Repartitions
- D. Runs immediately

**10. Python UDFs are slow mainly because…**

- A. Rows move between the JVM and Python
- B. They run on the driver
- C. They are interpreted twice
- D. They cannot be cached

**11. How many sessions does the day 18 lab find?**

- A. 30,309
- B. 249,850
- C. 199,615
- D. 100,000

**12. Why keep transforms as functions in cartwise_transforms instead of notebooks?**

- A. Notebooks cannot run Spark
- B. Faster
- C. They can be unit tested and reused in Databricks and Fabric
- D. Smaller clusters

**13. A local SparkSession for tests is best created…**

- A. Once per session in a pytest fixture
- B. Never
- C. Once per test
- D. In every function

**14. repartition(n) versus coalesce(n):**

- A. They are identical
- B. repartition shuffles; coalesce only merges partitions
- C. Neither changes partitions
- D. coalesce shuffles

**15. Schema evolution in payments means…**

- A. Newer records add fields older ones lack
- B. Types change randomly
- C. Rows are deleted
- D. Keys change
