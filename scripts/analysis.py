"""
Exploratory analysis of the sales data: KPIs, breakdowns by region / category /
segment / city, charts and a findings report. These numbers are what the Power BI
DAX measures must reproduce (useful for validating the dashboard).

Output: output/findings.md, output/charts/*.png, output/dashboard_preview.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
CHARTS = OUT / "charts"

BLUE, ORANGE, GREEN, RED, GREY = "#2f6db5", "#e8833a", "#3a9a5b", "#c94a4a", "#8a8f98"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titleweight": "bold"})


def cr(x):  # INR crore / lakh formatting
    return f"₹{x/1e7:.2f} Cr" if abs(x) >= 1e7 else f"₹{x/1e5:.1f} L"


def breakdown(df, col):
    g = df.groupby(col).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"),
                            Orders=("Order ID", "nunique"), Quantity=("Quantity", "sum"))
    g["AOV"] = g["Sales"] / g["Orders"]
    g["Profit Margin %"] = 100 * g["Profit"] / g["Sales"]
    g["Profit Share %"] = 100 * g["Profit"] / g["Profit"].sum()
    g["Sales Share %"] = 100 * g["Sales"] / g["Sales"].sum()
    return g.sort_values("Profit", ascending=False)


def barh(ax, s, title, color=BLUE, fmt=cr):
    s = s.sort_values()
    colors = [RED if v < 0 else color for v in s]
    ax.barh(s.index, s.values, color=colors)
    ax.set_title(title, loc="left")
    for i, v in enumerate(s.values):
        ax.text(v, i, " " + fmt(v), va="center", fontsize=8)
    ax.xaxis.set_visible(False)


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "data/sales_data.csv", parse_dates=["Order Date", "Ship Date"])
    df["Year"] = df["Order Date"].dt.year

    total_sales, total_profit = df["Sales"].sum(), df["Profit"].sum()
    orders = df["Order ID"].nunique()
    aov = total_sales / orders
    margin = 100 * total_profit / total_sales

    region, cat, seg = breakdown(df, "Region"), breakdown(df, "Category"), breakdown(df, "Segment")
    city, sub = breakdown(df, "City"), breakdown(df, "Sub-Category")
    yearly = breakdown(df, "Year").sort_index()
    monthly = df.set_index("Order Date").resample("MS")[["Sales", "Profit"]].sum()

    # ---------- individual charts
    for name, data, title in [("profit_by_region", region["Profit"], "Profit by Region"),
                              ("profit_by_category", cat["Profit"], "Profit by Category"),
                              ("profit_by_city", city["Profit"], "Profit by City"),
                              ("profit_by_subcategory", sub["Profit"], "Profit by Sub-Category"),
                              ("sales_by_segment", seg["Sales"], "Sales by Segment")]:
        fig, ax = plt.subplots(figsize=(7, max(2.5, 0.35 * len(data))))
        barh(ax, data, title)
        fig.tight_layout(); fig.savefig(CHARTS / f"{name}.png", dpi=130); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.plot(monthly.index, monthly["Sales"] / 1e5, color=BLUE, label="Sales (₹ L)")
    ax.plot(monthly.index, monthly["Profit"] / 1e5, color=ORANGE, label="Profit (₹ L)")
    ax.set_title("Monthly Sales & Profit Trend", loc="left"); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(CHARTS / "monthly_trend.png", dpi=130); plt.close(fig)

    # ---------- dashboard-style preview (mirrors the Power BI layout)
    fig = plt.figure(figsize=(16, 9), facecolor="#f4f6f9")
    gs = fig.add_gridspec(3, 4, height_ratios=[0.55, 1.4, 1.4], hspace=0.45, wspace=0.6, left=0.07, right=0.95, top=0.88, bottom=0.07)
    fig.suptitle("Sales Performance Dashboard  |  FY2023 – FY2025", x=0.04, ha="left",
                 fontsize=18, fontweight="bold", color="#1f2937")
    kpis = [("Total Sales", cr(total_sales)), ("Total Profit", cr(total_profit)),
            ("Avg Order Value", f"₹{aov:,.0f}"), ("Profit Margin", f"{margin:.1f}%")]
    for i, (k, v) in enumerate(kpis):
        ax = fig.add_subplot(gs[0, i]); ax.axis("off")
        ax.add_patch(plt.Rectangle((0, 0), 1, 1, color="white", transform=ax.transAxes))
        ax.text(0.06, 0.62, k, fontsize=11, color=GREY, transform=ax.transAxes)
        ax.text(0.06, 0.18, v, fontsize=20, fontweight="bold", color=BLUE, transform=ax.transAxes)
    ax = fig.add_subplot(gs[1, :2]); barh(ax, region["Profit"], "Profit by Region")
    ax = fig.add_subplot(gs[1, 2]); barh(ax, cat["Profit"], "Profit by Category", GREEN)
    ax = fig.add_subplot(gs[1, 3])
    ax.pie(seg["Sales"], labels=seg.index, autopct="%1.0f%%", colors=[BLUE, ORANGE, GREEN],
           wedgeprops={"width": 0.45}); ax.set_title("Sales by Segment", loc="left")
    ax = fig.add_subplot(gs[2, :2])
    ax.plot(monthly.index, monthly["Sales"] / 1e5, color=BLUE, label="Sales")
    ax.plot(monthly.index, monthly["Profit"] / 1e5, color=ORANGE, label="Profit")
    ax.set_title("Monthly Trend (₹ Lakh)", loc="left"); ax.legend(frameon=False)
    ax = fig.add_subplot(gs[2, 2:]); barh(ax, city["Profit"].head(8), "Top 8 Cities by Profit", ORANGE)
    fig.savefig(OUT / "dashboard_preview.png", dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)

    # ---------- findings report
    def table(g, cols=("Sales", "Profit", "AOV", "Profit Margin %", "Profit Share %")):
        lines = ["| " + g.index.name + " | " + " | ".join(cols) + " |",
                 "|" + "---|" * (len(cols) + 1)]
        for idx, r in g.iterrows():
            vals = [cr(r[c]) if c in ("Sales", "Profit") else
                    (f"₹{r[c]:,.0f}" if c == "AOV" else f"{r[c]:.1f}%") for c in cols]
            lines.append(f"| {idx} | " + " | ".join(vals) + " |")
        return "\n".join(lines)

    best_r, worst_r = region.index[0], region.index[-1]
    best_c, worst_c = cat.index[0], cat.index[-1]
    loss_subs = sub[sub["Profit"] < 0].index.tolist()
    top_city = city.index[0]
    disc = df.assign(band=pd.cut(df["Discount"], [-0.01, 0, 0.1, 0.2, 1],
                                 labels=["0%", "1-10%", "11-20%", ">20%"]))
    disc = disc.groupby("band", observed=True)[["Profit", "Sales"]].sum()
    disc = 100 * disc["Profit"] / disc["Sales"]
    growth = 100 * (yearly["Sales"].iloc[-1] / yearly["Sales"].iloc[0] - 1)

    report = f"""# Sales Performance – Key Findings

