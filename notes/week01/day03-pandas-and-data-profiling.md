# Day 3 concept notes: pandas and data profiling

*Week 1 · Python for data engineering* · Reading time about 13 minutes ·
[Slides](../../slides/week01/day03-pandas-and-data-profiling.pdf) · [Lab](../../labs/day03/README.md)

Yesterday you checked whether files are *readable*. Today you check whether the data in them is *right*.
Profiling means measuring a dataset before you trust it: how many rows, which columns have gaps, which keys
repeat, which values make no business sense. The profiling report you write today drives the data model you
design on day 6, and most of the issues you find become dbt tests in week 3.

## 1. What pandas gives you

pandas is a Python library for working with tables in memory. Its central object, the **DataFrame**, is a table
with named columns, where each column has one data type. If you have used Excel pivot tables or SQL, most of
pandas will feel familiar; the difference is that every step is code you can rerun, review and test.

Two ideas make pandas fast and readable:

- **Columns, not loops.** `orders["order_total"] * 1.18` multiplies a whole column at once in compiled code.
  Writing a Python `for` loop over rows is usually 10 to 100 times slower.
- **Chaining.** Most methods return a new DataFrame, so a transformation reads top to bottom as a sequence of
  steps.

## 2. Load with the right types

`pd.read_csv` guesses each column's type. The guesses are often fine for amounts and dates and often wrong for
identifiers. A customer ID such as `0001234` read as a number becomes `1234`; a phone number loses its leading
zero; a column with one stray letter becomes text when you expected numbers.

Say what you know instead of letting pandas guess:

```python
import pandas as pd

cust = pd.read_csv(
    "data/cartwise_data/customers.csv",
    dtype={"customer_id": "string", "phone": "string"},
    parse_dates=["signup_date"],
)
cust.info()                    # columns, types, non-null counts, memory
cust.describe(include="all")   # counts, unique values, min/max, top values
```

`info()` and `describe()` are your first look at any dataset. Read them carefully: a column with fewer non-null
values than rows has gaps, and a numeric column whose minimum is negative may hold impossible values.

The `"string"` dtype is pandas' dedicated text type. It handles missing values consistently (`<NA>`) and makes it
obvious which columns are text.

## 3. The profiling checklist

Profiling is systematic. For every dataset, answer the same questions.

**Size and shape.** How many rows and columns? Does that match what the source system says it sent?

**Completeness.** Which columns have missing values, and how many?

```python
cust.isna().sum()                       # nulls per column
cust.isna().mean().round(3)             # share of nulls per column
```

**Uniqueness.** Is the key unique? Are there values that *should* be unique but are not?

```python
cust["customer_id"].is_unique                          # the primary key
dupes = cust[cust.duplicated("email", keep=False)]     # every row sharing an email
print(dupes["email"].nunique(), "emails shared by", len(dupes), "customers")
```

`keep=False` marks *every* copy of a duplicate, not just the second one, which is what you want when you need
to look at all of them. In Cartwise this finds 400 emails shared by 800 customers: the same people registered
twice. That is the starting point of the Customer 360 capstone.

**Validity.** Are values inside the range the business allows?

```python
products[products["unit_price"] < 0]          # negative prices
items[items["quantity"] == 0]                 # order lines for nothing
orders["channel"].value_counts()              # unexpected categories?
```

**Consistency.** Do related datasets agree with each other? That needs joins (section 5).

**Timeliness.** Is each record where and when you expect it? Late-arriving orders, written to a later day's file
than the day they happened, are a timeliness problem.

Write every finding down with the dataset, the rule, how many rows it affects and how you found it. A finding
without a row count cannot be prioritised; a finding without the query cannot be checked again next month.

## 4. Cleaning strings and dates

pandas exposes string methods through `.str` and date methods through `.dt`, both of which work on whole
columns.

```python
cust["first_name_clean"] = cust["first_name"].str.strip().str.title()

orders["order_ts"] = pd.to_datetime(orders["order_ts"])
orders["order_date"] = orders["order_ts"].dt.date
orders["hour"] = orders["order_ts"].dt.hour
```

**Clean into a new column and keep the raw one.** If your cleaning rule turns out to be wrong (title case
breaks "McDonald" and "D'Souza"), you can fix the rule and rerun it. If you overwrote the original, it is gone.
This habit becomes the bronze/silver split in the lakehouse: bronze keeps data exactly as it arrived, silver
holds the cleaned version.

## 5. Joins that find problems

`merge` is SQL's `JOIN` for DataFrames. With `indicator=True` it adds a `_merge` column saying whether each row
matched (`both`), came only from the left table (`left_only`) or only from the right (`right_only`).

