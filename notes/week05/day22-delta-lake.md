# Day 22 concept notes: Delta Lake

*Week 5 · Azure Databricks* · Reading time about 13 minutes ·
[Slides](../../slides/week05/day22-delta-lake.pdf) · [Lab](../../labs/day22/README.md)

On day 6 a data lake was "cheap storage with no transactions", and a lakehouse was "a lake plus a table format".
Today you meet that table format. **Delta Lake** is what makes files in ADLS behave like database tables:
all-or-nothing writes, updates and deletes, history and schema rules. It is the default table format on
Databricks and in Microsoft Fabric, so what you learn here applies to both.

## 1. Parquet plus a transaction log

A Delta table is a folder containing two things:

- **Parquet data files**, holding the rows.
- A **`_delta_log/` folder** of numbered JSON commit files (`00000000000000000000.json`, `…001.json`, …), plus
  periodic checkpoint files that summarise the log so readers do not replay thousands of commits.

Each commit records which data files were **added** and which were **removed**, along with the schema, statistics
and the operation that caused it. The current table is "every file added and not since removed, as of the latest
commit". Delta never edits a Parquet file in place. An `UPDATE` writes new files containing the changed rows and
records the old files as removed.

This design gives you, almost for free:

- **Atomicity**: a write is invisible until its commit file appears. A job that crashes halfway leaves stray files
  but no commit, so readers never see half a write.
- **Isolation**: readers always see a complete version; writers that conflict are detected through optimistic
  concurrency control, and one of them retries or fails rather than corrupting the table.
- **History**: old versions remain readable as long as their files exist.
- **Data skipping**: per-file minimum and maximum statistics in the log let queries skip files, the same idea as
  Snowflake's micro-partition pruning on day 8.

You can see all of this. `DESCRIBE HISTORY` lists every commit, and `DESCRIBE DETAIL` shows the location, file
count and size.

## 2. MERGE: upserts on the lake

Plain Parquet folders cannot update one row. Delta can, and `MERGE` is how CDC is applied on a lakehouse, the same
statement you wrote in Snowflake on day 11:

```sql
MERGE INTO cartwise.silver.customers t
USING (
  SELECT * FROM cartwise.bronze.customers_cdc
  QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY change_ts DESC) = 1
) s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED AND s.op = 'U' THEN UPDATE SET
  t.city = coalesce(s.city, t.city),
  t.loyalty_tier = coalesce(s.loyalty_tier, t.loyalty_tier)
WHEN NOT MATCHED AND s.op = 'I' THEN INSERT (...) VALUES (...);
```

The same rules apply as in Snowflake: **one source row per key** (deduplicate first, or the merge fails), handle
partial updates with `coalesce`, and decide on purpose what happens to updates for deleted keys. Applied one file
at a time, the seven Cartwise CDC files give 20,738 customers, exactly the Snowflake answer on day 11. Matching
answers across platforms is how you know both implementations are right.

Delta adds `WHEN NOT MATCHED BY SOURCE`, which acts on target rows the source does not mention. With a full
snapshot as the source, it deletes rows that have disappeared.

Under the hood a `MERGE` rewrites every data file that contains a matched row. Merging a few changes into a huge
table can therefore rewrite a lot of data. Keeping the table clustered on the merge key and enabling **deletion
vectors** (which mark deleted rows without rewriting files, on by default for new tables on current runtimes)
both reduce that cost.

## 3. Time Travel and RESTORE

Because old files stay until cleaned up, you can query earlier versions:

```sql
DESCRIBE HISTORY cartwise.silver.customers;
SELECT COUNT(*) FROM cartwise.silver.customers VERSION AS OF 0;
SELECT * FROM cartwise.silver.customers TIMESTAMP AS OF '2026-12-14T10:00:00';

UPDATE cartwise.silver.customers SET city = 'Pune';          -- oops, no WHERE
RESTORE TABLE cartwise.silver.customers TO VERSION AS OF 3;  -- back to before the mistake
```

`RESTORE` is itself a new commit, so you can undo a restore too. Compare this with Snowflake on day 10: the idea is
the same, but Snowflake needs a clone and a swap, while Delta restores in place.

## 4. Schema enforcement and evolution

By default Delta **enforces** the table schema: a write with an unexpected column or an incompatible type fails.
That protects silver and gold tables from a vendor quietly adding or renaming fields.

