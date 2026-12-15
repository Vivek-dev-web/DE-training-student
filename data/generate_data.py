#!/usr/bin/env python3
"""
Cartwise Retail synthetic dataset generator.

Builds the dataset pack used in every lab of the Modern Data Engineering Bootcamp
(Snowflake, Azure Databricks, dbt, Azure Data Factory, Azure Functions).

Cartwise Retail is a fictional company. All names, emails, phone numbers and
payment details are randomly generated and do not belong to real people.

Usage:
    python generate_data.py                       # default size into ./cartwise_data
    python generate_data.py --scale 10            # 10x rows for performance labs
    python generate_data.py --out /tmp/cw --seed 7

Requires: Python 3.10+, numpy, pandas, pyarrow
"""

from __future__ import annotations

import argparse
import json
import os
import random
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

CITIES = [
    ("Pune", "Maharashtra", "West"), ("Mumbai", "Maharashtra", "West"),
    ("Ahmedabad", "Gujarat", "West"), ("Bengaluru", "Karnataka", "South"),
    ("Hyderabad", "Telangana", "South"), ("Chennai", "Tamil Nadu", "South"),
    ("Kochi", "Kerala", "South"), ("Delhi", "Delhi", "North"),
    ("Jaipur", "Rajasthan", "North"), ("Kolkata", "West Bengal", "East"),
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Krishna",
    "Ishaan", "Rohan", "Kabir", "Ananya", "Diya", "Aadhya", "Saanvi", "Pari",
    "Myra", "Anika", "Ira", "Meera", "Kavya", "Riya", "Neha", "Pooja", "Sneha",
    "Rahul", "Amit", "Sanjay", "Vikram", "Suresh", "Priya", "Lakshmi", "Farhan",
    "Zoya", "Imran", "Ayesha", "Joseph", "Maria", "Gurpreet", "Harleen",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patil", "Deshmukh", "Kulkarni", "Joshi", "Iyer", "Nair",
    "Reddy", "Rao", "Menon", "Pillai", "Gupta", "Agarwal", "Mehta", "Shah",
    "Banerjee", "Chatterjee", "Das", "Singh", "Kaur", "Khan", "Sheikh",
    "Fernandes", "D'Souza", "Mishra", "Pandey", "Chauhan", "Jain", "Bhat",
]

CATEGORIES = {
    "Fruits & Vegetables": ["Fresh Fruits", "Fresh Vegetables", "Herbs"],
    "Dairy": ["Milk", "Curd & Yogurt", "Paneer & Cheese", "Butter & Ghee"],
    "Bakery": ["Bread", "Cakes", "Cookies"],
    "Beverages": ["Tea", "Coffee", "Juices", "Soft Drinks"],
    "Snacks": ["Chips", "Namkeen", "Biscuits", "Chocolates"],
    "Staples": ["Rice", "Atta & Flour", "Dals & Pulses", "Edible Oil", "Spices"],
    "Personal Care": ["Soap & Body Wash", "Hair Care", "Oral Care", "Skin Care"],
    "Household": ["Detergents", "Cleaners", "Kitchen Essentials"],
    "Frozen": ["Frozen Snacks", "Ice Cream", "Frozen Vegetables"],
    "Baby Care": ["Diapers", "Baby Food", "Baby Bath"],
}
BRANDS = [
    "FreshNest", "GreenLeaf", "DailyDew", "UrbanHarvest", "KisanGold", "SunMeadow",
    "PureVale", "HomeBright", "TinyToes", "CrispCo", "BrewHouse", "SpiceRoute",
    "Cartwise Select", "Cartwise Value",
]
ADJECTIVES = ["Classic", "Premium", "Organic", "Family Pack", "Lite", "Value",
              "Fresh", "Gold", "Natural", "Rich"]

STORE_FORMATS = ["Hypermarket", "Supermarket", "Express"]
CHANNELS = ["Store", "Online", "App"]
LOYALTY_TIERS = ["None", "Silver", "Gold", "Platinum"]
PAYMENT_TYPES = ["UPI", "CARD", "CASH", "WALLET", "NETBANKING"]
CARD_NETWORKS = ["VISA", "MASTERCARD", "RUPAY"]
DEVICES = ["android", "ios", "web-desktop", "web-mobile"]
EVENT_TYPES = ["page_view", "search", "product_view", "add_to_cart",
               "remove_from_cart", "checkout_start", "purchase"]