```python
o = orders.merge(cust[["customer_id"]], on="customer_id", how="left", indicator=True)
orphans = o[o["_merge"] == "left_only"]
print(len(orphans), "orders with unknown customers")      # 280
```

Orders that point to a customer who does not exist are **orphans**. They are a referential integrity problem:
in a database a foreign key would have rejected them, but files have no such protection. In week 3 this check
becomes a dbt `relationships` test.

Watch the row count after every join. If a "lookup" join returns more rows than you started with, the right-hand
table has duplicate keys and each match is multiplying rows. `merge(..., validate="many_to_one")` makes pandas
raise an error instead of silently multiplying.

## 6. groupby: split, apply, combine

Aggregation answers most business questions: sales per day, orders per channel, customers per city. pandas
does it in three steps: split the rows into groups, apply a function to each group, combine the results.

```python
daily = (
    orders
    .groupby(["order_date", "channel"])["order_total"]
    .agg(["count", "sum", "mean"])
    .reset_index()
)
daily.sort_values("sum", ascending=False).head()
```

`agg` takes several functions at once. `reset_index()` turns the group keys back into ordinary columns so the
result is a flat table you can save or join. Sorting the result is a quick way to find outliers: the
generator plants a sale on 15 and 16 August, and it shows up immediately.

## 7. Many files into one DataFrame

Cartwise orders arrive as 90 daily files. Read each one, tag it with its source, and concatenate once:

```python
from pathlib import Path

parts = []
for f in sorted(Path("data/cartwise_data/orders").glob("orders_*.csv")):
    df = pd.read_csv(f, dtype={"order_id": "string", "customer_id": "string"})
    df["source_file"] = f.name
    parts.append(df)
orders = pd.concat(parts, ignore_index=True)
```

Collect the pieces in a list and call `concat` once; concatenating inside the loop copies all the data on every
iteration. Recording `source_file` is what lets you find **late-arriving orders**: rows whose order date is
earlier than the date in their file name. There are 1,485 of them. Lineage columns such as this cost almost
nothing to add and save hours when you need to explain where a row came from.

## 8. When pandas stops scaling

pandas keeps the whole DataFrame in memory, and a DataFrame often needs five to ten times the size of the CSV it
came from. Most operations also use a single CPU core, however large the machine.

You can stretch it: `info(memory_usage="deep")` shows the true footprint, low-cardinality text columns such as
`city` shrink dramatically as `category` dtype, and reading only the columns you need (`usecols=`) helps. But
tuning has limits. When data stops fitting comfortably on one machine, or a job needs to run in parallel, the
same ideas (typed columns, filters, joins, group-bys) move to Spark in week 4 and to SQL engines such as
Snowflake in week 2. The thinking transfers; only the syntax changes.

## Common mistakes

- Letting pandas guess the type of IDs and phone numbers.
- Using `duplicated()` without `keep=False` and looking at only half the duplicates.
- Joining to a lookup table with duplicate keys and multiplying rows without noticing.
- Overwriting raw columns while cleaning.
- Concatenating inside a loop.
- Reporting "some prices are negative" without a row count or the query that found them.

## Check your understanding

1. Why should `customer_id` be loaded with `dtype="string"`?
2. What does `keep=False` change in `duplicated()`?
3. After a left join to `customers`, your orders table has more rows than before. What happened?
4. How does a `source_file` column help you find late-arriving orders?
5. Name two signs that a dataset has outgrown pandas.

<details><summary>Answers</summary>

1. Numeric conversion drops leading zeros and treats labels as quantities.
2. It marks every row in a duplicate group, not just the repeats after the first.
3. The customer table has duplicate `customer_id` values, so some orders matched more than once.
4. You can compare each order's date with the date in its file name; earlier dates arrived late.
5. It no longer fits in memory (or only with constant tuning), or jobs are too slow because only one core is used.

</details>

## Interview questions

- Walk me through how you profile a new dataset before building on it.
- How do you find orphan records between two tables?
- What would you do when a pandas job runs out of memory?

## Go deeper

- pandas documentation: [10 minutes to pandas](https://pandas.pydata.org/docs/user_guide/10min.html),
  [Merge, join and concatenate](https://pandas.pydata.org/docs/user_guide/merging.html),
  [Group by](https://pandas.pydata.org/docs/user_guide/groupby.html),
  [Scaling to large datasets](https://pandas.pydata.org/docs/user_guide/scale.html)
- [Data Engineering track with Python](https://github.com/kaburelabs/Data-Engineering-track-with-Python),
  16 notebooks of pandas cleaning and transformation exercises (MIT)
- [Data engineering practice](https://github.com/danielbeach/data-engineering-practice) by Daniel Beach, small
  exercises with real files
