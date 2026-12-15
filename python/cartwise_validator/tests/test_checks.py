import json

import pyarrow as pa
import pyarrow.parquet as pq

from cartwise_validator.checks import CheckResult, check_json_lines, load_rules, validate

ORDERS_HEADER = (
    "order_id,order_ts,customer_id,store_id,channel,order_status,payment_method,"
    "item_count,order_total,currency,created_at,updated_at\n"
)


def order(oid="O1", ts="2026-07-01 10:00:00", channel="Store", total="100.50"):
    return f"{oid},{ts},C1,S001,{channel},Completed,UPI,1,{total},INR,{ts},{ts}\n"


def test_status_is_pass_without_errors():
    assert CheckResult("f", "d").status == "PASS"
    assert CheckResult("f", "d", errors=["x"]).status == "FAIL"


def test_rules_cover_every_dataset():
    assert set(load_rules()) >= {"stores", "orders", "clickstream", "inventory", "payments"}


def test_valid_orders_pass(write):
    p = write("orders_2026-07-01.csv", ORDERS_HEADER + order() + order("O2"))
    r = validate(p, "orders")
    assert r.status == "PASS" and r.rows == 2 and not r.warnings


def test_missing_column_fails(write):
    p = write("orders_2026-07-01.csv", "order_id,order_ts\nO1,2026-07-01\n")
    r = validate(p, "orders")
    assert r.status == "FAIL" and "missing columns" in r.errors[0]


def test_non_numeric_total_fails(write):
    p = write("orders_2026-07-01.csv", ORDERS_HEADER + order(total="abc"))
    assert any("non-numeric" in e for e in validate(p, "orders").errors)


def test_unknown_channel_fails(write):
    p = write("orders_2026-07-01.csv", ORDERS_HEADER + order(channel="Fax"))
    assert any("unexpected values in channel" in e for e in validate(p, "orders").errors)


def test_duplicate_key_fails(write):
    p = write("orders_2026-07-01.csv", ORDERS_HEADER + order() + order())
    assert any("duplicate order_id" in e for e in validate(p, "orders").errors)


def test_late_arrival_is_a_warning(write):
    p = write("orders_2026-07-02.csv", ORDERS_HEADER + order(ts="2026-07-01 23:00:00"))
    r = validate(p, "orders")
    assert r.status == "PASS" and "late arrivals" in r.warnings[0]


def test_empty_csv_fails(write):
    p = write("orders_2026-07-01.csv", ORDERS_HEADER)
    assert "no rows" in validate(p, "orders").errors[0]


def test_json_lines_counts_malformed(write):
    p = write("events.jsonl", '{"event_id": "e1"}\n{"event_id": \n')
    r = check_json_lines(p)
    assert r.rows == 1 and len(r.errors) == 1


def test_clickstream_duplicate_events_warn(write):
    e = {"event_id": "e1", "event_ts": "2026-07-01T00:00:00Z", "event_type": "page_view", "session_id": "s"}
    p = write("events_2026-07-01.jsonl", json.dumps(e) + "\n" + json.dumps(e) + "\n")
    r = validate(p, "clickstream")
    assert r.status == "PASS" and "duplicate event_id" in r.warnings[0]


def test_parquet_negative_stock_warns(tmp_path):
    t = pa.table(
        {
            "snapshot_date": ["2026-09-28"],
            "store_id": ["S001"],
            "product_id": ["P1"],
            "on_hand_qty": [-3],
            "reorder_point": [10],
            "on_order_qty": [0],
            "last_received_date": ["2026-09-20"],
        }
    )
    p = tmp_path / "inventory_2026-09-28.parquet"
    pq.write_table(t, p)
    r = validate(p, "inventory")
    assert r.status == "PASS" and "negative" in r.warnings[0]


def test_unknown_dataset_and_missing_file(tmp_path):
    assert "unknown dataset" in validate(tmp_path / "x.csv", "nope").errors[0]
    assert validate(tmp_path / "x.csv", "orders").errors == ["file not found"]


def test_suppliers_page(write):
    p = write("page_1.json", json.dumps({"page": 1, "data": [{"a": 1}], "next_page": None}))
    r = validate(p, "suppliers")
    assert r.status == "PASS" and r.rows == 1
