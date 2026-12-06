from datetime import date, timedelta
from pathlib import Path
import random

from docx import Document
from docx.shared import Pt
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.dimensions import ColumnDimension
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


OUT = Path("./inputs")
HEADERS = (
    "Voucher ID", "Expense Date", "Branch", "Supplier", "Description",
    "Category", "Amount (INR)", "Payment Mode", "Remarks",
)
BRANCHES = ("Amber Arcade", "Reed Court", "Copper Square")
# Fictional suppliers and their usual expense details.
CATALOG = (
    ("Parchment Kite Supply", "A4 copier paper, 5-ream carton", "Stationery", 1245.50),
    ("Ochre Spool Works", "Replacement label rolls", "Packaging", 875.25),
    ("Pebble Dial Services", "Quarterly printer inspection", "Maintenance", 1650.00),
    ("Mint Lattice Press", "Visitor pass booklets", "Printing", 432.75),
    ("Tamarind Loop Dispatch", "Inter-branch document pouch", "Courier", 185.00),
    ("Indigo Crate Supply", "Archive box set", "Storage", 710.50),
)
MODES = ("Cash", "UPI", "Bank transfer")
NOTES = ("", "Receipt attached", "", "Approved by branch desk", "Shared office stock")


def build_records():
    rng = random.Random(52419)
    records = []
    for i in range(15):
        supplier, description, category, price = rng.choice(CATALOG)
        day = date(2026, 2, 2) + timedelta(days=i // 2)
        dates = (day.strftime("%d/%m/%Y"), f"{day.day} Feb 2026", day.isoformat())
        total = price * rng.choice((1, 1, 2, 3))
        amounts = (f"INR {total:,.2f}", f"{total:,.2f}", f"Rs. {total:.2f}")
        record = [
            f"BV-26-{317 + i:04d}", dates[i % 3], rng.choice(BRANCHES),
            supplier, description, category, amounts[i % 3], rng.choice(MODES),
            rng.choice(NOTES),
        ]
        if i == 4:
            record[2] = "copper square"
        if i == 7:
            record[5] = "Stationrey"
            record[3:5] = list(CATALOG[0][:2])
            record[6] = "1,245.50"
        if i == 12:
            record[7] = "Bank Transfer"
            record[8] = ""
        if len(record) != len(HEADERS):
            raise ValueError("Voucher fields do not match the template")
        records.append(dict(zip(HEADERS, record)))
    # A slip from the PDF packet was also pasted into the desk's Word addendum.
    return records[:9], [records[8].copy()] + records[9:]


def write_pdf(path, rows):
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle("Branch expenses - voucher packet 06A")
    width, height = A4
    for start in range(0, len(rows), 3):
        pdf.setFillColor(colors.HexColor("#244B57"))
        pdf.setFont("Helvetica-Bold", 17)
        pdf.drawString(40, height - 50, "Branch expenses | Voucher packet 06A")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(40, height - 70, "Accounts desk   /   February 2026   /   Counter slips")
        for j, row in enumerate(rows[start:start + 3]):
            top = height - 105 - j * 227
            pdf.setFillColor(colors.HexColor("#E4EFF0"))
            pdf.rect(40, top - 23, width - 80, 23, fill=1, stroke=0)
            pdf.setFillColor(colors.HexColor("#173640"))
            pdf.setFont("Helvetica-Bold", 11)
            pdf.drawString(50, top - 16, f"Voucher ID: {row['Voucher ID']}")
            for k, label in enumerate(HEADERS[1:]):
                y = top - 44 - k * 20
                pdf.setFont("Helvetica-Bold", 10)
                pdf.drawString(50, y, label)
                pdf.setFont("Helvetica", 11)
                pdf.drawString(173, y, row[label])
        pdf.setFont("Helvetica", 9)
        pdf.drawRightString(width - 40, 30, f"Packet 06A   |   Page {start // 3 + 1}")
        pdf.showPage()
    pdf.save()


def write_word(path, rows):
    doc = Document()
    doc.styles["Normal"].font.size = Pt(10)
    for i, row in enumerate(rows):
        if i % 2 == 0:
            if i:
                doc.add_page_break()
            doc.add_heading("Branch expenses | Desk addendum", level=1)
            doc.add_paragraph("Packet 06A   /   February 2026   /   Late-filed slips")
        doc.add_heading(f"Voucher ID: {row['Voucher ID']}", level=2)
        table = doc.add_table(rows=0, cols=2)
        table.style = "Light Shading Accent 1"
        for key in ("Branch", "Expense Date", "Supplier", "Category", "Description",
                    "Payment Mode", "Amount (INR)", "Remarks"):
            label, value = table.add_row().cells
            label.text = key
            value.text = row[key]
    doc.save(path)


def write_template(path):
    widths = (18, 17, 22, 29, 39, 19, 18, 19, 31)
    if len(widths) != len(HEADERS):
        raise ValueError("Template widths do not match header count")
    wb = Workbook()
    ws = wb.active
    ws.title = "Expense Register"
    ws.append(HEADERS)
    ws.freeze_panes = "C2"
    ws.row_dimensions[1].height = 27
    for i, (cell, width) in enumerate(zip(ws[1], widths), 1):
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="244B57")
        cell.alignment = Alignment(vertical="center")
        letter = get_column_letter(i)
        dim = ColumnDimension(ws, index=letter, width=width)
        if cell.value == "Expense Date":
            dim.number_format = "dd-mmm-yyyy"
        elif cell.value == "Amount (INR)":
            dim.number_format = "#,##0.00"
        ws.column_dimensions[letter] = dim
    wb.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pdf_rows, word_rows = build_records()
    pdf = OUT / "06A_Counter_Vouchers.pdf"
    word = OUT / "06A_Desk_Addendum.docx"
    template = OUT / "Branch_Expense_Entry_Template.xlsx"
    write_pdf(pdf, pdf_rows)
    write_word(word, word_rows)
    write_template(template)
    for path in (pdf, word, template):
        print(path)


if __name__ == "__main__":
    main()
