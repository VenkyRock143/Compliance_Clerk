from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from pathlib import Path
from datetime import datetime

OUTPUT_PATH = Path("data/output/compliance_report.xlsx")

ECHALLAN_HEADERS = [
    "File Name", "Challan Number", "Vehicle Number",
    "Violation Date", "Amount", "Offence Description", "Payment Status"
]

NA_HEADERS = [
    "File Name", "Survey Number", "Land Area",
    "Owner Name", "Order Date", "Authority Details"
]

HEADER_FILL = PatternFill("solid", start_color="1F4E79")
HEADER_FONT = Font(bold=True, color="FFFFFF", name="Arial", size=11)


def _style_header_row(sheet):
    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")


def init_report():
    """Create a fresh Excel workbook with headers."""
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()

    ws1 = wb.active
    ws1.title = "eChallan"
    ws1.append(ECHALLAN_HEADERS)
    _style_header_row(ws1)

    ws2 = wb.create_sheet("NA_Permission")
    ws2.append(NA_HEADERS)
    _style_header_row(ws2)

    wb.save(OUTPUT_PATH)


def append_record(file_name: str, doc_type: str, data: dict):
    """Add one extracted record as a new row in the correct sheet."""
    # Load existing workbook (so we accumulate rows across multiple PDFs)
    wb = load_workbook(OUTPUT_PATH)

    if doc_type == "echallan":
        ws = wb["eChallan"]
        row = [
            file_name,
            data.get("challan_number"),
            data.get("vehicle_number"),
            data.get("violation_date"),
            data.get("amount"),
            data.get("offence_description"),
            data.get("payment_status"),
        ]
    else:
        ws = wb["NA_Permission"]
        row = [
            file_name,
            data.get("survey_number"),
            data.get("land_area"),
            data.get("owner_name"),
            data.get("order_date"),
            data.get("authority_details"),
        ]

    ws.append(row)

    # Auto-fit column widths
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    wb.save(OUTPUT_PATH)