When a change is expected, you allow it explicitly. From 2026-08-30 Cartwise payments carry a new field,
`loyalty_points_redeemed`:

```python
(payments_after_aug30.write
    .format("delta")
    .mode("append")
    .option("mergeSchema", "true")
    .saveAsTable("cartwise.bronze.payments"))
```

`mergeSchema` adds the new column; earlier rows read it as null (36,207 rows have a value). Adding columns is safe.
Renaming, dropping or changing types is different: it needs **column mapping** (a table feature) or a rewrite with
`overwriteSchema`, and it can break every query downstream, so treat it as a deliberate migration.

A common policy: allow evolution in bronze, where data should land whatever arrives, and enforce strictly in
silver and gold, where downstream users depend on the shape.

## 5. Keeping tables fast and tidy

**Small files.** Frequent small writes, such as streaming every few minutes, produce many small files, which slow
reads (day 19). `OPTIMIZE` compacts them into larger files and returns metrics showing how many files it removed
and added. **Auto-compaction** and **optimised writes** can do this during writes.

**Layout.** Older Delta tables used `PARTITIONED BY` (folders per value) and `ZORDER BY` (co-locating related
values) to help data skipping. **Liquid clustering** replaces both for most new tables:

```sql
CREATE TABLE cartwise.silver.orders
CLUSTER BY (order_date)
AS SELECT *, to_date(order_ts) AS order_date FROM cartwise.bronze.orders;
```

Clustering keys can be changed later without rewriting the table, and Databricks clusters data incrementally as it
is written and optimised. Use it on large tables you filter or merge by a few columns. Small tables, like most of
Cartwise, need nothing.

**VACUUM.** Removed files stay on storage until `VACUUM` deletes files no longer referenced and older than the
retention threshold (7 days by default). After vacuuming, Time Travel cannot reach versions whose files are gone.
Never set the retention close to zero on a table with running readers or streams.

On Unity Catalog managed tables, **predictive optimization** can run `OPTIMIZE` and `VACUUM` for you automatically.

## 6. Change data feed

Setting `delta.enableChangeDataFeed = true` makes Delta record row-level changes (inserts, updates with before and
after values, deletes) for each commit. Downstream jobs can then read only what changed in silver since their last
run instead of re-reading the whole table, which is how incremental processing continues past the first layer.

## Common mistakes

- Merging a source with several rows per key.
- Editing files in `_delta_log` or deleting Parquet files by hand.
- Turning on `mergeSchema` everywhere, so silver tables drift silently.
- Partitioning small tables, or partitioning by high-cardinality columns.
- Never running `OPTIMIZE` on tables written in small batches.
- `VACUUM` with very short retention, breaking Time Travel and running readers.

## Check your understanding

1. How does the transaction log make a write atomic?
2. What does `UPDATE` actually do to Parquet files?
3. Why do Snowflake and Delta both give 20,738 customers after the CDC files?
4. When would you use `mergeSchema`, and where would you avoid it?
5. What does `VACUUM` remove, and what do you lose afterwards?

<details><summary>Answers</summary>

1. Changes become visible only when the commit file is written; without it, readers ignore the new files.
2. It writes new files with the changed rows and records the old files as removed.
3. Both apply the same logic, one `MERGE` per file keeping the latest change per customer.
4. When new columns are expected, typically in bronze; avoid it in silver and gold where the schema is a contract.
5. Data files no longer referenced and older than the retention; Time Travel to versions that needed them.

</details>

## Interview questions

- What is Delta Lake, and how does it provide ACID transactions on object storage?
- How would you implement an upsert on a data lake?
- Compare partitioning, Z-ordering and liquid clustering.

## Go deeper

- [Delta Lake documentation](https://docs.delta.io/latest/index.html), including
  [table batch reads and writes](https://docs.delta.io/latest/delta-batch.html) and
  [MERGE](https://docs.delta.io/latest/delta-update.html)
- Azure Databricks: [liquid clustering](https://learn.microsoft.com/en-us/azure/databricks/delta/clustering),
  [predictive optimization](https://learn.microsoft.com/en-us/azure/databricks/optimizations/predictive-optimization),
  [change data feed](https://learn.microsoft.com/en-us/azure/databricks/delta/delta-change-data-feed)
- [DE Mastery, Lakehouse and open table formats track](https://adavoudi.info/de-mastery/): modules on commits and
  concurrency, row-level changes and table maintenance
