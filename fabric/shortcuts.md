# Day 46 — shortcuts to ADLS silver

1. Lakehouse `lh_cartwise` → **Tables** → **New shortcut** → **Azure Data Lake Storage Gen2**.
2. URL `https://st<you>devcartwise.dfs.core.windows.net`, authentication **Organizational account** (or a
   workspace identity with Storage Blob Data Reader on the account).
3. Pick the Delta folders `silver/orders`, `silver/order_items`, `silver/customers`, `silver/stores`.
   They must be Delta tables (written by the day 22–24 Databricks jobs) to appear under **Tables**;
   plain CSV/Parquet folders go under **Files** instead.
4. SQL analytics endpoint:

```sql
SELECT 'orders' AS t, COUNT(*) AS n FROM orders
UNION ALL SELECT 'order_items', COUNT(*) FROM order_items
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'stores', COUNT(*) FROM stores;
```

If Unity Catalog manages the silver tables, use the table's storage location from
`DESCRIBE DETAIL cartwise.silver.orders` as the shortcut path.
