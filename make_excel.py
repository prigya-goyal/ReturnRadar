"""Makes excel/ReturnRadar.xlsx from the exported totals. All results in it are Excel formulas."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

FOLDER = Path(__file__).parent
BANDS = ["under 10", "10 to 20", "20 to 30", "30 to 50", "50 and more"]
HEAD, INPUT = PatternFill("solid", fgColor="DCE9F9"), PatternFill("solid", fgColor="FFFF00")


def table(sheet, row, titles):
    for column, title in enumerate(titles, start=1):
        cell = sheet.cell(row, column, title)
        cell.font, cell.fill = Font(name="Arial", bold=True), HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def fill(sheet, row, values, formats):
    for column, (value, style) in enumerate(zip(values, formats), start=1):
        sheet.cell(row, column, value).number_format = style


def bar_chart(sheet, title, first, last, column, place):
    chart = BarChart()
    chart.type, chart.style, chart.title, chart.legend = "bar", 10, title, None
    chart.add_data(Reference(sheet, min_col=column, min_row=first, max_row=last))
    chart.set_categories(Reference(sheet, min_col=1, min_row=first, max_row=last))
    chart.series[0].graphicalProperties.solidFill = "257DE0"
    chart.series[0].invertIfNegative = False
    chart.y_axis.numFmt, chart.gapWidth = "#,##0", 40
    chart.x_axis.scaling.orientation, chart.x_axis.tickLblPos = "maxMin", "low"
    chart.x_axis.delete = chart.y_axis.delete = chart.roundedCorners = chart.title.overlay = False
    chart.height, chart.width = 9, 17
    sheet.add_chart(chart, place)


def main():
    data = pd.read_csv(FOLDER / "results" / "purchases.csv")
    types = sorted(data["product_type"].unique())
    # Sorted here because old Excel versions cannot sort with a formula.
    normal = data.groupby("product_type")[["purchases", "returns"]].transform("sum")
    extra = data["returns"] - data["purchases"] * normal["returns"] / normal["purchases"]
    brands = extra.groupby(data["brand"]).sum().sort_values(ascending=False).index.tolist()
    end = len(data) + 1

    book = Workbook()
    sheet = book.active
    sheet.title = "Brands"
    sheet["A1"] = "Which brand causes the most extra returns?"
    sheet["A2"] = "Extra returns = returns above the normal rate of the product types a brand sells."
    table(sheet, 4, ["Brand", "Purchases", "Returns", "Return rate", "Expected rate", "Extra returns"])
    for row, brand in enumerate(brands, start=5):
        fill(sheet, row, [
            brand, f"=SUMIFS(Data!$D$2:$D${end},Data!$A$2:$A${end},A{row})",
            f"=SUMIFS(Data!$E$2:$E${end},Data!$A$2:$A${end},A{row})", f"=C{row}/B{row}",
            f"=SUMIFS(Data!$F$2:$F${end},Data!$A$2:$A${end},A{row})/B{row}", f"=C{row}-B{row}*E{row}",
        ], ["General", "#,##0", "#,##0", "0.0%", "0.0%", "#,##0"])
    bar_chart(sheet, "Extra returns", 5, 4 + len(brands), 6, "H4")

    one = book.create_sheet("Inside a brand")
    one["A1"] = "Where do the extra returns of one brand come from?"
    one["A2"], one["B2"], one["C2"] = "Brand", brands[0], "Change the two yellow cells."
    one["A3"], one["B3"] = "Product type", "Type J"
    one["B2"].fill = one["B3"].fill = INPUT
    for cell, source in (("B2", f"Brands!$A$5:$A${4 + len(brands)}"), ("B3", f"Types!$A$2:$A${1 + len(types)}")):
        choice = DataValidation(type="list", formula1=f"={source}", allow_blank=False)
        one.add_data_validation(choice)
        choice.add(cell)
    table(one, 5, ["Product type", "Purchases", "Returns", "Return rate", "Normal rate", "Extra returns"])
    for row, name in enumerate(types, start=6):
        both = f"Data!$A$2:$A${end},$B$2,Data!$B$2:$B${end},A{row}"
        fill(one, row, [
            name, f"=SUMIFS(Data!$D$2:$D${end},{both})", f"=SUMIFS(Data!$E$2:$E${end},{both})",
            f'=IF(B{row}=0,"",C{row}/B{row})', f"=INDEX(Types!$D$2:$D${1 + len(types)},MATCH(A{row},Types!$A$2:$A${1 + len(types)},0))",
            f"=C{row}-B{row}*E{row}",
        ], ["General", "#,##0", "#,##0", "0.0%", "0.0%", "#,##0"])
    bar_chart(one, "Extra returns by product type", 6, 5 + len(types), 6, "H4")
    top = 8 + len(types)
    one.cell(top - 1, 1, "The chosen product type, compared with other brands at a similar price (pounds)")
    table(one, top, ["Price", "Purchases", "Returns", "This brand", "All other brands", "Avoidable returns"])
    for row, band in enumerate(BANDS, start=top + 1):
        same = f"Data!$B$2:$B${end},$B$3,Data!$C$2:$C${end},A{row}"
        mine = f"{same},Data!$A$2:$A${end},$B$2"
        fill(one, row, [
            band, f"=SUMIFS(Data!$D$2:$D${end},{mine})", f"=SUMIFS(Data!$E$2:$E${end},{mine})",
            f'=IF(B{row}=0,"",C{row}/B{row})',
            f'=IFERROR((SUMIFS(Data!$E$2:$E${end},{same})-C{row})/(SUMIFS(Data!$D$2:$D${end},{same})-B{row}),"")',
            f'=IFERROR(C{row}-B{row}*E{row},"")',
        ], ["General", "#,##0", "#,##0", "0.0%", "0.0%", "#,##0"])

    sheet = book.create_sheet("Types")
    table(sheet, 1, ["Product type", "Purchases", "Returns", "Normal return rate"])
    for row, name in enumerate(types, start=2):
        fill(sheet, row, [
            name, f"=SUMIFS(Data!$D$2:$D${end},Data!$B$2:$B${end},A{row})",
            f"=SUMIFS(Data!$E$2:$E${end},Data!$B$2:$B${end},A{row})", f"=C{row}/B{row}",
        ], ["General", "#,##0", "#,##0", "0.0%"])

    sheet = book.create_sheet("Data")
    table(sheet, 1, ["Brand", "Product type", "Price", "Purchases", "Returns", "Expected returns"])
    for row, item in enumerate(data.itertuples(index=False), start=2):
        rate = f"INDEX(Types!$D$2:$D${1 + len(types)},MATCH(B{row},Types!$A$2:$A${1 + len(types)},0))"
        fill(sheet, row, [*item, f"=D{row}*{rate}"], ["General", "General", "General", "#,##0", "#,##0", "#,##0"])
    sheet.auto_filter.ref = f"A1:F{end}"

    sheet = book.create_sheet("About")
    for line in (
        "Source: ASOS GraphReturns dataset, https://osf.io/c793h/, licence CC BY 4.0. Not connected to ASOS.",
        "The Data sheet holds totals calculated with SQL (export_results.py) from the purchases that have product details.",
        "The return rates are higher than the real ASOS rate, because of how the dataset was made. Use them to compare brands.",
        "The product type names and brand names were replaced with letters by ASOS.",
        "Extra and avoidable returns show where to look. They do not prove a cause.",
    ):
        sheet.append([line])

    for sheet in book:
        for cells in sheet.iter_rows():
            for cell in cells:
                if cell.value is not None and not cell.font.bold:
                    cell.font = Font(name="Arial")
        for letter in "ABCDEF":
            sheet.column_dimensions[letter].width = 17
        if sheet.title in ("Brands", "Inside a brand"):
            sheet["A1"].font = Font(name="Arial", bold=True, size=14)
            sheet.sheet_view.showGridLines = False
        else:
            sheet.freeze_panes = "A2" if sheet.title != "About" else None
    (FOLDER / "excel").mkdir(exist_ok=True)
    book.save(FOLDER / "excel" / "ReturnRadar.xlsx")
    print("Saved excel/ReturnRadar.xlsx")


if __name__ == "__main__":
    main()
