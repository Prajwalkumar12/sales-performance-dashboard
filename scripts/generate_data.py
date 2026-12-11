"""
Generate a synthetic retail sales dataset (orders across Indian cities) for the
Power BI dashboard. Output: data/sales_data.csv

    python scripts/generate_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(7)

# city -> (region, state, demand weight, profit-margin bias)
CITIES = {
    "Delhi":      ("North", "Delhi",          14, 0.06),
    "Gurugram":   ("North", "Haryana",         6, 0.03),
    "Chandigarh": ("North", "Chandigarh",      3, 0.01),
    "Jaipur":     ("North", "Rajasthan",       4, -0.02),
    "Lucknow":    ("North", "Uttar Pradesh",   4, -0.03),
    "Mumbai":     ("West",  "Maharashtra",    12, 0.02),
    "Pune":       ("West",  "Maharashtra",     6, 0.01),
    "Ahmedabad":  ("West",  "Gujarat",         5, 0.00),
    "Bengaluru":  ("South", "Karnataka",      10, 0.02),
    "Chennai":    ("South", "Tamil Nadu",      7, -0.01),
    "Hyderabad":  ("South", "Telangana",       7, 0.00),
    "Kochi":      ("South", "Kerala",          3, -0.04),
    "Kolkata":    ("East",  "West Bengal",     7, -0.05),
    "Patna":      ("East",  "Bihar",           3, -0.08),
    "Bhubaneswar":("East",  "Odisha",          2, -0.06),
    "Guwahati":   ("East",  "Assam",           2, -0.07),
}

# category -> sub-category -> (base unit price INR, base margin)
PRODUCTS = {
    "Technology": {
        "Phones": (18000, 0.14), "Laptops": (42000, 0.10), "Accessories": (1500, 0.22),
        "Printers": (14000, 0.12),
    },
    "Furniture": {
        "Chairs": (6500, 0.08), "Tables": (12000, -0.02), "Bookcases": (8000, 0.02),
        "Furnishings": (1200, 0.15),
    },
    "Office Supplies": {
        "Paper": (350, 0.30), "Binders": (450, 0.20), "Storage": (2200, 0.08),
        "Art": (300, 0.22), "Appliances": (4800, 0.16),
    },
}
SEGMENTS = {"Consumer": 0.52, "Corporate": 0.30, "Home Office": 0.18}
SHIP_MODES = {"Standard Class": 0.60, "Second Class": 0.20, "First Class": 0.15, "Same Day": 0.05}

N_ORDERS = 5000


def main():
    cities = list(CITIES)
    cw = np.array([CITIES[c][2] for c in cities], float)
    subcats = [(cat, sc) for cat, d in PRODUCTS.items() for sc in d]
    cat_share = {"Technology": 0.25, "Furniture": 0.20, "Office Supplies": 0.55}
    sp = np.array([cat_share[c] / len(PRODUCTS[c]) for c, _ in subcats])

    rows = []
    dates = pd.date_range("2023-01-01", "2025-12-31", freq="D")
    # seasonal demand: festive Oct-Nov and year-end peaks, growth year on year
    season = np.array([1.0 + 0.5 * (d.month in (10, 11)) + 0.25 * (d.month == 12)
                       + 0.15 * (d.year - 2023) for d in dates])
    season /= season.sum()

    for i in range(N_ORDERS):
        order_id = f"IN-{2023 + i % 3}-{100000 + i}"
        odate = dates[rng.choice(len(dates), p=season)]
        city = cities[rng.choice(len(cities), p=cw / cw.sum())]
        region, state, _, city_bias = CITIES[city]
        segment = rng.choice(list(SEGMENTS), p=list(SEGMENTS.values()))
        ship = rng.choice(list(SHIP_MODES), p=list(SHIP_MODES.values()))
        ship_days = {"Same Day": 0, "First Class": 2, "Second Class": 3, "Standard Class": 5}[ship]
        cust = f"CUST-{rng.integers(1000, 1800)}"

        for _ in range(rng.integers(1, 5)):           # 1-4 line items per order
            cat, sc = subcats[rng.choice(len(subcats), p=sp)]
            price, margin = PRODUCTS[cat][sc]
            qty = int(rng.integers(1, 6))
            discount = float(rng.choice([0, 0, 0, 0, 0.05, 0.1, 0.15, 0.2, 0.3]))
            unit = price * rng.uniform(0.8, 1.2)
            sales = round(unit * qty * (1 - discount), 2)
            m = margin + 0.07 + city_bias - discount * 0.8 + rng.normal(0, 0.05)
            profit = round(sales * m, 2)
            rows.append({
                "Order ID": order_id, "Order Date": odate.date(),
                "Ship Date": (odate + pd.Timedelta(days=ship_days)).date(),
                "Ship Mode": ship, "Customer ID": cust, "Segment": segment,
                "City": city, "State": state, "Region": region,
                "Category": cat, "Sub-Category": sc,
                "Sales": sales, "Quantity": qty, "Discount": discount, "Profit": profit,
            })

    df = pd.DataFrame(rows).sort_values(["Order Date", "Order ID"]).reset_index(drop=True)
    df.insert(0, "Row ID", range(1, len(df) + 1))
    (ROOT / "data").mkdir(exist_ok=True)
    df.to_csv(ROOT / "data" / "sales_data.csv", index=False)
    print(f"Generated {len(df):,} order lines across {df['Order ID'].nunique():,} orders "
          f"-> data/sales_data.csv")


if __name__ == "__main__":
    main()
