# Fabric notebook source: nb_build_gold (day 47)
# Attach to lakehouse lh_cartwise and environment env_cartwise (custom library: cartwise_transforms wheel).
# `spark` is provided by the Fabric session.

# %%
from pyspark.sql import functions as F

from cartwise_transforms.sales import build_sales_lines

orders = spark.read.table("orders")  # noqa: F821 - shortcut tables from day 46
items = spark.read.table("order_items")  # noqa: F821
stores = spark.read.table("stores")  # noqa: F821
customers = spark.read.table("customers")  # noqa: F821

# %% Silver sales lines, built by the same library you tested on day 20
sales = build_sales_lines(items, orders, stores)
sales.write.mode("overwrite").format("delta").saveAsTable("silver_sales")
print("silver_sales", spark.read.table("silver_sales").count())  # noqa: F821  expected 249,850

# %% fct_sales: completed orders only, same grain and margin rule as dbt (day 15)
fct = build_sales_lines(items, orders, stores, completed_only=True).select(
    "order_item_id",
    "order_id",
    "order_date",
    "customer_id",
    "store_id",
    "product_id",
    "quantity",
    "unit_price",
    "discount_pct",
    "line_total",
    "channel",
    "city",
    "region",
)
fct.write.mode("overwrite").format("delta").option("overwriteSchema", "true").saveAsTable("fct_sales")

check = spark.read.table("fct_sales").agg(  # noqa: F821
    F.count("*").alias("rows"),
    F.round(F.sum("line_total"), 2).alias("revenue"),
    F.countDistinct("order_id").alias("orders"),
)
check.show()  # expected 232,544 rows · 51,314,271.81 · 93,053 orders

# %% Dimensions
customers.select(
    "customer_id",
    F.concat_ws(" ", "first_name", "last_name").alias("customer_name"),
    "city",
    "loyalty_tier",
    "signup_date",
).write.mode("overwrite").format("delta").saveAsTable("dim_customer")
spark.read.format("csv").option("header", True).option("inferSchema", True).load(  # noqa: F821
    "Files/products/products.csv"
).write.mode("overwrite").format("delta").saveAsTable("dim_product")

# %% Maintenance
spark.sql("OPTIMIZE fct_sales")  # noqa: F821
spark.sql("DESCRIBE HISTORY fct_sales").select("version", "operation", "operationMetrics").show(truncate=80)  # noqa: F821