EVENT_WEIGHTS = [0.34, 0.14, 0.24, 0.12, 0.04, 0.07, 0.05]
SEARCH_TERMS = ["milk", "atta", "paneer", "bread", "rice 5kg", "chips", "tea",
                "diapers", "detergent", "ghee", "coffee", "ice cream", "dal", "oil"]

START_DATE = date(2026, 7, 1)
N_DAYS = 90
CDC_DAYS = 7
INVENTORY_DAYS = 7


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate the Cartwise Retail dataset pack.")
    p.add_argument("--out", default="cartwise_data", help="Output folder (default: cartwise_data)")
    p.add_argument("--scale", type=float, default=1.0,
                   help="Row multiplier for customers, orders and events (default 1.0)")
    p.add_argument("--seed", type=int, default=42, help="Random seed (default 42)")
    return p.parse_args()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def mkdir(*parts: str) -> str:
    path = os.path.join(*parts)
    os.makedirs(path, exist_ok=True)
    return path


def random_phone(rng: np.random.Generator, n: int) -> list[str]:
    digits = rng.integers(6_000_000_000, 9_999_999_999, size=n)
    return [f"+91-{d // 100000}-{d % 100000:05d}" for d in digits]


def messy_phone(rnd: random.Random) -> str:
    d = rnd.randint(6_000_000_000, 9_999_999_999)
    s = str(d)
    return rnd.choice([
        f"+91 {s[:5]} {s[5:]}", f"0{s}", f"{s[:3]}-{s[3:6]}-{s[6:]}",
        f"(+91){s}", f"91{s}", s,
    ])


