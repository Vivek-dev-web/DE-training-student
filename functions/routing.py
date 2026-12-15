"""Where each vendor file goes in landing/. Kept separate so it can be unit-tested without Azure."""

import re
from pathlib import PurePosixPath

ROUTES = [
    (re.compile(r"^orders_\d{4}-\d{2}-\d{2}\.csv$"), "orders/"),
    (re.compile(r"^order_items_\d{4}-\d{2}-\d{2}\.csv$"), "order_items/"),
    (re.compile(r"^customers_cdc_\d{4}-\d{2}-\d{2}\.csv$"), "customers_cdc/"),
    (re.compile(r"^events_\d{4}-\d{2}-\d{2}\.jsonl$"), "clickstream/"),
    (re.compile(r"^inventory_\d{4}-\d{2}-\d{2}\.parquet$"), "inventory/"),
]


def route_for(member: str) -> str | None:
    name = PurePosixPath(member).name
    for pattern, folder in ROUTES:
        if pattern.match(name):
            return folder + name
    return None
