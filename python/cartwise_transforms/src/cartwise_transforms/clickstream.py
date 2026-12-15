"""Clickstream cleaning and sessions (days 17, 18, 20)."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

VALID_EVENTS = [
    "page_view",
    "search",
    "product_view",
    "add_to_cart",
    "remove_from_cart",
    "checkout_start",
    "purchase",
]


def corrupt_lines(df: DataFrame) -> DataFrame:
    """Lines Spark could not parse, for the quarantine folder."""
    return df.filter(F.col("_corrupt_record").isNotNull()).select("_corrupt_record")


def clean_events(df: DataFrame) -> DataFrame:
    """Drop malformed lines and duplicate events; keep known event types; add event_date."""
    if "_corrupt_record" in df.columns:
        df = df.filter(F.col("_corrupt_record").isNull()).drop("_corrupt_record")
    return (
        df.dropDuplicates(["event_id"])
        .filter(F.col("event_type").isin(VALID_EVENTS))
        .withColumn("device", F.lower(F.trim("device")))
        .withColumn("is_known_customer", F.col("customer_id").isNotNull())
        .withColumn("event_date", F.to_date("event_ts"))
    )


def sessions(events: DataFrame) -> DataFrame:
    """One row per session: start, end, event count and whether it ended in a purchase."""
    return events.groupBy("session_id").agg(
        F.min("event_ts").alias("started_at"),
        F.max("event_ts").alias("ended_at"),
        F.count("*").alias("events"),
        F.max(F.when(F.col("event_type") == "purchase", 1).otherwise(0)).cast("boolean").alias("converted"),
        F.first("customer_id", ignorenulls=True).alias("customer_id"),
    )
