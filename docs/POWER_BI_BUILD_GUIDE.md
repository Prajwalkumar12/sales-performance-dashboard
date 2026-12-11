# Power BI Build Guide

Step-by-step instructions to build `Sales_Performance_Dashboard.pbix` from
`data/sales_data.csv`. Takes about 30–45 minutes in Power BI Desktop (free).

## 1. Load & clean data (Power Query)
1. **Home → Get data → Text/CSV** → `data/sales_data.csv` → **Transform Data**.
2. Rename the query to `Sales`.
3. Set data types:
   - `Order Date`, `Ship Date` → Date
   - `Sales`, `Profit` → Fixed decimal number
   - `Quantity` → Whole number, `Discount` → Percentage
4. Add column **Ship Days** = `Duration.Days([Ship Date] - [Order Date])`
   (Add Column → Custom Column).
5. Remove the `Row ID` column if not needed → **Close & Apply**.

## 2. Model
1. **Modeling → New table** → paste the `Date` table from `dax/measures.dax`.
2. Select the `Date` table → **Mark as date table** → column `Date`.
3. Model view: drag `Date[Date]` → `Sales[Order Date]` (one-to-many, single direction).
4. Sort `Date[Month]` by `Date[Month No]`.

## 3. Measures
Create a blank table called `_Measures` (Enter data → OK) and add every measure
from `dax/measures.dax` via **Modeling → New measure**. Format:
- `Total Sales`, `Total Profit`, `AOV` → Currency, ₹, 0 decimals
- `Profit Margin %`, `Profit Share %`, `Sales YoY %` → Percentage, 1 decimal

## 4. Report page layout (16:9)

```
┌──────────────────────────────────────────────────────────────────────┐
│ Sales Performance Dashboard           [Year] [Region] [Segment] [Cat]│ ← slicers
├──────────────┬──────────────┬──────────────┬──────────────┬──────────┤
│ Total Sales  │ Total Profit │     AOV      │ Profit Margin│ Orders   │ ← KPI cards
├──────────────┴──────────────┼──────────────┴──────┬───────┴──────────┤
│ Profit by Region (bar)      │ Profit by Category  │ Sales by Segment │
│  drill: Region→State→City   │  drill: Cat→Sub-Cat │   (donut)        │
├─────────────────────────────┴─────────────────────┼──────────────────┤
│ Monthly Sales & Profit (line, Date hierarchy)     │ City table:      │
│                                                   │ City, Sales,     │
│                                                   │ Profit, Margin,  │
│                                                   │ Rank (cond. fmt) │
└───────────────────────────────────────────────────┴──────────────────┘
```

| Visual | Fields |
|---|---|
| Card × 5 | `Total Sales`, `Total Profit`, `AOV`, `Profit Margin %`, `Total Orders` |
| Clustered bar | Y: `Region` → `State` → `City` (hierarchy), X: `Total Profit` — enable **drill down** |
| Clustered bar | Y: `Category` → `Sub-Category`, X: `Total Profit`; bar colour → *fx* → Field value → `Profit Color` |
| Donut | Legend: `Segment`, Values: `Total Sales` |
| Line chart | X: `Date[Year-Month]`, Y: `Total Sales`, `Total Profit` |
| Table | `City`, `Total Sales`, `Total Profit`, `Profit Margin %`, `Profit Share %`, `City Profit Rank` (data bars on profit) |
| Slicers | `Date[Year]` (tile), `Region`, `Segment`, `Category` (dropdown) |

## 5. Validate
With no slicers selected the cards should match `output/findings.md`:
Total Sales ≈ ₹23.77 Cr, Total Profit ≈ ₹2.63 Cr, AOV ≈ ₹47,548, Margin ≈ 11.0%,
Delhi ≈ 21.1% of profit.

## 6. Save & publish
- Save as `Sales_Performance_Dashboard.pbix` in the repo root and commit it.
- Export a screenshot to `output/powerbi_dashboard.png` for the README.
- Optional: **File → Publish → Publish to web** and add the link to the README.
