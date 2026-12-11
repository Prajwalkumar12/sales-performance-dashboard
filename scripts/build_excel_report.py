"""
Build an Excel version of the dashboard with live formulas (SUMIFS, COUNTIFS,
XLOOKUP-style lookups via INDEX-MATCH) and native Excel charts.

Output: excel/Sales_Performance_Report.xlsx
"""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
HEADER = PatternFill("solid", fgColor="2F6DB5")
KPI_FILL = PatternFill("solid", fgColor="EAF1FB")
WHITE_BOLD = Font(bold=True, color="FFFFFF")
THIN = Border(bottom=Side(style="thin", color="D0D5DD"))
INR = '"₹"#,##0'
PCT = "0.0%"


def style_header(ws, row, c1, c2):
    for c in range(c1, c2 + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill, cell.font = HEADER, WHITE_BOLD
        cell.alignment = Alignment(horizontal="center")


def main():
    df = pd.read_csv(ROOT / "data/sales_data.csv", parse_dates=["Order Date", "Ship Date"])
    # 1 on the first line of each order -> lets Excel count orders with a fast SUM
    df["New Order"] = (~df["Order ID"].duplicated()).astype(int)
    wb = Workbook()

    # ---------------- Data sheet as an Excel Table
    data = wb.active
    data.title = "Data"
    data.append(list(df.columns))
    for row in df.itertuples(index=False):
        data.append(list(row))
    n = len(df) + 1
    data.add_table(Table(displayName="Sales", ref=f"A1:{get_column_letter(df.shape[1])}{n}",
                         tableStyleInfo=TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)))
    for i, col in enumerate(df.columns, 1):
        data.column_dimensions[get_column_letter(i)].width = max(11, len(col) + 2)
    data.freeze_panes = "A2"
    for col in ("C", "D"):
        for r in range(2, n + 1):
            data[f"{col}{r}"].number_format = "yyyy-mm-dd"

    # ---------------- Dashboard sheet with formulas
    ws = wb.create_sheet("Dashboard", 0)
    ws.sheet_view.showGridLines = False
    ws["B2"] = "Sales Performance Dashboard"
    ws["B2"].font = Font(size=18, bold=True, color="1F2937")
    ws["B3"] = "All figures calculated live from the Data sheet with structured-reference formulas"
    ws["B3"].font = Font(italic=True, color="8A8F98")

    kpis = [
        ("Total Sales", "=SUM(Sales[Sales])", INR),
        ("Total Profit", "=SUM(Sales[Profit])", INR),
        ("Orders", "=SUM(Sales[New Order])", "#,##0"),
        ("Avg Order Value", "=C6/E6", INR),
        ("Profit Margin", "=D6/C6", PCT),
    ]
    # KPI cards in row 5 (label) / 6 (value), columns C..G
    for i, (label, formula, fmt) in enumerate(kpis):
        col = 3 + i
        l, v = ws.cell(row=5, column=col, value=label), ws.cell(row=6, column=col, value=formula)
        l.font, l.fill = Font(color="5B6472"), KPI_FILL
        v.font, v.fill, v.number_format = Font(size=14, bold=True, color="2F6DB5"), KPI_FILL, fmt

    def summary_block(top_row, dim, values, title):
        ws.cell(row=top_row, column=2, value=title).font = Font(size=12, bold=True)
        hdr = [dim, "Sales", "Profit", "Profit Margin", "Profit Share"]
        for j, h in enumerate(hdr):
            ws.cell(row=top_row + 1, column=2 + j, value=h)
        style_header(ws, top_row + 1, 2, 6)
        for k, v in enumerate(values):
            r = top_row + 2 + k
            ws.cell(row=r, column=2, value=v)
            ws.cell(row=r, column=3, value=f'=SUMIFS(Sales[Sales],Sales[{dim}],B{r})').number_format = INR
            ws.cell(row=r, column=4, value=f'=SUMIFS(Sales[Profit],Sales[{dim}],B{r})').number_format = INR
            ws.cell(row=r, column=5, value=f"=D{r}/C{r}").number_format = PCT
            ws.cell(row=r, column=6, value=f"=D{r}/$D$6").number_format = PCT
            for c in range(2, 7):
                ws.cell(row=r, column=c).border = THIN
        return top_row + 2, top_row + 1 + len(values)

    order = lambda col: df.groupby(col)["Profit"].sum().sort_values(ascending=False).index.tolist()
    blocks = {}
    row = 9
    for dim, title in [("Region", "Profit by Region"), ("Category", "Profit by Category"),
                       ("Segment", "Sales by Segment"), ("City", "Profit by City")]:
        vals = order(dim)
        blocks[dim] = summary_block(row, dim, vals, title)
        row = blocks[dim][1] + 3

    # Best / worst lookups with INDEX-MATCH
    r0, r1 = blocks["Region"]
    ws["H9"] = "Quick answers"; ws["H9"].font = Font(size=12, bold=True)
    ws["H10"], ws["I10"] = "Most profitable region", f"=INDEX(B{r0}:B{r1},MATCH(MAX(D{r0}:D{r1}),D{r0}:D{r1},0))"
    ws["H11"], ws["I11"] = "Least profitable region", f"=INDEX(B{r0}:B{r1},MATCH(MIN(D{r0}:D{r1}),D{r0}:D{r1},0))"
    c0, c1 = blocks["City"]
    ws["H12"], ws["I12"] = "Top city", f"=INDEX(B{c0}:B{c1},MATCH(MAX(D{c0}:D{c1}),D{c0}:D{c1},0))"
    ws["H13"], ws["I13"] = "Top city profit share", f"=INDEX(F{c0}:F{c1},MATCH(MAX(D{c0}:D{c1}),D{c0}:D{c1},0))"
    ws["I13"].number_format = PCT
    for r in range(10, 14):
        ws[f"I{r}"].font = Font(bold=True, color="2F6DB5")

    for col, w in {"A": 2, "B": 18, "C": 19, "D": 19, "E": 16, "F": 16, "G": 16, "H": 24, "I": 16}.items():
        ws.column_dimensions[col].width = w

    # ---------------- Charts
    def bar(dim, anchor, title, col=4):
        a, b = blocks[dim]
        ch = BarChart(); ch.type = "bar"; ch.title = title; ch.legend = None
        ch.add_data(Reference(ws, min_col=col, min_row=a - 1, max_row=b), titles_from_data=True)
        ch.set_categories(Reference(ws, min_col=2, min_row=a, max_row=b))
        ch.y_axis.numFmt = '#,##0'; ch.height, ch.width = 7, 13
        ch.x_axis.scaling.orientation = "maxMin"
        ws.add_chart(ch, anchor)

    bar("Region", "K5", "Profit by Region")
    bar("Category", "K20", "Profit by Category")
    bar("City", "K35", "Profit by City")
    a, b = blocks["Segment"]
    pie = PieChart(); pie.title = "Sales by Segment"
    pie.add_data(Reference(ws, min_col=3, min_row=a - 1, max_row=b), titles_from_data=True)
    pie.set_categories(Reference(ws, min_col=2, min_row=a, max_row=b))
    pie.height, pie.width = 7, 10
    ws.add_chart(pie, "S5")

    # ---------------- Monthly trend sheet
    tr = wb.create_sheet("Monthly Trend", 1)
    d = pd.to_datetime(df["Order Date"])
    months = sorted(d.dt.to_period("M").unique())
    tr.append(["Month", "Sales", "Profit"]); style_header(tr, 1, 1, 3)
    for i, m in enumerate(months, start=2):
        start = m.start_time.date()
        tr.cell(row=i, column=1, value=start).number_format = "mmm-yy"
        tr.cell(row=i, column=2, value=f'=SUMIFS(Sales[Sales],Sales[Order Date],">="&A{i},Sales[Order Date],"<="&EOMONTH(A{i},0))')
        tr.cell(row=i, column=3, value=f'=SUMIFS(Sales[Profit],Sales[Order Date],">="&A{i},Sales[Order Date],"<="&EOMONTH(A{i},0))')
        tr.cell(row=i, column=2).number_format = tr.cell(row=i, column=3).number_format = INR
    tr.column_dimensions["A"].width = 12
    tr.column_dimensions["B"].width = tr.column_dimensions["C"].width = 16
    lc = LineChart(); lc.title = "Monthly Sales & Profit"; lc.height, lc.width = 9, 22
    lc.add_data(Reference(tr, min_col=2, max_col=3, min_row=1, max_row=len(months) + 1), titles_from_data=True)
    lc.set_categories(Reference(tr, min_col=1, min_row=2, max_row=len(months) + 1))
    tr.add_chart(lc, "E2")

    out = ROOT / "excel" / "Sales_Performance_Report.xlsx"
    out.parent.mkdir(exist_ok=True)
    wb.save(out)
    print(f"Excel report -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
