# Benchmark kit (days 41–42)

Eight fixed queries, one dbt build, two platforms, two scales. Same data, same SQL, caches off, 3 runs each;
the first run is the cold run and the median is the number you report.

| # | Query | Stresses |
| --- | --- | --- |
| q1 | Daily sales by channel | Scan + aggregate |
| q2 | Top 20 products by margin | Join + sort |
| q3 | 7-day rolling sales per store | Window functions |
| q4 | Sessions to purchase conversion | Large aggregate + join |
| q5 | Customer tier at order time | Range join on the SCD2 dimension |
| q6 | Payment attempts flattened | Semi-structured (one file per platform) |
| q7 | Stock-outs vs same-day sales | Multi-table join |
| q8 | Distinct customers per city per month | Distinct count |

## Run

```bash
pip install pyyaml snowflake-connector-python databricks-sql-connector duckdb
# Snowflake: run prep/snowflake.sql once, set SF_* variables
python benchmarks/run.py --platform snowflake --scale 1 --warehouse XSMALL
# Databricks: run prep/databricks.sql once, set DATABRICKS_* variables
python benchmarks/run.py --platform databricks --scale 1 --warehouse 2X-Small
# Offline dry run against the DuckDB dbt target (no cloud cost)
python benchmarks/run.py --platform duckdb --db path/to/cartwise.duckdb --data data/cartwise_data
```

Timings are appended to `benchmarks/results.csv` (git-ignored). Copy them into `results_template.csv`,
add the dbt build time from `dbt build` output, and convert to money with today's list prices:

```
snowflake_cost  = seconds / 3600 * credits_per_hour[size] * price_per_credit     # 60 s minimum per resume
databricks_cost = seconds / 3600 * (dbu_per_hour * price_per_dbu + vm_per_hour * nodes)   # VM part: classic only
```

For 10x, generate `python data/generate_data.py --scale 10 --out data/cartwise_10x`, load it into separate
databases/catalogs with the same scripts, and point `config.yaml` at them.
Table names in `config.yaml` assume the `prod` dbt target; dev targets add a schema suffix (`dev_marts`).
