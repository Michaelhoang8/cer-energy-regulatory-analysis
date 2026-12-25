"""Build the Excel workbook. Needs openpyxl. python scripts/build_workbook.py

Counts are live formulas over the leak list, so changing a yellow cell or a row changes the answer.
"""

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
INK, GREEN, SKY, PINK = "17324A", "48A84C", "A9E1FF", "D0227A"
WHO = [("staff", "Someone working there"), ("alarm", "An alarm in the control room"), ("outsider", "A neighbour or other outsider"), ("patrol", "A patrol or inspection"), ("blank", "The file doesn’t say")]
WHERE = {"pipe": "Along the pipe", "station": "Station", "plant": "Processing plant", "storage": "Storage", "other": "Not given"}
KIND = {"gas": "Gas", "liquid": "Liquid", "other": "Anything else"}


def head(ws, row, names):
    for i, name in enumerate(names, 1):
        c = ws.cell(row, i, name)
        c.font, c.fill = Font(name="Arial", bold=True, color="FFFFFF"), PatternFill("solid", fgColor=INK)
        c.alignment = Alignment(wrap_text=True, vertical="center")


def title(ws, text, note):
    ws["A1"], ws["A2"] = text, note
    ws["A1"].font, ws["A2"].font = Font(name="Arial", size=22, bold=True, color=INK), Font(name="Arial", size=11, color="40566A")
    ws.row_dimensions[1].height = 34
    ws.sheet_view.showGridLines = False


def tidy(chart, w, h):
    chart.width, chart.height, chart.roundedCorners = w, h, False
    for part in (chart.title, chart.x_axis.title, chart.y_axis.title, chart.legend):
        if part is not None:
            part.overlay = False
    chart.x_axis.delete = chart.y_axis.delete = False


