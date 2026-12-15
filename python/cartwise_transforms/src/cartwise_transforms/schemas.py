"""Explicit schemas for the Cartwise raw files (day 17)."""

from pyspark.sql.types import (
    BooleanType,
    DecimalType,
    IntegerType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

ORDERS = StructType(
    [
        StructField("order_id", StringType()),
        StructField("order_ts", TimestampType()),
        StructField("customer_id", StringType()),
        StructField("store_id", StringType()),
        StructField("channel", StringType()),
        StructField("order_status", StringType()),
        StructField("payment_method", StringType()),
        StructField("item_count", IntegerType()),
        StructField("order_total", DecimalType(12, 2)),
        StructField("currency", StringType()),
        StructField("created_at", TimestampType()),
        StructField("updated_at", TimestampType()),
    ]
)

ORDER_ITEMS = StructType(
    [
        StructField("order_item_id", StringType()),
        StructField("order_id", StringType()),
        StructField("line_number", IntegerType()),
        StructField("product_id", StringType()),
        StructField("quantity", IntegerType()),
        StructField("unit_price", DecimalType(12, 2)),
        StructField("discount_pct", IntegerType()),
        StructField("line_total", DecimalType(14, 2)),
    ]
)

CUSTOMERS_CDC = StructType(
    [
        StructField("op", StringType()),
        StructField("customer_id", StringType()),
        StructField("first_name", StringType()),
        StructField("last_name", StringType()),
        StructField("email", StringType()),
        StructField("phone", StringType()),
        StructField("city", StringType()),
        StructField("state", StringType()),
        StructField("loyalty_tier", StringType()),
        StructField("marketing_opt_in", BooleanType()),
        StructField("change_ts", TimestampType()),
    ]
)

EVENTS = StructType(
    [
        StructField("event_id", StringType()),
        StructField("event_ts", TimestampType()),
        StructField("event_type", StringType()),
        StructField("session_id", StringType()),
        StructField("customer_id", StringType()),
        StructField("device", StringType()),
        StructField("city", StringType()),
        StructField("page", StringType()),
        StructField("product_id", StringType()),
        StructField("search_term", StringType()),
        StructField("_corrupt_record", StringType()),
    ]
)
