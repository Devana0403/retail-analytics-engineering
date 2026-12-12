"""Generate synthetic retail source data with intentional quality issues.
Same --seed produces the same output."""
import argparse
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from faker import Faker

STATES = ["CA", "NY", "TX", "WA", "IL", "FL", "GA", "CO"]
CATEGORIES = {"Electronics": (40, 400), "Apparel": (10, 120),
              "Home": (15, 200), "Grocery": (2, 25)}
ORDER_STATUSES = ["completed"] * 9 + ["cancelled", "returned"]


def make_customers(fake, rng, n, now):
    rows = []
    for i in range(1, n + 1):
        rows.append({
            "customer_id": f"C{i:06d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.email() if rng.random() > 0.03 else None,  # ~3% missing
            "state": rng.choice(STATES),
            "updated_at": now - timedelta(days=rng.randint(0, 365)),
        })
    # ~5% re-sent records: newer timestamp, sometimes a new state in lowercase
    for row in rng.sample(rows, k=n // 20):
        dup = dict(row)
        dup["updated_at"] = row["updated_at"] + timedelta(days=rng.randint(1, 30))
        if rng.random() < 0.5:
            dup["state"] = rng.choice(STATES).lower()
        rows.append(dup)
    return rows


def make_products(fake, rng, n):
    cats = list(CATEGORIES)
    rows = []
    for i in range(1, n + 1):
        cat = rng.choice(cats)
        lo, hi = CATEGORIES[cat]
        rows.append({
            "product_id": f"P{i:05d}",
            "product_name": fake.catch_phrase(),
            "category": cat,
            "list_price": round(rng.uniform(lo, hi), 2),
        })
    return rows


def make_stores(fake, rng, n, start):
    return [{
        "store_id": f"S{i:03d}",
        "store_name": f"{fake.city()} Store",
        "region": rng.choice(["West", "East", "Central", "South"]),
        "opened_date": (start - timedelta(days=rng.randint(100, 2000))).date(),
    } for i in range(1, n + 1)]


def make_sales(rng, customer_ids, stores, products, n_orders, start, end):
    orders, items = [], []
    span_days = (end - start).days
    seq = 1
    for i in range(1, n_orders + 1):
        order_id = f"O{i:08d}"
        orders.append({
            "order_id": order_id,
            "customer_id": rng.choice(customer_ids),
            "store_id": rng.choice(stores)["store_id"],
            "order_ts": start + timedelta(days=rng.randint(0, span_days),
                                          seconds=rng.randint(0, 86399)),
            "order_status": rng.choice(ORDER_STATUSES),
        })
        for _ in range(rng.choice([1, 1, 1, 2, 2, 3])):
            p = rng.choice(products)
            items.append({
                "order_item_id": f"OI{seq:09d}",
                "order_id": order_id,
                "product_id": p["product_id"],
                "quantity": rng.randint(1, 4),
                "unit_price": p["list_price"],
                "discount_pct": rng.choice([0, 0, 0, 0.05, 0.10, 0.20]),
            })
            seq += 1
    # ~1% duplicated order lines (retry-on-timeout style)
    items += rng.sample(items, k=len(items) // 100)
    return orders, items


def make_inventory(rng, stores, products, start, end):
    rows, d = [], start
    while d <= end:
        for s in stores:
            for p in products:
                rows.append({
                    "snapshot_date": d.date(),
                    "store_id": s["store_id"],
                    "product_id": p["product_id"],
                    "on_hand_qty": max(0, int(rng.gauss(40, 15))),
                })
        d += timedelta(days=7)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="data/raw")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--customers", type=int, default=5000)
    parser.add_argument("--products", type=int, default=200)
    parser.add_argument("--stores", type=int, default=10)
    parser.add_argument("--orders", type=int, default=100_000)
    parser.add_argument("--years", type=int, default=2)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    fake = Faker()
    Faker.seed(args.seed)

    end = datetime(2026, 12, 1)
    start = end - timedelta(days=365 * args.years)

    customers = make_customers(fake, rng, args.customers, end)
    products = make_products(fake, rng, args.products)
    stores = make_stores(fake, rng, args.stores, start)
    customer_ids = sorted({c["customer_id"] for c in customers})
    orders, items = make_sales(rng, customer_ids, stores, products,
                               args.orders, start, end)
    inventory = make_inventory(rng, stores, products, start, end)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in {
        "customers": customers, "products": products, "stores": stores,
        "orders": orders, "order_items": items, "inventory": inventory,
    }.items():
        pd.DataFrame(rows).to_csv(out / f"{name}.csv", index=False)
        print(f"{name}: {len(rows):,} rows")


if __name__ == "__main__":
    main()