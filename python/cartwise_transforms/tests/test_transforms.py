import datetime as dt
import json

from pyspark.sql import Row

from cartwise_transforms.clickstream import clean_events, corrupt_lines, sessions
from cartwise_transforms.customers import apply_changes, latest_change
from cartwise_transforms.io import read_events
from cartwise_transforms.payments import flatten_payments, payment_attempts
from cartwise_transforms.sales import build_sales_lines, orphan_orders, rolling_7d, store_daily
from cartwise_transforms.summary import build_summary

T = dt.datetime(2026, 7, 1, 10, 0)


def events_df(spark, rows):
    return spark.createDataFrame(
        rows,
        "event_id string, event_ts timestamp, event_type string, session_id string, "
        "customer_id string, device string, _corrupt_record string",
    )


def test_clean_events_drops_duplicates_bad_types_and_corrupt(spark):
    df = events_df(
        spark,
        [
            ("e1", T, "page_view", "s1", "C1", " Android ", None),
            ("e1", T, "page_view", "s1", "C1", "android", None),
            ("e2", T, "teleport", "s1", None, "web", None),
            (None, None, None, None, None, None, '{"broken'),
        ],
    )
    out = clean_events(df).collect()
    assert [r.event_id for r in out] == ["e1"]
    assert out[0].device == "android" and out[0].event_date == dt.date(2026, 7, 1)


def test_corrupt_lines_keeps_only_bad(spark):
    df = events_df(
        spark, [("e1", T, "page_view", "s", None, "w", None), (None, None, None, None, None, None, "{x")]
    )
    assert [r._corrupt_record for r in corrupt_lines(df).collect()] == ["{x"]


def test_read_events_quarantines_malformed_lines(spark, tmp_path):
    good = {"event_id": "e1", "event_ts": "2026-07-01T00:00:00Z", "event_type": "search", "session_id": "s"}
    f = tmp_path / "events.jsonl"
    f.write_text(json.dumps(good) + "\n" + '{"event_id": "e2", "event_t\n')
    raw = read_events(spark, str(f))
    assert corrupt_lines(raw).count() == 1
    assert clean_events(raw).count() == 1


def test_sessions_conversion(spark):
    df = events_df(
        spark,
        [
            ("e1", T, "page_view", "s1", "C1", "web", None),
            ("e2", T + dt.timedelta(minutes=5), "purchase", "s1", "C1", "web", None),
            ("e3", T, "search", "s2", None, "web", None),
        ],
    )
    out = {r.session_id: r for r in sessions(clean_events(df)).collect()}
    assert out["s1"].converted and out["s1"].events == 2
    assert not out["s2"].converted


def test_orphan_orders(spark):
    orders = spark.createDataFrame(
        [Row(order_id="O1", customer_id="C1"), Row(order_id="O2", customer_id="C9")]
    )
    customers = spark.createDataFrame([Row(customer_id="C1")])
    assert [r.order_id for r in orphan_orders(orders, customers).collect()] == ["O2"]


def sales_inputs(spark):
    items = spark.createDataFrame(
        [
            Row(order_item_id="I1", order_id="O1", product_id="P1", quantity=2, line_total=100.0),
            Row(order_item_id="I2", order_id="O2", product_id="P2", quantity=1, line_total=50.0),
        ]
    )
    orders = spark.createDataFrame(
        [
            Row(
                order_id="O1",
                order_ts=T,
                customer_id="C1",
                store_id="S1",
                channel="Store",
                order_status="Completed",
                updated_at=T,
            ),
            Row(
                order_id="O2",
                order_ts=T,
                customer_id="C1",
                store_id="S1",
                channel="App",
                order_status="Cancelled",
                updated_at=T,
            ),
        ]
    )
    stores = spark.createDataFrame([Row(store_id="S1", city="Pune", region="West", store_format="Express")])
    return items, orders, stores


def test_sales_lines_join_and_filter(spark):
    items, orders, stores = sales_inputs(spark)
    assert build_sales_lines(items, orders, stores).count() == 2
    lines = build_sales_lines(items, orders, stores, completed_only=True).collect()
    assert len(lines) == 1 and lines[0].city == "Pune"


def test_rolling_7d(spark):
    daily = spark.createDataFrame(
        [Row(store_id="S1", order_date=dt.date(2026, 7, d), sales=10.0, orders=1) for d in range(1, 10)]
    )
    out = {r.order_date.day: r.sales_7d for r in rolling_7d(daily).collect()}
    assert out[1] == 10.0 and out[7] == 70.0 and out[9] == 70.0


def test_store_daily(spark):
    items, orders, stores = sales_inputs(spark)
    r = store_daily(build_sales_lines(items, orders, stores)).first()
    assert r.sales == 150.0 and r.orders == 2


def payments_df(spark, extra_field=False):
    rec = {
        "payment_id": "PAY1",
        "order_id": "O1",
        "paid_at": "2026-07-01T10:01:00",
        "amount": {"value": 100.5, "currency": "INR"},
        "method": {"type": "CARD", "card": {"network": "VISA", "last4": "1234", "emi": False}},
        "status": "CAPTURED",
        "attempts": [{"attempt": 1, "result": "FAILED"}, {"attempt": 2, "result": "SUCCESS"}],
    }
    if extra_field:
        rec["loyalty_points_redeemed"] = 50
    return spark.read.json(spark.sparkContext.parallelize([json.dumps(rec)]))


def test_flatten_payments(spark):
    r = flatten_payments(payments_df(spark)).first()
    assert r.method == "CARD" and r.card_network == "VISA" and float(r.amount) == 100.5


def test_flatten_payments_schema_evolution(spark):
    r = flatten_payments(payments_df(spark, extra_field=True)).first()
    assert r.loyalty_points_redeemed == 50


def test_payment_attempts_explode(spark):
    assert payment_attempts(payments_df(spark)).count() == 2


def cdc_df(spark, rows):
    return spark.createDataFrame(
        rows, "op string, customer_id string, city string, loyalty_tier string, change_ts timestamp"
    )


def test_latest_change_handles_out_of_order(spark):
    cdc = cdc_df(
        spark,
        [
            ("U", "C1", "Pune", None, T + dt.timedelta(hours=2)),
            ("U", "C1", "Delhi", None, T),
        ],
    )
    assert latest_change(cdc).first().city == "Pune"


def test_apply_changes(spark):
    current = spark.createDataFrame(
        [("C1", "Pune", "Gold"), ("C2", "Delhi", "Silver"), ("C3", "Kochi", None)],
        "customer_id string, city string, loyalty_tier string",
    )
    batch = cdc_df(
        spark,
        [
            ("U", "C1", "Mumbai", None, T),
            ("D", "C2", None, None, T),
            ("I", "C4", "Jaipur", "None", T),
            ("U", "C9", "Pune", None, T),
        ],
    )
    out = {r.customer_id: r for r in apply_changes(current, batch).collect()}
    assert set(out) == {"C1", "C3", "C4"}
    assert out["C1"].city == "Mumbai" and out["C1"].loyalty_tier == "Gold"
    assert out["C4"].city == "Jaipur"


def test_build_summary():
    s = build_summary({"a": 2, "b": 3}, "run1")
    assert s["total_rows"] == 5 and s["run_id"] == "run1"
