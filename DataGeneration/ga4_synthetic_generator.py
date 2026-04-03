"""
GA4-Style Synthetic Clickstream + Ecommerce Dataset Generator
=============================================================
Generates three CSVs mirroring GA4 BigQuery export schema:
  - ga4_events.csv       : raw event stream
  - ga4_sessions.csv     : session-level aggregates
  - ga4_transactions.csv : purchase / ecommerce records

Usage
-----
  python ga4_synthetic_generator.py                         # defaults
  python ga4_synthetic_generator.py --sessions 100000 --days 90 --vertical Electronics
  python ga4_synthetic_generator.py --help

Requirements: Python 3.8+, no third-party dependencies.
"""

import argparse
import csv
import math
import os
import random
import string
import sys
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# Config tables
# ---------------------------------------------------------------------------

CHANNELS      = ["organic_search", "direct", "paid_search", "social", "email", "referral", "affiliate"]
CHANNEL_W     = [30, 20, 18, 12, 8, 7, 5]

DEVICES       = ["desktop", "mobile", "tablet"]
DEVICE_W      = [50, 40, 10]

BROWSERS      = ["Chrome", "Safari", "Firefox", "Edge", "Samsung Internet"]

OS_MAP = {
    "desktop": ["Windows", "macOS", "Linux"],
    "mobile":  ["Android", "iOS"],
    "tablet":  ["Android", "iPadOS"],
}

COUNTRIES = ["India", "United States", "United Kingdom", "Germany", "Singapore", "UAE", "Canada", "Australia"]
COUNTRY_W = [40, 20, 10, 8, 7, 6, 5, 4]

CITIES = {
    "India":          ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune", "Chennai"],
    "United States":  ["New York", "San Francisco", "Chicago", "Austin", "Seattle"],
    "United Kingdom": ["London", "Manchester", "Birmingham"],
    "Germany":        ["Berlin", "Munich", "Hamburg"],
    "Singapore":      ["Singapore"],
    "UAE":            ["Dubai", "Abu Dhabi"],
    "Canada":         ["Toronto", "Vancouver"],
    "Australia":      ["Sydney", "Melbourne"],
}

PAYMENT_METHODS   = ["UPI", "Credit Card", "Debit Card", "Netbanking", "Wallet"]
PAYMENT_W         = [40, 25, 15, 12, 8]

PAGES = [
    "/", "/collections/all", "/product", "/cart",
    "/checkout", "/account", "/search", "/about", "/blog",
]

PRODUCTS_MAP = {
    "Fashion":       ["Classic White Tee", "Slim Fit Jeans", "Floral Dress", "Leather Jacket",
                      "Sneakers", "Formal Shirt", "Chinos", "Maxi Skirt"],
    "Electronics":   ["Wireless Earbuds", "Bluetooth Speaker", "Laptop Stand", "USB-C Hub",
                      "Webcam 4K", "Mechanical Keyboard", "Monitor 27\"", "Power Bank"],
    "Beauty":        ["Vitamin C Serum", "SPF 50 Sunscreen", "Lip Gloss Set", "Foundation Stick",
                      "Hair Mask", "Perfume 100ml", "Eye Cream", "Toner"],
    "Home & Kitchen":["French Press", "Air Fryer 4L", "Bamboo Cutting Board", "Steel Cookware Set",
                      "Coffee Mug", "Bedsheet Set", "Pillow Cover", "Aroma Diffuser"],
    "Sports":        ["Yoga Mat", "Resistance Bands", "Running Shoes", "Protein Shaker",
                      "Gym Gloves", "Jump Rope", "Foam Roller", "Sports Backpack"],
}

EVENT_SEQUENCE = [
    "session_start", "page_view", "scroll", "view_item_list",
    "view_item", "click", "add_to_cart", "begin_checkout",
    "add_payment_info", "purchase",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def weighted_choice(population, weights):
    total = sum(weights)
    r = random.uniform(0, total)
    cumulative = 0
    for item, w in zip(population, weights):
        cumulative += w
        if r <= cumulative:
            return item
    return population[-1]


def uid(length=12):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))


def fmt_dt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def progress(current, total, bar_width=40):
    pct = current / total
    filled = int(bar_width * pct)
    bar = "#" * filled + "-" * (bar_width - filled)
    sys.stdout.write(f"\r  [{bar}] {current:,}/{total:,}  ({pct*100:.1f}%)")
    sys.stdout.flush()

# ---------------------------------------------------------------------------
# Core generator
# ---------------------------------------------------------------------------

