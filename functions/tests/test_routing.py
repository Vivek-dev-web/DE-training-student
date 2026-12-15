import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from routing import route_for  # noqa: E402


def test_routes_known_files():
    assert route_for("orders_2026-07-01.csv") == "orders/orders_2026-07-01.csv"
    assert route_for("drop/events_2026-07-01.jsonl") == "clickstream/events_2026-07-01.jsonl"
    assert route_for("inventory_2026-09-28.parquet") == "inventory/inventory_2026-09-28.parquet"


def test_unknown_file_has_no_route():
    assert route_for("readme.txt") is None
    assert route_for("orders_july.csv") is None
