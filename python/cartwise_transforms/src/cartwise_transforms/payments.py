"""Flatten nested payments JSON (day 18)."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def flatten_payments(df: DataFrame) -> DataFrame:
    cols = [
        "payment_id",
        "order_id",
        F.to_timestamp("paid_at").alias("paid_at"),
        F.col("amount.value").cast("decimal(12,2)").alias("amount"),
        F.col("amount.currency").alias("currency"),
        F.col("method.type").alias("method"),
        "status",
    ]
    method_fields = df.schema["method"].dataType.fieldNames()
    if "card" in method_fields:
        cols.append(F.col("method.card.network").alias("card_network"))
    if "loyalty_points_redeemed" in df.columns:  # appears from 2026-08-30
        cols.append(F.col("loyalty_points_redeemed").cast("int").alias("loyalty_points_redeemed"))
    return df.select(*cols)


def payment_attempts(df: DataFrame) -> DataFrame:
    return df.select("payment_id", F.explode("attempts").alias("a")).select(
        "payment_id", F.col("a.attempt").alias("attempt"), F.col("a.result").alias("result")
    )
