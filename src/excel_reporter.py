from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from pathlib import Path

OUTPUT_PATH = Path("data/output/compliance_report.xlsx")

ECHALLAN_HEADERS = [
    "S.No", "Challan Number", "Vehicle Number", "Owner Name",
    "Violation Date", "Violation Time", "Place of Violation",
    "Traffic PS", "Offence Description", "Violation Fine Amt",
    "Fine Amount", "User Charges", "Total Fine",
    "Total Amount", "Payment Status"
]

NA_HEADERS = [
    "Survey Number", "Land Area", "Owner Name",
    "Order Date", "Authority Details", "Order Reference", "Purpose"
]

HEADER_FILL = PatternFill("solid", start_color="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Arial", size=11)
ALT_FILL = PatternFill("solid", start_color="D9E1F2")

THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"),  bottom=Side(style="thin")
)

COL_WIDTHS_ECHALLAN = {
    "A": 6,  "B": 20, "C": 14, "D": 20, "E": 14,
    "F": 12, "G": 18, "H": 16, "I": 45, "J": 18,
    "K": 14, "L": 14, "M": 12, "N": 14, "O": 16,
}

COL_WIDTHS_NA = {
    "A": 20, "B": 16, "C": 22, "D": 14,
    "E": 28, "F": 18, "G": 24,
}


def _style_header_row(sheet):
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER


def _style_data_row(sheet, row_num: int):
    fill = ALT_FILL if row_num % 2 == 0 else None
    for cell in sheet[row_num]:
        if fill:
            cell.fill = fill
        cell.alignment = Alignment(
            horizontal="center", vertical="center", wrap_text=True
        )
        cell.border = THIN_BORDER


def init_report():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT_PATH.exists():
        return

    wb = Workbook()

    # eChallan sheet
    ws1 = wb.active
    ws1.title = "eChallan"
    ws1.append(ECHALLAN_HEADERS)
    _style_header_row(ws1)
    ws1.freeze_panes = "A2"
    ws1.row_dimensions[1].height = 30
    for col, width in COL_WIDTHS_ECHALLAN.items():
        ws1.column_dimensions[col].width = width

    # NA Permission sheet
    ws2 = wb.create_sheet("NA_Permission")
    ws2.append(NA_HEADERS)
    _style_header_row(ws2)
    ws2.freeze_panes = "A2"
    ws2.row_dimensions[1].height = 30
    for col, width in COL_WIDTHS_NA.items():
        ws2.column_dimensions[col].width = width

    wb.save(OUTPUT_PATH)


def append_record(file_name: str, doc_type: str, data: dict):
    wb = load_workbook(OUTPUT_PATH)

    if doc_type == "echallan":
        ws = wb["eChallan"]
        row = [
            data.get("sno"),
            data.get("challan_number"),
            data.get("vehicle_number"),
            data.get("owner_name"),
            data.get("violation_date"),
            data.get("violation_time"),
            data.get("place_of_violation"),
            data.get("traffic_ps"),
            data.get("offence_description"),
            data.get("violation_fine_amt"),
            data.get("fine_amount"),
            data.get("user_charges"),
            data.get("total_fine"),
            data.get("total_amount"),
            data.get("payment_status"),
        ]
    else:
        ws = wb["NA_Permission"]
        row = [
            data.get("survey_number"),
            data.get("land_area"),
            data.get("owner_name"),
            data.get("order_date"),
            data.get("authority_details"),
            data.get("order_reference"),
            data.get("purpose"),
        ]

    ws.append(row)
    _style_data_row(ws, ws.max_row)
    wb.save(OUTPUT_PATH)


def write_grand_total(doc_type: str):
    """Add grand total row after all records are written."""
    wb = load_workbook(OUTPUT_PATH)

    if doc_type == "echallan":
        ws = wb["eChallan"]

        # Remove any existing grand total row before recalculating
        for row in ws.iter_rows(min_row=2):
            if row[8].value == "Grand Total :":
                ws.delete_rows(row[0].row)
                break

        # Sum data rows only
        data_rows = [r for r in range(2, ws.max_row + 1)
                     if ws.cell(r, 9).value != "Grand Total :"]

        j_total = sum(int(ws.cell(r, 10).value or 0) for r in data_rows)
        l_total = sum(int(ws.cell(r, 12).value or 0) for r in data_rows)
        m_total = sum(int(ws.cell(r, 13).value or 0) for r in data_rows)
        n_total = sum(int(ws.cell(r, 14).value or 0) for r in data_rows)

        last_row = ws.max_row + 1
        ws.append([
            None, None, None, None, None, None, None, None,
            "Grand Total :",
            j_total,   # Violation Fine Amt
            None,      # Fine Amount — not in PDF grand total
            l_total,   # User Charges
            m_total,   # Total Fine
            n_total,   # Total Amount
            None,
        ])

        gt_fill = PatternFill("solid", start_color="1F4E79")
        red_font  = Font(bold=True, color="FF0000", name="Arial", size=11)
        gt_font   = Font(bold=True, color="FFFFFF", name="Arial", size=11)

        for cell in ws[last_row]:
            cell.fill = gt_fill
            cell.border = THIN_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.font = red_font if cell.column_letter == "I" else gt_font

    wb.save(OUTPUT_PATH)