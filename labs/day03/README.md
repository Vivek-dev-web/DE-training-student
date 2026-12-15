# Day 3: pandas and data profiling

*Week 1 · Python for data engineering · Day 3* · [Slides (PDF)](../../slides/week01/day03-pandas-and-data-profiling.pdf) · [Concept notes](../../notes/week01/day03-pandas-and-data-profiling.md)

Load Cartwise into pandas, profile every dataset and find the problems hidden in it.

## Objectives

- Load files into DataFrames with the right data types
- Find missing values, duplicates and invalid values
- Clean strings and dates
- Join and aggregate data with merge and groupby
- Know when data has outgrown pandas

## Lab: Profile every Cartwise dataset

Time: about 2 hours.

1. Load customers, products, stores, all orders and all order items
2. For each dataset, record rows, columns, nulls per column and duplicate keys
3. Find invalid values: negative prices, zero quantities
4. Find orphan customer IDs in orders
5. Find orders whose date doesn’t match their file (late arrivals)
6. Write profiling_report.md: one row per issue with dataset, rows affected and how you found it

### Done when

- [ ] The report lists at least 6 issues
- [ ] Every issue has a row count
- [ ] Code is committed

## Checkpoint: What you should have found

| Dataset | Issue | Rows |
| --- | --- | --- |
| customers | Missing city | 600 |
| customers | Email shared by more than one customer | 800 rows (400 emails) |
| products | Negative unit price | 8 |
| products | Missing category | 15 |
| orders | Customer ID not in customers | 280 |
| orders | Order date earlier than its file’s date | 1,485 |
| order_items | Quantity of zero | 512 |

Mixed-case names are the eighth issue; how you count them depends on your rule.

## Reference: today's demo (Profile customers.csv in five lines)

```
cust = pd.read_csv("cartwise_data/customers.csv", dtype="string")

print(cust.isna().sum()[lambda s: s > 0])           # city: 600
print(cust.duplicated("email", keep=False).sum())   # 800
print((cust["first_name"].str.isupper()).sum())     # all-caps names
print(cust["loyalty_tier"].value_counts())
```

## Code in this repo

- [`python/cartwise_validator/`](../../python/cartwise_validator/)

Previous: [Day 2](../day02/README.md) · Next: [Day 4](../day04/README.md)
