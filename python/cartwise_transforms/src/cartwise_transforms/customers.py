"""Customer change data capture (days 11, 18, 22)."""

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

TRACKED = ["first_name", "last_name", "email", "phone", "city", "state", "loyalty_tier", "marketing_opt_in"]


def latest_change(cdc: DataFrame) -> DataFrame:
    """Keep the newest change per customer, ordered by change_ts (handles out-of-order rows)."""
    w = Window.partitionBy("customer_id").orderBy(F.desc("change_ts"))
    return cdc.withColumn("_rn", F.row_number().over(w)).filter("_rn = 1").drop("_rn")


def apply_changes(current: DataFrame, cdc_batch: DataFrame) -> DataFrame:
    """Apply one batch of CDC rows to the current customer table, like the day 11 MERGE.

    Deletes remove a customer, updates fill only the columns they carry, inserts add new
    customers. An update or delete for a customer that does not exist is ignored.
    """
    latest = latest_change(cdc_batch).alias("s")
    cur = current.alias("t")
    joined = cur.join(latest, F.col("t.customer_id") == F.col("s.customer_id"), "full_outer")

    keep_existing = F.col("t.customer_id").isNotNull() & (F.col("s.op").isNull() | (F.col("s.op") != "D"))
    new_insert = F.col("t.customer_id").isNull() & (F.col("s.op") == "I")

    out_cols = [F.coalesce(F.col("t.customer_id"), F.col("s.customer_id")).alias("customer_id")]
    for c in TRACKED:
        if c in current.columns:
            out_cols.append(
                F.when(F.col("s.op") == "U", F.coalesce(F.col(f"s.{c}"), F.col(f"t.{c}")))
                .when(new_insert, F.col(f"s.{c}"))
                .otherwise(F.col(f"t.{c}"))
                .alias(c)
            )
    return joined.filter(keep_existing | new_insert).select(*out_cols)