def generate(
    n_sessions: int = 5_000,
    n_days: int = 30,
    avg_order_value: float = 1_800.0,
    conversion_rate: float = 0.04,
    bounce_rate: float = 0.40,
    vertical: str = "Fashion",
    seed: int = 42,
    output_dir: str = ".",
) -> dict:
    random.seed(seed)
    products = PRODUCTS_MAP.get(vertical, PRODUCTS_MAP["Fashion"])

    end_date   = datetime.now().replace(microsecond=0)
    start_date = end_date - timedelta(days=n_days)

    # Pre-generate user pool (~75 % of sessions are returning users)
    user_pool_size = max(1, int(n_sessions * 0.75))
    user_pool = [uid() for _ in range(user_pool_size)]

    events_rows       = []
    sessions_rows     = []
    transactions_rows = []

    print(f"\nGenerating {n_sessions:,} sessions over {n_days} days  |  vertical: {vertical}")

    for i in range(n_sessions):
        if i % 500 == 0:
            progress(i, n_sessions)

        # ---- Session metadata ----------------------------------------
        session_id  = uid()
        user_id     = random.choice(user_pool)
        channel     = weighted_choice(CHANNELS, CHANNEL_W)
        device      = weighted_choice(DEVICES, DEVICE_W)
        browser     = random.choice(BROWSERS)
        os_name     = random.choice(OS_MAP[device])
        country     = weighted_choice(COUNTRIES, COUNTRY_W)
        city        = random.choice(CITIES[country])
        session_num = random.randint(1, 5)

        # Random timestamp within range
        delta_sec     = int((end_date - start_date).total_seconds())
        session_start = start_date + timedelta(seconds=random.randint(0, delta_sec))

        is_bounce   = random.random() < bounce_rate
        n_events    = 1 if is_bounce else random.randint(3, 18)
        duration_s  = random.randint(5, 30) if is_bounce else random.randint(60, 600)
        is_engaged  = (not is_bounce) and duration_s > 10
        is_purchase = (not is_bounce) and (random.random() < conversion_rate)
        landing_page= random.choice(PAGES)

        source, medium = (channel.split("_")[0], channel.split("_")[1]) \
                         if "_" in channel else (channel, "(none)")

        # ---- Session row -----------------------------------------------
        sessions_rows.append({
            "session_id":         session_id,
            "user_pseudo_id":     user_id,
            "date":               fmt_dt(session_start),
            "channel_grouping":   channel,
            "source":             source,
            "medium":             medium,
            "device_category":    device,
            "browser":            browser,
            "os":                 os_name,
            "country":            country,
            "city":               city,
            "landing_page":       landing_page,
            "session_duration_s": duration_s,
            "pageviews":          n_events,
            "bounce":             1 if is_bounce else 0,
            "engaged_session":    1 if is_engaged else 0,
            "conversion":         1 if is_purchase else 0,
            "ga_session_number":  session_num,
        })

        # ---- Event rows ------------------------------------------------
        t = session_start
        for e_idx in range(n_events):
            if e_idx == 0:
                event_name = "session_start"
            elif e_idx == n_events - 1 and is_purchase:
                event_name = "purchase"
            else:
                event_name = random.choice(EVENT_SEQUENCE[1:-1])

            t += timedelta(seconds=random.randint(5, 60))
            page = random.choice(PAGES)

            row = {
                "event_name":         event_name,
                "event_timestamp":    fmt_dt(t),
                "session_id":         session_id,
                "user_pseudo_id":     user_id,
                "page_location":      "https://store.example.com" + page,
                "page_title":         page.strip("/").replace("-", " ") or "Home",
                "device_category":    device,
                "browser":            browser,
                "os":                 os_name,
                "country":            country,
                "city":               city,
                "traffic_source":     channel,
                "ga_session_number":  session_num,
                "item_name":          "",
                "item_id":            "",
                "item_category":      "",
                "price":              "",
                "quantity":           "",
            }

            # Enrich commerce events
            if event_name in ("view_item", "add_to_cart", "purchase"):
                row["item_name"]     = random.choice(products)
                row["item_id"]       = "SKU-" + str(random.randint(1000, 9999))
                row["item_category"] = vertical
                row["price"]         = round(random.uniform(avg_order_value * 0.5,
                                                             avg_order_value * 1.8), 2)
                row["quantity"]      = random.randint(1, 3)

            events_rows.append(row)

        # ---- Transaction row -------------------------------------------
        if is_purchase:
            n_items = random.randint(1, 4)
            items   = []
            subtotal = 0.0
            for _ in range(n_items):
                price = round(random.uniform(avg_order_value * 0.4,
                                             avg_order_value * 1.5), 2)
                qty   = random.randint(1, 3)
                items.append(random.choice(products))
                subtotal += price * qty

            subtotal  = round(subtotal, 2)
            tax       = round(subtotal * 0.18, 2)          # 18 % GST
            shipping  = 0.0 if subtotal > 2000 else round(random.uniform(49, 149), 2)
            revenue   = round(subtotal + tax + shipping, 2)

            transactions_rows.append({
                "transaction_id":   "TXN-" + uid(8).upper(),
                "session_id":       session_id,
                "user_pseudo_id":   user_id,
                "date":             fmt_dt(session_start),
                "items":            " | ".join(items),
                "item_count":       n_items,
                "subtotal":         subtotal,
                "tax":              tax,
                "shipping":         shipping,
                "revenue":          revenue,
                "currency":         "INR",
                "payment_method":   weighted_choice(PAYMENT_METHODS, PAYMENT_W),
                "country":          country,
                "device_category":  device,
                "channel_grouping": channel,
                "vertical":         vertical,
            })

    progress(n_sessions, n_sessions)
    print()  # newline after progress bar

    return {
        "events":       events_rows,
        "sessions":     sessions_rows,
        "transactions": transactions_rows,
    }


