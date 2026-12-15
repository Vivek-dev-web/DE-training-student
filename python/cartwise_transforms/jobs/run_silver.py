"""Config-driven silver build (day 20). Usage: python jobs/run_silver.py conf/local.yaml"""

import sys

import yaml
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from cartwise_transforms import schemas
from cartwise_transforms.clickstream import clean_events, corrupt_lines, sessions
from cartwise_transforms.io import read_csv, read_events
from cartwise_transforms.payments import flatten_payments, payment_attempts
from cartwise_transforms.sales import build_sales_lines, orphan_orders, rolling_7d, store_daily


def write(df, cfg, name):
    if "output_catalog" in cfg:
        df.write.mode("overwrite").saveAsTable(f"{cfg['output_catalog']}.{name}")
    else:
        df.write.mode("overwrite").parquet(f"{cfg['output_root']}/{name}")


def main(conf_path: str) -> None:
    with open(conf_path) as fh:
        cfg = yaml.safe_load(fh)
    i = cfg["inputs"]
    spark = SparkSession.builder.appName("cartwise-silver").getOrCreate()

    orders = read_csv(spark, i["orders"], schemas.ORDERS)
    items = read_csv(spark, i["order_items"], schemas.ORDER_ITEMS)
    stores = spark.read.option("header", True).csv(i["stores"])
    customers = spark.read.option("header", True).csv(i["customers"])
    raw_events = read_events(spark, i["clickstream"])

    corrupt_lines(raw_events).write.mode("overwrite").text(f"{cfg['quarantine_root']}/clickstream")
    events = clean_events(raw_events)
    sales = build_sales_lines(items, orders, stores)
    pay = spark.read.json(i["payments"])

    write(events, cfg, "clickstream")
    write(sessions(events), cfg, "sessions")
    write(sales, cfg, "sales_lines")
    write(rolling_7d(store_daily(sales)), cfg, "store_daily_7d")
    write(flatten_payments(pay), cfg, "payments")
    write(payment_attempts(pay), cfg, "payment_attempts")
    print("orphan orders:", orphan_orders(orders, customers).count())
    print("unique events:", events.agg(F.count("*")).first()[0])


if __name__ == "__main__":
    main(sys.argv[1])
