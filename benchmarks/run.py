"""Day 41 benchmark kit: run the 8 queries on one platform and append timings to results.csv.

    python benchmarks/run.py --platform snowflake --scale 1 --warehouse XSMALL
    python benchmarks/run.py --platform databricks --scale 1 --warehouse 2X-Small
    python benchmarks/run.py --platform duckdb --db dbt_cartwise/cartwise.duckdb --data data/cartwise_data

Connections come from environment variables, never from this file:
  Snowflake : SF_ACCOUNT, SF_USER, SF_PRIVATE_KEY_PATH, SF_WAREHOUSE, SF_ROLE
  Databricks: DATABRICKS_HOST, DATABRICKS_HTTP_PATH, DATABRICKS_TOKEN (or OAuth)
"""

import argparse
import csv
import os
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

HERE = Path(__file__).parent
QUERIES = {
    "q1": "daily_sales_by_channel",
    "q2": "top_products_by_margin",
    "q3": "rolling_7d_sales_per_store",
    "q4": "session_conversion",
    "q5": "tier_at_order_time",
    "q6": "payment_attempts_flattened",
    "q7": "stockouts_vs_sales",
    "q8": "distinct_customers_per_city_month",
}
FIELDS = ["run_at", "platform", "scale", "warehouse", "query", "name", "runs", "first_s", "median_s", "rows"]


def query_sql(qid: str, platform: str, tables: dict[str, str]) -> str:
    specific = HERE / "queries" / f"{qid}.{platform}.sql"
    path = specific if specific.exists() else HERE / "queries" / f"{qid}.sql"
    return path.read_text().format(**tables)


def connect(args):
    if args.platform == "snowflake":
        import snowflake.connector

        return snowflake.connector.connect(
            account=os.environ["SF_ACCOUNT"],
            user=os.environ["SF_USER"],
            private_key_file=os.environ["SF_PRIVATE_KEY_PATH"],
            warehouse=os.environ.get("SF_WAREHOUSE", "WH_REPORT"),
            role=os.environ.get("SF_ROLE", "REPORTER"),
        )
    if args.platform == "databricks":
        from databricks import sql

        return sql.connect(
            server_hostname=os.environ["DATABRICKS_HOST"],
            http_path=os.environ["DATABRICKS_HTTP_PATH"],
            access_token=os.environ["DATABRICKS_TOKEN"],
        )
    import duckdb

    con = duckdb.connect(args.db)
    if args.data:
        prep = (HERE / "prep" / "duckdb.sql").read_text().replace("{data}", str(Path(args.data).resolve()))
        con.execute(prep)
    return con


def timed(con, sql: str) -> tuple[float, int]:
    cur = con.cursor()
    start = time.perf_counter()
    cur.execute(sql)
    rows = len(cur.fetchall())
    return time.perf_counter() - start, rows


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--platform", required=True, choices=["snowflake", "databricks", "duckdb"])
    p.add_argument("--scale", type=int, default=1, help="1 or 10, the dataset you loaded")
    p.add_argument("--warehouse", default="", help="size label recorded with the results")
    p.add_argument("--runs", type=int, default=3, help="runs per query; the first is the cold run")
    p.add_argument("--only", nargs="*", help="query ids to run, e.g. q1 q6")
    p.add_argument("--out", default=str(HERE / "results.csv"))
    p.add_argument("--db", default="cartwise.duckdb", help="duckdb only")
    p.add_argument("--data", help="duckdb only: data/cartwise_data, loads the raw tables first")
    args = p.parse_args(argv)

    conf = yaml.safe_load((HERE / "config.yaml").read_text())[args.platform]
    con = connect(args)
    cur = con.cursor()
    for stmt in conf["setup"]:
        cur.execute(stmt)

    out = Path(args.out)
    new = not out.exists()
    with out.open("a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            writer.writeheader()
        for qid, name in QUERIES.items():
            if args.only and qid not in args.only:
                continue
            sql = query_sql(qid, args.platform, conf["tables"])
            timings, rows = [], 0
            for _ in range(args.runs):
                seconds, rows = timed(con, sql)
                timings.append(seconds)
            median = statistics.median(timings)
            print(f"{qid} {name:<36} median {median:6.2f} s   first {timings[0]:6.2f} s   rows {rows}")
            row = {
                "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "platform": args.platform,
                "scale": args.scale,
                "warehouse": args.warehouse,
                "query": qid,
                "name": name,
                "runs": args.runs,
                "first_s": round(timings[0], 3),
                "median_s": round(median, 3),
                "rows": rows,
            }
            writer.writerow(row)
    print(f"Results appended to {out}")


if __name__ == "__main__":
    main()