def main():
    leaks = json.loads((ROOT / "leaks/leaks.json").read_text(encoding="utf-8"))
    data = json.loads((ROOT / "reports/dashboard_data.json").read_text(encoding="utf-8"))
    wb = Workbook()
    ws, rows, flow, sums, todo = wb.active, wb.create_sheet("Leaks"), wb.create_sheet("How full"), wb.create_sheet("Flow 2025"), wb.create_sheet("To check")
    ws.title = "Who noticed"
    yellow = PatternFill("solid", fgColor="FFF2A8")
    box = Border(*[Side(style="thin", color="8DA2AF")] * 4)

    # The list everything counts from.
    names = ["Report", "Year", "Date", "Near", "Province", "Company", "What leaked", "Kind", "Cubic metres", "Noticed by", "Where", "Burst", "Hours before noticed", "Cause"]
    head(rows, 1, names)
    say = dict(WHO)
    for r in leaks:
        rows.append([r["id"], int(r["date"][:4]), r["date"], r["near"], r["prov"], r["by"], r["what"], KIND[r["kind"]], r["m3"], say[r["found"]], WHERE[r["at"]], "Yes" if r["burst"] else "No", r["hours"], r["cause"]])
    last = len(leaks) + 1
    table = Table(displayName="LeakList", ref=f"A1:N{last}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    rows.add_table(table)
    rows.freeze_panes = "B2"
    for col, width in zip("ABCDEFGHIJKLMN", (13, 7, 12, 22, 18, 34, 24, 14, 15, 30, 17, 8, 14, 40)):
        rows.column_dimensions[col].width = width
    for row in rows.iter_rows(min_row=2, max_row=last):
        for c in row:
            c.font = Font(name="Arial", size=10)
        row[8].number_format = "#,##0.####"

    title(ws, "Who noticed the leak?", "Change the yellow cells to count a different set of leaks. Counts come from the Leaks sheet.")
    for i, (label, value, options) in enumerate([("From year", 2015, None), ("To year", 2026, None), ("Where", "All", ["All", *WHERE.values()]), ("Kind", "All", ["All", *KIND.values()]), ("At least this many cubic metres", 0, None)], 4):
        ws.cell(i, 1, label).font = Font(name="Arial", bold=True)
        c = ws.cell(i, 2, value)
        c.fill, c.border, c.font, c.alignment = yellow, box, Font(name="Arial", color="0000FF"), Alignment(horizontal="right")
        dv = DataValidation(type="list", formula1='"' + ",".join(options) + '"', allow_blank=False) if options else DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=False)
        ws.add_data_validation(dv)
        dv.add(c)
    ws["C8"] = "0 also counts leaks with no amount given."
    ws["C8"].font = Font(name="Arial", size=10, italic=True, color="40566A")
    head(ws, 10, ["Noticed by", "Leaks", "Out of every 100"])
    col = lambda letter: f"Leaks!${letter}$2:${letter}${last}"  # noqa: E731
    pick = f'{col("B")},">="&$B$4,{col("B")},"<="&$B$5,{col("K")},IF($B$6="All","*",$B$6),{col("H")},IF($B$7="All","*",$B$7)'
    for i, (_, name) in enumerate(WHO, 11):
        ws.cell(i, 1, name)
        who = f'{col("J")},$A{i}'
        ws.cell(i, 2, f'=IF($B$8>0,COUNTIFS({who},{pick},{col("I")},">="&$B$8),COUNTIFS({who},{pick}))')
        if i < 15:
            ws.cell(i, 3, f'=IF(SUM($B$11:$B$14)=0,"",100*B{i}/SUM($B$11:$B$14))').number_format = "0.0"
    ws["A16"], ws["B16"] = "All of them", "=SUM(B11:B15)"
    ws["A17"] = "Shares leave out the leaks where the file doesn’t say who noticed."
    head(ws, 20, ["Year", "Leaks", "Someone said who noticed", "Caught by an alarm", "Alarms, out of 100"])
    for i, year in enumerate(range(2015, 2027), 21):
        ws.cell(i, 1, year)
        ws.cell(i, 2, f'=COUNTIFS({col("B")},$A{i})')
        ws.cell(i, 3, f'=B{i}-COUNTIFS({col("B")},$A{i},{col("J")},$A$15)')
        ws.cell(i, 4, f'=COUNTIFS({col("B")},$A{i},{col("J")},$A$12)')
        ws.cell(i, 5, f'=IF(C{i}=0,"",100*D{i}/C{i})').number_format = "0.0"
    ws["A33"] = "2026 stops in October. Years before 2015 are left out because the old reports almost never name an alarm."
    chart = BarChart()
    chart.type, chart.legend, chart.title, chart.gapWidth = "bar", None, "Who noticed", 45
    chart.add_data(Reference(ws, min_col=2, min_row=11, max_row=15))
    chart.set_categories(Reference(ws, min_col=1, min_row=11, max_row=15))
    chart.series[0].graphicalProperties.solidFill = GREEN
    chart.x_axis.scaling.orientation = "maxMin"
    tidy(chart, 19, 8)
    ws.add_chart(chart, "G3")
    line = LineChart()
    line.title, line.legend = "Leaks caught by an alarm, out of 100", None
    line.add_data(Reference(ws, min_col=5, min_row=21, max_row=32))
    line.set_categories(Reference(ws, min_col=1, min_row=21, max_row=32))
    line.series[0].graphicalProperties.line.solidFill = PINK
    line.series[0].graphicalProperties.line.width = 32000
    line.series[0].smooth = False
    tidy(line, 19, 9)
    ws.add_chart(line, "G20")
    for letter, width in zip("ABCDE", (36, 13, 17, 14, 14)):
        ws.column_dimensions[letter].width = width
    ws.row_dimensions[20].height = 34

    # Gas flow for any place on any pipe, 2025.
    points = {p["PointId"]: p["PointLabel"].replace(" · ", ", ") for p in data["points"]}
    year = [r for r in data["flow"] if r["Year"] == 2025]
    places = sorted({points[r["PointId"]] for r in year})
    head(sums, 1, ["Place", "Month", "Gas moved, total", "Room in the pipe, total", "Days with both numbers"])
    for r in sorted(year, key=lambda r: (points[r["PointId"]], r["Month"])):
        sums.append([points[r["PointId"]], r["Month"], r["ThroughputSum"], r["CapacitySum"], r["PairedDays"]])
    end = len(year) + 1
    for i, place in enumerate(places, 2):
        sums.cell(i, 8, place)
    sums["H1"] = "Every place"
    sums.column_dimensions["A"].width = sums.column_dimensions["H"].width = 62
    for letter in "BCDE":
        sums.column_dimensions[letter].width = 19
    title(flow, "How full are the pipes?", "Pick a place in the yellow cell. Figures are thousands of cubic metres a day, for 2025.")
    flow["A4"], flow["B4"] = "Place", points[data["meta"]["default_point"]]
    flow["A4"].font, flow["B4"].font, flow["B4"].fill, flow["B4"].border = Font(name="Arial", bold=True), Font(name="Arial", color="0000FF"), yellow, box
    flow.merge_cells("B4:F4")
    dv = DataValidation(type="list", formula1=f"'Flow 2025'!$H$2:$H${len(places) + 1}", allow_blank=False)
    flow.add_data_validation(dv)
    dv.add("B4")
    head(flow, 6, ["Month", "Days counted", "Gas moved a day", "Room in the pipe", "How full"])
    part = lambda letter: f"'Flow 2025'!${letter}$2:${letter}${end}"  # noqa: E731
    for i in range(12):
        n = 7 + i
        flow.cell(n, 1, f"2025-{i + 1:02d}")
        for c, letter in ((2, "E"),):
            flow.cell(n, c, f'=SUMIFS({part(letter)},{part("A")},$B$4,{part("B")},$A{n})')
        flow.cell(n, 3, f'=IF($B{n}=0,"",SUMIFS({part("C")},{part("A")},$B$4,{part("B")},$A{n})/$B{n})').number_format = "#,##0"
        flow.cell(n, 4, f'=IF($B{n}=0,"",SUMIFS({part("D")},{part("A")},$B$4,{part("B")},$A{n})/$B{n})').number_format = "#,##0"
        flow.cell(n, 5, f'=IF(N(D{n})=0,"",C{n}/D{n})').number_format = "0.0%"
    flow["A19"], flow["B19"] = "Whole year", "=SUM(B7:B18)"
    flow["C19"] = f'=IF(B19=0,"",SUMIFS({part("C")},{part("A")},$B$4)/B19)'
    flow["D19"] = f'=IF(B19=0,"",SUMIFS({part("D")},{part("A")},$B$4)/B19)'
    flow["E19"] = '=IF(N(D19)=0,"",C19/D19)'
    for c, f in (("C19", "#,##0"), ("D19", "#,##0"), ("E19", "0.0%")):
        flow[c].number_format = f
    flow["A21"] = "Over 100% isn’t a rule broken. The room in the pipe is an estimate."
    flow["A22"] = "Don’t add places together. The same gas can pass several of them."
    line = LineChart()
    line.title = "Thousands of cubic metres a day"
    line.add_data(Reference(flow, min_col=3, max_col=4, min_row=6, max_row=18), titles_from_data=True)
    line.set_categories(Reference(flow, min_col=1, min_row=7, max_row=18))
    for s, colour in zip(line.series, (GREEN, PINK)):
        s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = colour, 30000, False
    line.legend.position = "b"
    tidy(line, 19, 10)
    flow.add_chart(line, "H4")
    for letter, width in zip("ABCDEF", (14, 14, 18, 18, 12, 14)):
        flow.column_dimensions[letter].width = width

    title(todo, "Problems to check in the source files", "Set a status as you go. The count at the top updates.")
    todo["A4"], todo["B4"] = "Still open", f'=COUNTIFS(C7:C{6 + len(data["quality"])},">0",D7:D{6 + len(data["quality"])},"Open")'
    todo["A4"].font = todo["B4"].font = Font(name="Arial", size=14, bold=True, color=PINK)
    head(todo, 6, ["What’s odd", "File", "Rows", "Status", "Notes", "What it means"])
    dv = DataValidation(type="list", formula1='"Open,Asked the source,Closed,Nothing to do"', allow_blank=False)
    todo.add_data_validation(dv)
    for i, q in enumerate(data["quality"], 7):
        for j, v in enumerate([q["Rule"], q["Dataset"], q["Rows"], "Open" if q["Rows"] else "Nothing to do", None, q["Meaning"]], 1):
            c = todo.cell(i, j, v)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if j in (4, 5):
                c.fill, c.border = yellow, box
        dv.add(todo.cell(i, 4))
    for letter, width in zip("ABCDEF", (42, 20, 10, 18, 30, 80)):
        todo.column_dimensions[letter].width = width
    todo.freeze_panes = "A7"

    for sheet in (ws, flow, sums, todo):
        for row in sheet.iter_rows():
            for c in row:
                if c.value is not None and c.font.name != "Arial":
                    c.font = Font(name="Arial", size=11)
    for sheet, cells in ((ws, "A16:C16"), (flow, "A19:E19")):
        for c in sheet[cells][0]:
            c.font, c.border = Font(name="Arial", bold=True), Border(top=Side(style="medium", color=GREEN))
    ws["A35"] = "Source: Canada Energy Regulator incident data and pipeline throughput. Open Government Licence – Canada."
    ws["A35"].font = Font(name="Arial", size=10, italic=True, color="40566A")
    for sheet in (ws, flow, todo):
        sheet.page_setup.orientation, sheet.page_setup.fitToHeight = "landscape", 0
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(ROOT / "excel/pipes-and-leaks.xlsx")


if __name__ == "__main__":
    main()
