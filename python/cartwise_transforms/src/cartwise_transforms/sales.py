"""Sales lines and store-level aggregates (days 18 and 19)."""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


def orphan_orders(orders: DataFrame, customers: DataFrame) -> DataFrame:
    """Orders whose customer_id is not in customers."""
    return orders.join(customers.select("customer_id"), "customer_id", "left_anti")


def build_sales_lines(
    items: DataFrame, orders: DataFrame, stores: DataFrame, completed_only: bool = False
) -> DataFrame:
    o = orders.select(
        "order_id", "order_ts", "customer_id", "store_id", "channel", "order_status", "updated_at"
    )
    if completed_only:
        o = o.filter(F.col("order_status") == "Completed")
    s = F.broadcast(stores.select("store_id", "city", "region", "store_format"))
    return (
        items.join(o, "order_id").join(s, "store_id", "left").withColumn("order_date", F.to_date("order_ts"))
    )


def store_daily(sales: DataFrame) -> DataFrame:
    return sales.groupBy("store_id", "order_date").agg(
        F.sum("line_total").alias("sales"),
        F.countDistinct("order_id").alias("orders"),
    )


def rolling_7d(daily: DataFrame) -> DataFrame:
    w = Window.partitionBy("store_id").orderBy("order_date").rowsBetween(-6, 0)
    return daily.withColumn("sales_7d", F.sum("sales").over(w))
