# Day 43 — legacy package spec: `Load_FactSales.dtsx`

This is the export of a nightly SSIS package from Cartwise's old on-premises warehouse (SQL Server 2014,
scheduled by SQL Server Agent job `DW_Nightly`, step 3 of 5). You do not have the `.dtsx` file; you have this
spec, which is what a real assessment usually starts from.

## Control flow

| # | Task | Type | Details |
| --- | --- | --- | --- |
| 1 | `SQL - Truncate stg_sales` | Execute SQL | `TRUNCATE TABLE stg.sales_lines;` |
| 2 | `DFT - Load stg_sales` | Data Flow | See below |
| 3 | `SQL - Merge FactSales` | Execute SQL | Calls `dw.usp_merge_fact_sales` (below) |
| 4 | `SQL - Update DimCustomer` | Execute SQL | Calls `dw.usp_scd2_dim_customer` |
| 5 | `SMTP - Failure mail` | Send Mail | On failure of any task, to dw-support@cartwise.example |

Package variables: `User::LoadDate` (defaults to yesterday), `User::RowsLoaded`.

## Data flow `DFT - Load stg_sales`

| Component | Type | Logic |
| --- | --- | --- |
| `SRC orders` | OLE DB Source | `SELECT * FROM src.orders WHERE order_status = 'Completed'` |
| `SRC order_items` | OLE DB Source | `SELECT * FROM src.order_items` |
| `MJ orders-items` | Merge Join (inner) | On `order_id`; both inputs sorted on `order_id` |
| `LKP customer` | Lookup, full cache | `src.customers` on `customer_id`. **No match → redirect to error output** |
| `LKP product` | Lookup, full cache | `src.products` on `product_id`, returns `cost_price`. No match → fail component |
| `DER line values` | Derived Column | `order_date = (DT_DBDATE)order_ts`; `gross_margin = line_total - quantity * cost_price` |
| `CNT rows` | Row Count | Into `User::RowsLoaded` |
| `DST stg_sales` | OLE DB Destination | `stg.sales_lines`, fast load, batch 10,000 |
| `DST lookup errors` | Flat File Destination | `\\dwfs01\rejects\customer_nomatch_YYYYMMDD.csv` |

## Stored procedures

`dw.usp_merge_fact_sales` — MERGE `stg.sales_lines` into `dw.FactSales` on `order_item_id`; update every
column when matched, insert when not matched. **Rows whose customer lookup failed are not in staging, so they
never reach the fact table**, but the old team re-added them by hand each month from the reject files.
The reference output below includes them, as the business expects.

`dw.usp_scd2_dim_customer` — classic SCD2 on `city`, `loyalty_tier`, `email`: close the current row
(`valid_to = GETDATE()`, `is_current = 0`) and insert a new one.

## Known quirks (found by the previous team)

1. 8 products have negative `unit_price`; the package loads them unchanged.
2. Late-arriving orders (`updated_at` days after `order_ts`) are only picked up because the source query has
   no date filter — the "incremental" load actually re-reads everything every night.
3. Orders whose customer is missing are redirected (see above): the monthly manual fix is undocumented.

## Reference output

`legacy_reference_by_day.csv` holds the old system's `dw.FactSales` totals per `order_date`
(90 days, Completed orders, including the re-added orphan-customer rows):

| Measure | Expected |
| --- | --- |
| Order lines | 232,544 |
| Orders | 93,053 |
| Revenue | 51,314,271.81 INR |
| Quantity | 422,529 |

Your rebuilt job must reproduce every row of that file. Use the reconciliation queries on the day 43 slides.
Decide — and write down in your migration note — how the new design treats orphan-customer orders, instead
of copying the manual fix.
