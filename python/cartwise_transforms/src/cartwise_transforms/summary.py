"""Run summary task used by the Databricks job (day 24) and bundle (day 39)."""

import argparse
import json


def build_summary(counts: dict[str, int], run_id: str) -> dict:
    return {"run_id": run_id, "tables": counts, "total_rows": sum(counts.values())}


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="cartwise-summary")
    p.add_argument("--run-id", default="local")
    p.add_argument("--tables", nargs="*", default=[])
    args = p.parse_args(argv)
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()
    counts = {t: spark.read.table(t).count() for t in args.tables}
    print(json.dumps(build_summary(counts, args.run_id)))


if __name__ == "__main__":
    main()
