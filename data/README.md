# Cartwise Retail dataset pack

Synthetic data for the **Modern Data Engineering Bootcamp** (Python, PySpark, Snowflake,
Azure Databricks, dbt, Azure Data Factory, Azure Functions, Git and Azure DevOps).

Cartwise Retail is a fictional chain of 60 grocery and household stores in 10 Indian
cities, with an online shop and an app. All people, emails, phone numbers and payment
details are randomly generated.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate    # Windows: py -3 -m venv .venv; .venv\Scripts\Activate.ps1
pip install numpy pandas pyarrow
python generate_data.py                  # default size, seed 42  -> ./cartwise_data
python generate_data.py --scale 10       # 10x rows for performance labs (days 12, 19, 35, 41)
```

Same seed and scale always produce identical files, so every learner works on the same data.
Default size is about 105 MB uncompressed.

## Files

| Path | Format | Default rows | Grain / key |
| --- | --- | --- | --- |
| `stores.csv` | CSV | 60 | one row per store, `store_id` |
| `products.csv` | CSV | 1,500 | one row per product, `product_id` |
| `customers.csv` | CSV | 20,000 | one row per customer, `customer_id` |
| `customers_cdc/customers_cdc_YYYY-MM-DD.csv` | CSV, 7 files | ~600 per day | one change event; `op` = I, U or D; `change_ts` |
| `suppliers/page_N.json` | JSON, 4 pages | 80 | REST-style pages with `next_page` link |
| `orders/orders_YYYY-MM-DD.csv` | CSV, 90 files | ~100,000 | one row per order, `order_id` |
| `order_items/order_items_YYYY-MM-DD.csv` | CSV, 90 files | ~250,000 | one row per order line, `order_item_id` |
| `payments.jsonl` | JSON lines | 100,000 | one payment per order, nested `amount`, `method`, `attempts` |
| `clickstream/events_YYYY-MM-DD.jsonl` | JSON lines, 90 files | ~200,000 | one web/app event, `event_id` |
| `inventory/inventory_YYYY-MM-DD.parquet` | Parquet, 7 files | 30,000 per day | store x product daily snapshot |
| `control/etl_control.sql` | T-SQL | 10 sources | ADF metadata-driven control and audit tables (day 28) |
| `control/azure_sql_source.sql` | T-SQL | - | `dbo.orders` source table with change tracking (days 26-31) |

Orders cover 2026-07-01 to 2026-09-28. Customer CDC files follow on 2026-09-29 to 2026-10-05.
Inventory snapshots cover the last 7 order days.

## Planted data issues (for testing and error-handling labs)

| Dataset | Issue |
| --- | --- |
| customers | duplicate emails across different customer IDs; null `city`; names in all upper or all lower case |
| customers_cdc | updates to customers already deleted; rows out of order; some `change_ts` values a day late |
| products | negative `unit_price`; missing `category` |
| suppliers | phone numbers in six different formats |
| orders | late-arriving orders written to a later day's file; `customer_id` values not in customers |
| order_items | lines with `quantity = 0` |
| payments | new field `loyalty_points_redeemed` appears from 2026-08-30 (schema evolution) |
| clickstream | truncated JSON lines; exact duplicate events |
| inventory | negative `on_hand_qty` |

Finding and counting these is part of the labs; each lab's checkpoint gives the numbers to match.

## Serving the supplier "API" locally (day 4)

```bash
cd cartwise_data/suppliers && python -m http.server 8000
# GET http://localhost:8000/page_1.json -> follow next_page until it is null
```

In Azure (day 27) upload `suppliers/` to a storage container or static website and point the
ADF REST connector's pagination rule at `$.next_page`.