# ---------------------------------------------------------------------------
# CSV writer
# ---------------------------------------------------------------------------

def write_csv(rows: list, path: str):
    if not rows:
        print(f"  (no rows — skipping {path})")
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    size_kb = os.path.getsize(path) / 1024
    print(f"  Wrote {len(rows):>10,} rows  →  {path}  ({size_kb:,.1f} KB)")


# ---------------------------------------------------------------------------
# Summary printer
# ---------------------------------------------------------------------------

def print_summary(data: dict):
    sessions     = data["sessions"]
    transactions = data["transactions"]
    events       = data["events"]

    total_rev    = sum(r["revenue"] for r in transactions)
    n_txns       = len(transactions)
    n_sess       = len(sessions)
    bounced      = sum(r["bounce"] for r in sessions)
    engaged      = sum(r["engaged_session"] for r in sessions)

    print("\n" + "=" * 56)
    print("  Dataset summary")
    print("=" * 56)
    print(f"  Total events       : {len(events):>10,}")
    print(f"  Total sessions     : {n_sess:>10,}")
    print(f"    Bounced          : {bounced:>10,}  ({bounced/n_sess*100:.1f} %)")
    print(f"    Engaged          : {engaged:>10,}  ({engaged/n_sess*100:.1f} %)")
    print(f"  Total transactions : {n_txns:>10,}  ({n_txns/n_sess*100:.2f} % CVR)")
    print(f"  Total revenue      : ₹{total_rev:>14,.2f}")
    if n_txns:
        print(f"  Avg order value    : ₹{total_rev/n_txns:>14,.2f}")

    # Channel breakdown
    from collections import Counter
    ch = Counter(r["channel_grouping"] for r in sessions)
    print("\n  Channel split (sessions):")
    for channel, count in ch.most_common():
        bar = "█" * int(count / n_sess * 40)
        print(f"    {channel:<20} {count:>6,}  {bar}")

    print("=" * 56 + "\n")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    p = argparse.ArgumentParser(
        description="Generate GA4-style synthetic clickstream + ecommerce CSVs",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--sessions",    type=int,   default=5_000,    help="Number of sessions to generate")
    p.add_argument("--days",        type=int,   default=30,       help="Date range in days (ending today)")
    p.add_argument("--aov",         type=float, default=1_800.0,  help="Average order value (INR)")
    p.add_argument("--cvr",         type=float, default=4.0,      help="Conversion rate %%")
    p.add_argument("--bounce",      type=float, default=40.0,     help="Bounce rate %%")
    p.add_argument("--vertical",    type=str,   default="Fashion",
                   choices=list(PRODUCTS_MAP.keys()),             help="Product vertical")
    p.add_argument("--seed",        type=int,   default=42,       help="Random seed for reproducibility")
    p.add_argument("--output-dir",  type=str,   default=".",      help="Output directory for CSVs")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    data = generate(
        n_sessions      = args.sessions,
        n_days          = args.days,
        avg_order_value = args.aov,
        conversion_rate = args.cvr / 100,
        bounce_rate     = args.bounce / 100,
        vertical        = args.vertical,
        seed            = args.seed,
        output_dir      = args.output_dir,
    )

    print("\nWriting CSVs...")
    write_csv(data["events"],       os.path.join(args.output_dir, "ga4_events.csv"))
    write_csv(data["sessions"],     os.path.join(args.output_dir, "ga4_sessions.csv"))
    write_csv(data["transactions"], os.path.join(args.output_dir, "ga4_transactions.csv"))

    print_summary(data)