## Headline KPIs (Jan 2023 – Dec 2025)
| KPI | Value |
|---|---|
| Total Sales | {cr(total_sales)} |
| Total Profit | {cr(total_profit)} |
| Orders | {orders:,} |
| Average Order Value (AOV) | ₹{aov:,.0f} |
| Profit Margin | {margin:.1f}% |
| Sales growth {yearly.index[0]} → {yearly.index[-1]} | {growth:+.1f}% |

## Insights
1. **{best_r}** is the most profitable region ({region.loc[best_r, 'Profit Share %']:.1f}% of profit);
   **{worst_r}** is the weakest ({region.loc[worst_r, 'Profit Share %']:.1f}% of profit,
   {region.loc[worst_r, 'Profit Margin %']:.1f}% margin).
2. **{top_city}** is the single most profitable city, delivering
   **{city.loc[top_city, 'Profit Share %']:.1f}% of total profit**.
3. **{best_c}** leads profit ({cat.loc[best_c, 'Profit Share %']:.1f}%); **{worst_c}** has the lowest
   margin ({cat.loc[worst_c, 'Profit Margin %']:.1f}%).
4. Loss-making sub-categories: **{', '.join(loss_subs) if loss_subs else 'none'}** — review pricing and discounting.
5. Discounts erode margin: {', '.join(f'{b} discount → {m:.1f}% margin' for b, m in disc.items())}.

## By Region
{table(region)}

## By Category
{table(cat)}

## By Segment
{table(seg)}

## By City
{table(city)}

## By Year
{table(yearly)}
"""
    (OUT / "findings.md").write_text(report, encoding="utf-8")
    print(report[:900])


if __name__ == "__main__":
    main()