def ts_str(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------

def gen_stores(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for i in range(60):
        city, state, region = CITIES[i % len(CITIES)]
        n = i // len(CITIES) + 1
        fmt = STORE_FORMATS[int(rng.integers(0, 3))]
        opened = START_DATE - timedelta(days=int(rng.integers(200, 3000)))
        store_id = f"S{i + 1:03d}"
        rows.append({
            "store_id": store_id,
            "store_name": f"Cartwise {city} {n:02d}",
            "city": city, "state": state, "region": region,
            "store_format": fmt,
            "size_sqft": int({"Hypermarket": 40000, "Supermarket": 12000, "Express": 2500}[fmt]
                             * rng.uniform(0.8, 1.25)),
            "open_date": opened.isoformat(),
            "manager_email": f"manager.{store_id.lower()}@cartwise.example",
        })
    return pd.DataFrame(rows)


def gen_products(rng: np.random.Generator, rnd: random.Random, key: dict) -> pd.DataFrame:
    rows = []
    cats = list(CATEGORIES)
    for i in range(1500):
        cat = cats[i % len(cats)]
        sub = rnd.choice(CATEGORIES[cat])
        brand = rnd.choice(BRANDS)
        price = round(float(rng.lognormal(mean=4.6, sigma=0.7)), 2)  # ~100 INR median
        price = min(max(price, 10.0), 4999.0)
        rows.append({
            "product_id": f"P{i + 1:05d}",
            "product_name": f"{brand} {rnd.choice(ADJECTIVES)} {sub}",
            "category": cat, "sub_category": sub, "brand": brand,
            "unit_price": price,
            "cost_price": round(price * rng.uniform(0.6, 0.85), 2),
            "pack_size": rnd.choice(["100 g", "200 g", "500 g", "1 kg", "5 kg",
                                     "250 ml", "500 ml", "1 l", "1 unit", "6 units"]),
            "is_active": bool(rng.random() > 0.04),
            "launched_date": (START_DATE - timedelta(days=int(rng.integers(30, 1500)))).isoformat(),
        })
    df = pd.DataFrame(rows)
    neg = df.sample(frac=0.005, random_state=1).index
    df.loc[neg, "unit_price"] = -df.loc[neg, "unit_price"]
    miss = df.drop(index=neg).sample(frac=0.01, random_state=2).index
    df.loc[miss, "category"] = None
    key["products"] = {"negative_unit_price": len(neg), "missing_category": len(miss)}
    return df


def gen_customers(rng: np.random.Generator, rnd: random.Random, n: int,
                  stores: pd.DataFrame, key: dict) -> pd.DataFrame:
    first = rng.choice(FIRST_NAMES, n)
    last = rng.choice(LAST_NAMES, n)
    city_idx = rng.integers(0, len(CITIES), n)
    signup = [START_DATE - timedelta(days=int(d)) for d in rng.integers(1, 1800, n)]
    store_by_city = stores.groupby("city")["store_id"].apply(list).to_dict()
    df = pd.DataFrame({
        "customer_id": [f"C{i + 1:07d}" for i in range(n)],
        "first_name": first,
        "last_name": last,
        "email": [f"{f.lower()}.{l.lower().replace(chr(39), '')}{i}@mail.example"
                  for i, (f, l) in enumerate(zip(first, last))],
        "phone": random_phone(rng, n),
        "city": [CITIES[c][0] for c in city_idx],
        "state": [CITIES[c][1] for c in city_idx],
        "loyalty_tier": rng.choice(LOYALTY_TIERS, n, p=[0.45, 0.30, 0.18, 0.07]),
        "preferred_store_id": [rnd.choice(store_by_city[CITIES[c][0]]) for c in city_idx],
        "marketing_opt_in": rng.random(n) > 0.4,
        "signup_date": [d.isoformat() for d in signup],
        "updated_at": [ts_str(datetime.combine(d, datetime.min.time()) + timedelta(hours=10))
                       for d in signup],
    })
    # Planted issues
    dup = df.sample(frac=0.02, random_state=3).index
    donors = df.drop(index=dup).sample(n=len(dup), random_state=4)["email"].values
    df.loc[dup, "email"] = donors
    nul = df.sample(frac=0.03, random_state=5).index
    df.loc[nul, "city"] = None
    mixed = df.sample(frac=0.05, random_state=6).index
    half = len(mixed) // 2
    df.loc[mixed[:half], "first_name"] = df.loc[mixed[:half], "first_name"].str.upper()
    df.loc[mixed[half:], "last_name"] = df.loc[mixed[half:], "last_name"].str.lower()
    key["customers"] = {"rows": n, "duplicate_email_rows": len(dup),
                        "null_city": len(nul), "mixed_case_names": len(mixed)}
    return df


def gen_customers_cdc(rng: np.random.Generator, rnd: random.Random, customers: pd.DataFrame,
                      out_dir: str, per_day: int, key: dict) -> None:
    cdc_dir = mkdir(out_dir, "customers_cdc")
    next_id = len(customers) + 1
    ids = customers["customer_id"].tolist()
    deleted: list[str] = []
    stats = {"files": CDC_DAYS, "rows": 0, "updates_to_deleted_keys": 0, "late_timestamps": 0}
    cdc_start = START_DATE + timedelta(days=N_DAYS)
    for d in range(CDC_DAYS):
        day = cdc_start + timedelta(days=d)
        rows = []
        for _ in range(per_day):
            r = rng.random()
            t = datetime.combine(day, datetime.min.time()) + timedelta(seconds=int(rng.integers(0, 86400)))
            if r < 0.25:  # insert
                c = CITIES[int(rng.integers(0, len(CITIES)))]
                f, l = rnd.choice(FIRST_NAMES), rnd.choice(LAST_NAMES)
                cid = f"C{next_id:07d}"
                next_id += 1
                ids.append(cid)
                rows.append({"op": "I", "customer_id": cid, "first_name": f, "last_name": l,
                             "email": f"{f.lower()}.{l.lower().replace(chr(39), '')}{next_id}@mail.example",
                             "phone": random_phone(rng, 1)[0], "city": c[0], "state": c[1],
                             "loyalty_tier": "None", "marketing_opt_in": True, "change_ts": t})
            elif r < 0.93:  # update
                if deleted and rng.random() < 0.012:
                    cid = rnd.choice(deleted)
                    stats["updates_to_deleted_keys"] += 1
                else:
                    cid = rnd.choice(ids)
                base = {"op": "U", "customer_id": cid, "first_name": None, "last_name": None,
                        "email": None, "phone": None, "city": None, "state": None,
                        "loyalty_tier": None, "marketing_opt_in": None, "change_ts": t}
                what = rnd.choice(["city", "tier", "email", "optin"])
                if what == "city":
                    c = CITIES[int(rng.integers(0, len(CITIES)))]
                    base.update(city=c[0], state=c[1])
                elif what == "tier":
                    base["loyalty_tier"] = rnd.choice(LOYALTY_TIERS[1:])
                elif what == "email":
                    base["email"] = f"{cid.lower()}.new{d}@mail.example"
                else:
                    base["marketing_opt_in"] = bool(rng.random() > 0.5)
                rows.append(base)
            else:  # delete
                cid = rnd.choice(ids)
                deleted.append(cid)
                rows.append({"op": "D", "customer_id": cid, "first_name": None, "last_name": None,
                             "email": None, "phone": None, "city": None, "state": None,
                             "loyalty_tier": None, "marketing_opt_in": None, "change_ts": t})
        df = pd.DataFrame(rows)
        # out-of-order: shuffle rows and push ~1% of timestamps into the previous day
        df = df.sample(frac=1.0, random_state=100 + d).reset_index(drop=True)
        if d > 0:
            late = df.sample(frac=0.01, random_state=200 + d).index
            df.loc[late, "change_ts"] = df.loc[late, "change_ts"] - timedelta(days=1)
            stats["late_timestamps"] += len(late)
        df["change_ts"] = df["change_ts"].map(ts_str)
        df.to_csv(os.path.join(cdc_dir, f"customers_cdc_{day.isoformat()}.csv"), index=False)
        stats["rows"] += len(df)
    key["customers_cdc"] = stats


def gen_suppliers(rng: np.random.Generator, rnd: random.Random, out_dir: str, key: dict) -> None:
    sup_dir = mkdir(out_dir, "suppliers")
    prefixes = ["Sahyadri", "Deccan", "Coastal", "Northern", "Eastern", "Ganga", "Malabar",
                "Western", "Konkan", "Vindhya"]
    suffixes = ["Foods", "Agro", "Traders", "Distributors", "Consumer Products", "Dairy Co-op",
                "FMCG", "Supplies"]
    all_rows = []
    for i in range(80):
        c = CITIES[int(rng.integers(0, len(CITIES)))]
        name = f"{rnd.choice(prefixes)} {rnd.choice(suffixes)}"
        all_rows.append({
            "supplier_id": f"SUP{i + 1:04d}",
            "supplier_name": f"{name} Pvt Ltd",
            "address": {"city": c[0], "state": c[1], "country": "India"},
            "contact": {"email": f"orders@sup{i + 1:04d}.example", "phone": messy_phone(rnd)},
            "categories_supplied": rnd.sample(list(CATEGORIES), k=int(rng.integers(1, 4))),
            "payment_terms_days": rnd.choice([15, 30, 45, 60]),
            "rating": round(float(rng.uniform(2.5, 5.0)), 1),
            "onboarded_date": (START_DATE - timedelta(days=int(rng.integers(60, 2500)))).isoformat(),
        })
    pages = 4
    size = 20
    for p in range(pages):
        doc = {
            "page": p + 1, "page_size": size, "total_records": len(all_rows), "total_pages": pages,
            "next_page": f"page_{p + 2}.json" if p + 1 < pages else None,
            "data": all_rows[p * size:(p + 1) * size],
        }
        with open(os.path.join(sup_dir, f"page_{p + 1}.json"), "w") as fh:
            json.dump(doc, fh, indent=2)
    key["suppliers"] = {"records": 80, "pages": pages, "phone_formats": "6 mixed formats"}


def gen_orders(rng: np.random.Generator, rnd: random.Random, customers: pd.DataFrame,
               products: pd.DataFrame, stores: pd.DataFrame, out_dir: str,
               n_orders: int, key: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (orders, items) with a 'file_date' column used for partitioning."""
    # Daily volume with weekly seasonality and mild growth
    day_idx = np.arange(N_DAYS)
    dows = np.array([(START_DATE + timedelta(days=int(i))).weekday() for i in day_idx])
    weight = (1 + 0.004 * day_idx) * np.where(dows >= 5, 1.35, 1.0)
    weight[np.isin(day_idx, [45, 46])] *= 1.8  # a mid-August sale
    counts = rng.multinomial(n_orders, weight / weight.sum())

    order_day = np.repeat(day_idx, counts)
    n = len(order_day)
    secs = np.clip(rng.normal(15 * 3600, 3.5 * 3600, n), 7 * 3600, 23 * 3600 - 1).astype(int)
    order_ts = [datetime.combine(START_DATE + timedelta(days=int(d)), datetime.min.time())
                + timedelta(seconds=int(s)) for d, s in zip(order_day, secs)]
    order_ts.sort()

    cust_ids = customers["customer_id"].values
    cust_pick = rng.integers(0, len(cust_ids), n)
    customer_col = cust_ids[cust_pick].astype(object)
    orphan = rng.random(n) < 0.003
    customer_col[orphan] = [f"C9{rng.integers(0, 999999):06d}" for _ in range(orphan.sum())]

    pref_store = customers.set_index("customer_id")["preferred_store_id"]
    store_ids = stores["store_id"].values
    channel = rng.choice(CHANNELS, n, p=[0.55, 0.20, 0.25])
    store_col = []
    for cid, use_pref in zip(customer_col, rng.random(n) < 0.8):
        if use_pref and cid in pref_store.index:
            store_col.append(pref_store[cid])
        else:
            store_col.append(store_ids[int(rng.integers(0, len(store_ids)))])
    status = rng.choice(["Completed", "Cancelled", "Returned"], n, p=[0.93, 0.04, 0.03])
    pay = rng.choice(PAYMENT_TYPES, n, p=[0.52, 0.20, 0.14, 0.08, 0.06])
    pay = np.where((channel != "Store") & (pay == "CASH"), "UPI", pay)

    order_ids = [f"O{i + 1:08d}" for i in range(n)]
    order_dates = [t.date() for t in order_ts]

    # Late-arriving orders land in a later file
    late = rng.random(n) < 0.015
    lag = rng.integers(1, 4, n)
    file_date = [min(od + timedelta(days=int(lg)), START_DATE + timedelta(days=N_DAYS - 1)) if lt else od
                 for od, lt, lg in zip(order_dates, late, lag)]

    # Items
    n_items = np.clip(rng.poisson(1.5, n) + 1, 1, 12)
    item_order_idx = np.repeat(np.arange(n), n_items)
    m = len(item_order_idx)
    prod_ok = products[products["unit_price"] > 0].reset_index(drop=True)
    pidx = rng.zipf(1.3, m) % len(prod_ok)  # popular products sell more
    qty = np.clip(rng.geometric(0.55, m), 1, 10)
    zero_q = rng.random(m) < 0.002
    qty[zero_q] = 0
    disc = rng.choice([0, 0, 0, 5, 10, 15, 20], m)
    unit = prod_ok["unit_price"].values[pidx]
    line_total = np.round(unit * qty * (1 - disc / 100.0), 2)

    items = pd.DataFrame({
        "order_item_id": [f"OI{i + 1:09d}" for i in range(m)],
        "order_id": np.array(order_ids, dtype=object)[item_order_idx],
        "line_number": np.concatenate([np.arange(1, k + 1) for k in n_items]),
        "product_id": prod_ok["product_id"].values[pidx],
        "quantity": qty,
        "unit_price": unit,
        "discount_pct": disc,
        "line_total": line_total,
    })
    totals = items.groupby("order_id", sort=False)["line_total"].sum()
    orders = pd.DataFrame({
        "order_id": order_ids,
        "order_ts": [ts_str(t) for t in order_ts],
        "customer_id": customer_col,
        "store_id": store_col,
        "channel": channel,
        "order_status": status,
        "payment_method": pay,
        "item_count": n_items,
        "order_total": np.round(totals.reindex(order_ids).values, 2),
        "currency": "INR",
        "created_at": [ts_str(t) for t in order_ts],
        "updated_at": [ts_str(t + timedelta(minutes=int(rng.integers(1, 90)))) for t in order_ts],
    })
    orders["file_date"] = [d.isoformat() for d in file_date]
    items = items.merge(orders[["order_id", "file_date"]], on="order_id", how="left")

    o_dir = mkdir(out_dir, "orders")
    i_dir = mkdir(out_dir, "order_items")
    for fd, g in orders.groupby("file_date"):
        g.drop(columns="file_date").to_csv(os.path.join(o_dir, f"orders_{fd}.csv"), index=False)
    for fd, g in items.groupby("file_date"):
        g.drop(columns="file_date").to_csv(os.path.join(i_dir, f"order_items_{fd}.csv"), index=False)

    key["orders"] = {"rows": n, "files": N_DAYS, "late_arriving_orders": int(sum(fd != od for fd, od in zip(file_date, order_dates))),
                     "orphan_customer_ids": int(orphan.sum())}
    key["order_items"] = {"rows": m, "zero_quantity_lines": int(zero_q.sum())}
    return orders, items


def gen_payments(rng: np.random.Generator, orders: pd.DataFrame, out_dir: str, key: dict) -> None:
    schema_change_day = START_DATE + timedelta(days=60)
    path = os.path.join(out_dir, "payments.jsonl")
    n_new_field = 0
    with open(path, "w") as fh:
        for i, row in enumerate(orders.itertuples(index=False)):
            paid_at = datetime.strptime(row.order_ts, "%Y-%m-%d %H:%M:%S") + timedelta(
                seconds=int(rng.integers(5, 600)))
            method = {"type": row.payment_method}
            if row.payment_method == "CARD":
                method["card"] = {"network": CARD_NETWORKS[i % 3], "last4": f"{rng.integers(0, 10000):04d}",
                                  "emi": bool(rng.random() < 0.05)}
            elif row.payment_method == "UPI":
                method["upi"] = {"app": ["CartPay", "QuickUPI", "PayNow"][i % 3]}
            elif row.payment_method == "WALLET":
                method["wallet"] = {"provider": ["CartWallet", "EzWallet"][i % 2]}
            status = {"Completed": "CAPTURED", "Cancelled": "VOIDED", "Returned": "REFUNDED"}[row.order_status]
            rec = {
                "payment_id": f"PAY{i + 1:09d}",
                "order_id": row.order_id,
                "paid_at": paid_at.isoformat(),
                "amount": {"value": float(row.order_total), "currency": "INR"},
                "method": method,
                "status": status,
                "attempts": [{"attempt": a + 1, "result": "FAILED" if a < k else "SUCCESS"}
                             for k in [int(rng.random() < 0.06)] for a in range(k + 1)],
            }
            if paid_at.date() >= schema_change_day:
                rec["loyalty_points_redeemed"] = int(rng.integers(0, 3) * 50)
                n_new_field += 1
            fh.write(json.dumps(rec) + "\n")
    key["payments"] = {"rows": len(orders),
                       "schema_change": f"field loyalty_points_redeemed added from {schema_change_day}",
                       "rows_with_new_field": n_new_field}


def gen_clickstream(rng: np.random.Generator, rnd: random.Random, customers: pd.DataFrame,
                    products: pd.DataFrame, out_dir: str, n_events: int, key: dict) -> None:
    cs_dir = mkdir(out_dir, "clickstream")
    per_day = rng.multinomial(n_events, np.ones(N_DAYS) / N_DAYS)
    cust_ids = customers["customer_id"].values
    prod_ids = products["product_id"].values
    malformed = dup = 0
    ev_counter = 0
    for d, cnt in enumerate(per_day):
        day = START_DATE + timedelta(days=d)
        secs = np.sort(rng.integers(0, 86400, cnt))
        types = rng.choice(EVENT_TYPES, cnt, p=EVENT_WEIGHTS)
        lines = []
        session = None
        for s, et in zip(secs, types):
            if session is None or rng.random() < 0.15:
                session = {
                    "session_id": f"sess-{day:%Y%m%d}-{rng.integers(0, 16**8):08x}",
                    "customer_id": str(cust_ids[int(rng.integers(0, len(cust_ids)))]) if rng.random() < 0.7 else None,
                    "device": rnd.choice(DEVICES),
                    "city": CITIES[int(rng.integers(0, len(CITIES)))][0],
                }
            ev_counter += 1
            ev = {
                "event_id": f"evt-{ev_counter:010d}",
                "event_ts": (datetime.combine(day, datetime.min.time()) + timedelta(seconds=int(s))).isoformat() + "Z",
                "event_type": str(et),
                **session,
                "page": {"page_view": "/home", "search": "/search", "product_view": "/product",
                         "add_to_cart": "/product", "remove_from_cart": "/cart",
                         "checkout_start": "/checkout", "purchase": "/order-confirmed"}[et],
                "product_id": str(prod_ids[int(rng.integers(0, len(prod_ids)))])
                if et in ("product_view", "add_to_cart", "remove_from_cart") else None,
                "search_term": rnd.choice(SEARCH_TERMS) if et == "search" else None,
            }
            line = json.dumps(ev)
            r = rng.random()
            if r < 0.002:
                line = line[: int(len(line) * rng.uniform(0.3, 0.8))]  # truncated / malformed
                malformed += 1
            lines.append(line)
            if r > 0.995:
                lines.append(line)  # exact duplicate event
                dup += 1
        with open(os.path.join(cs_dir, f"events_{day.isoformat()}.jsonl"), "w") as fh:
            fh.write("\n".join(lines) + "\n")
    key["clickstream"] = {"events": int(per_day.sum()), "files": N_DAYS,
                          "malformed_lines": malformed, "duplicate_event_lines": dup}


def gen_inventory(rng: np.random.Generator, stores: pd.DataFrame, products: pd.DataFrame,
                  out_dir: str, key: dict) -> None:
    inv_dir = mkdir(out_dir, "inventory")
    assortment = {s: rng.choice(products["product_id"].values, 500, replace=False)
                  for s in stores["store_id"]}
    store_col = np.repeat(stores["store_id"].values, 500)
    prod_col = np.concatenate([assortment[s] for s in stores["store_id"]])
    n = len(store_col)
    on_hand = rng.integers(0, 300, n).astype(int)
    reorder = rng.integers(10, 60, n).astype(int)
    neg_total = 0
    first = START_DATE + timedelta(days=N_DAYS - INVENTORY_DAYS)
    for d in range(INVENTORY_DAYS):
        day = first + timedelta(days=d)
        sold = rng.poisson(8, n)
        received = np.where(on_hand < reorder, rng.integers(50, 200, n), 0)
        on_hand = on_hand - sold + received
        on_hand = np.where(on_hand < 0, 0, on_hand)
        snap = on_hand.copy()
        neg = rng.random(n) < 0.003
        snap[neg] = -rng.integers(1, 20, neg.sum())
        neg_total += int(neg.sum())
        df = pd.DataFrame({
            "snapshot_date": pd.to_datetime([day] * n).date,
            "store_id": store_col,
            "product_id": prod_col,
            "on_hand_qty": snap.astype("int32"),
            "reorder_point": reorder.astype("int32"),
            "on_order_qty": np.where(snap < reorder, rng.integers(50, 200, n), 0).astype("int32"),
            "last_received_date": pd.to_datetime([day - timedelta(days=int(x)) for x in rng.integers(0, 10, n)]).date,
        })
        df.to_parquet(os.path.join(inv_dir, f"inventory_{day.isoformat()}.parquet"), index=False)
    key["inventory"] = {"rows_per_snapshot": n, "snapshots": INVENTORY_DAYS,
                        "negative_on_hand_rows": neg_total}


CONTROL_SQL = """-- Cartwise metadata-driven ingestion control table (Azure SQL Database)
-- Used on day 18: one generic ADF pipeline loops over the active rows of this table.

IF OBJECT_ID('dbo.etl_control') IS NOT NULL DROP TABLE dbo.etl_control;
CREATE TABLE dbo.etl_control (
    source_id          INT IDENTITY(1,1) PRIMARY KEY,
    source_name        VARCHAR(100)  NOT NULL,
    source_type        VARCHAR(20)   NOT NULL,   -- FILE | SQL | REST
    source_container   VARCHAR(100)  NULL,
    source_path        VARCHAR(400)  NULL,        -- folder / file pattern / relative URL
    source_query       VARCHAR(2000) NULL,        -- for SQL sources
    file_format        VARCHAR(20)   NULL,        -- CSV | JSON | JSONL | PARQUET
    sink_container     VARCHAR(100)  NOT NULL,
    sink_path          VARCHAR(400)  NOT NULL,
    load_type          VARCHAR(20)   NOT NULL,    -- FULL | INCREMENTAL
    watermark_column   VARCHAR(100)  NULL,
    last_watermark     DATETIME2     NULL,
    priority           INT           NOT NULL DEFAULT 100,
    is_active          BIT           NOT NULL DEFAULT 1,
    updated_at         DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
);

INSERT INTO dbo.etl_control
 (source_name, source_type, source_container, source_path, source_query, file_format,
  sink_container, sink_path, load_type, watermark_column, last_watermark, priority)
VALUES
 ('stores',        'FILE', 'landing', 'stores.csv',                 NULL, 'CSV',     'bronze', 'stores/',        'FULL',        NULL,         NULL, 10),
 ('products',      'FILE', 'landing', 'products.csv',               NULL, 'CSV',     'bronze', 'products/',      'FULL',        NULL,         NULL, 10),
 ('customers',     'FILE', 'landing', 'customers.csv',              NULL, 'CSV',     'bronze', 'customers/',     'FULL',        NULL,         NULL, 20),
 ('customers_cdc', 'FILE', 'landing', 'customers_cdc/*.csv',        NULL, 'CSV',     'bronze', 'customers_cdc/', 'INCREMENTAL', 'change_ts',  '1900-01-01', 30),
 ('orders_sql',    'SQL',  NULL,      NULL,
     'SELECT * FROM dbo.orders WHERE updated_at > ''@{watermark}'' AND updated_at <= ''@{new_watermark}''',
                                                                          'PARQUET', 'bronze', 'orders/',        'INCREMENTAL', 'updated_at', '1900-01-01', 40),
 ('order_items',   'FILE', 'landing', 'order_items/*.csv',          NULL, 'CSV',     'bronze', 'order_items/',   'INCREMENTAL', NULL,         NULL, 40),
 ('payments',      'FILE', 'landing', 'payments.jsonl',             NULL, 'JSONL',   'bronze', 'payments/',      'FULL',        NULL,         NULL, 50),
 ('clickstream',   'FILE', 'landing', 'clickstream/*.jsonl',        NULL, 'JSONL',   'bronze', 'clickstream/',   'INCREMENTAL', NULL,         NULL, 60),
 ('inventory',     'FILE', 'landing', 'inventory/*.parquet',        NULL, 'PARQUET', 'bronze', 'inventory/',     'INCREMENTAL', NULL,         NULL, 60),
 ('suppliers_api', 'REST', NULL,      'suppliers/page_1.json',      NULL, 'JSON',    'bronze', 'suppliers/',     'FULL',        NULL,         NULL, 70);

-- Audit table written by every pipeline run
IF OBJECT_ID('dbo.etl_audit') IS NOT NULL DROP TABLE dbo.etl_audit;
CREATE TABLE dbo.etl_audit (
    audit_id        BIGINT IDENTITY(1,1) PRIMARY KEY,
    pipeline_run_id VARCHAR(100),
    source_name     VARCHAR(100),
    status          VARCHAR(20),       -- SUCCEEDED | FAILED | SKIPPED
    rows_read       BIGINT,
    rows_written    BIGINT,
    error_message   VARCHAR(4000),
    started_at      DATETIME2,
    ended_at        DATETIME2
);
"""

SOURCE_SQL = """-- Cartwise operational source database (Azure SQL Database)
-- Used from day 16: load orders_*.csv into dbo.orders (ADF copy or bcp), then practise
-- watermark and change-tracking loads against it.

IF OBJECT_ID('dbo.orders') IS NOT NULL DROP TABLE dbo.orders;
CREATE TABLE dbo.orders (
    order_id        VARCHAR(12)   NOT NULL PRIMARY KEY,
    order_ts        DATETIME2     NOT NULL,
    customer_id     VARCHAR(10)   NOT NULL,
    store_id        VARCHAR(5)    NOT NULL,
    channel         VARCHAR(10)   NOT NULL,
    order_status    VARCHAR(12)   NOT NULL,
    payment_method  VARCHAR(12)   NOT NULL,
    item_count      INT           NOT NULL,
    order_total     DECIMAL(12,2) NOT NULL,
    currency        CHAR(3)       NOT NULL,
    created_at      DATETIME2     NOT NULL,
    updated_at      DATETIME2     NOT NULL
);
CREATE INDEX ix_orders_updated_at ON dbo.orders(updated_at);

-- Day 21: enable change tracking for the CDC-style incremental lab
ALTER DATABASE CURRENT SET CHANGE_TRACKING = ON (CHANGE_RETENTION = 7 DAYS, AUTO_CLEANUP = ON);
ALTER TABLE dbo.orders ENABLE CHANGE_TRACKING WITH (TRACK_COLUMNS_UPDATED = OFF);

-- Day 21: simulate source changes after the first load
-- UPDATE TOP (500) dbo.orders SET order_status = 'Returned', updated_at = SYSUTCDATETIME()
--   WHERE order_status = 'Completed';
"""


def main() -> None:
    args = parse_args()
    rng = np.random.default_rng(args.seed)
    rnd = random.Random(args.seed)
    out = mkdir(args.out)
    key: dict = {"seed": args.seed, "scale": args.scale,
                 "generated_at": datetime.now().isoformat(timespec="seconds"),
                 "order_date_range": f"{START_DATE} to {START_DATE + timedelta(days=N_DAYS - 1)}"}

    n_customers = int(20_000 * args.scale)
    n_orders = int(100_000 * args.scale)
    n_events = int(200_000 * args.scale)

    print("stores ...");      stores = gen_stores(rng)
    stores.to_csv(os.path.join(out, "stores.csv"), index=False)
    print("products ...");    products = gen_products(rng, rnd, key)
    products.to_csv(os.path.join(out, "products.csv"), index=False)
    print("customers ...");   customers = gen_customers(rng, rnd, n_customers, stores, key)
    customers.to_csv(os.path.join(out, "customers.csv"), index=False)
    print("customers_cdc ..."); gen_customers_cdc(rng, rnd, customers, out, int(600 * max(args.scale, 0.1)), key)
    print("suppliers ...");   gen_suppliers(rng, rnd, out, key)
    print("orders + items ..."); orders, _ = gen_orders(rng, rnd, customers, products, stores, out, n_orders, key)
    print("payments ...");    gen_payments(rng, orders, out, key)
    print("clickstream ..."); gen_clickstream(rng, rnd, customers, products, out, n_events, key)
    print("inventory ...");   gen_inventory(rng, stores, products, out, key)

    ctl = mkdir(out, "control")
    with open(os.path.join(ctl, "etl_control.sql"), "w") as fh:
        fh.write(CONTROL_SQL)
    with open(os.path.join(ctl, "azure_sql_source.sql"), "w") as fh:
        fh.write(SOURCE_SQL)
    key["stores"] = {"rows": len(stores)}
    print(f"Done. Output in {os.path.abspath(out)}")


if __name__ == "__main__":
    main()
