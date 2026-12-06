from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import re

import openpyxl
import xlsxwriter


SOURCE = Path("inputs/raw_data.csv")
OUT = Path("outputs")
TARGET_TOTAL = Decimal("7439.41")
TARGET_COUNT = 25
HEADERS = ["ID", "Description", "Amount", "Date", "Category", "Notes"]
RULES = {
    "Office Supplies": ["supplies", "staples", "snacks", "materials"],
    "Travel & Transport": ["travel", "taxi", "parking", "shipping"],
    "Technology": ["software", "web hosting", "domain", "hardware", "equipment"],
    "Professional Services": ["legal", "cleaning", "insurance", "consultation"],
    "Facilities": ["rent", "utilities", "repair"],
    "Marketing & Sales": ["marketing", "advertising", "client", "gift"],
    "Team & HR": ["team", "catering", "conference", "professional development"],
    "Finance & Admin": ["bank", "phone", "fees"],
}
# Resolve overlaps by the expense's purpose, not an incidental word.
PURPOSE = {
    "equipment repair": ("Facilities", "The expense is a repair, not an equipment purchase."),
    "marketing materials": ("Marketing & Sales", "The materials are for marketing."),
    "parking fees": ("Travel & Transport", "The charge is for parking, not a bank or administrative fee."),
}


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%b %d %Y", "%B %d %Y",
                "%b. %d %Y", "%m/%d/%y", "%m/%d/%Y", "%d-%b-%Y",
                "%m-%d-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            pass
    raise ValueError(f"Unrecognized date: {text!r}")


def parse_amount(text):
    text = text.strip()
    match = re.fullmatch(
        r"(?:[$₹£€]\s*)?(-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?)",
        text
    )
    if not match:
        raise ValueError(f"Unrecognized amount: {text!r}")
    return Decimal(match.group(1).replace(",", ""))


def classify(description, notes):
    def matches(text):
        return [category for category, words in RULES.items()
                if any(re.search(r"\b" + re.escape(word) + r"\b", text, re.I)
                       for word in words)]

    candidates = matches(description) or matches(notes)
    if len(candidates) == 1:
        return candidates[0], ""
    choice, reason = PURPOSE.get(description.lower(), ("", ""))
    if choice in candidates:
        return choice, ("Review category: " + " and ".join(candidates) +
                        f" both match. Used {choice}. {reason}")
    return "Needs review", "No unique category: " + (", ".join(candidates) or "no keyword match.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with SOURCE.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"entry_id", "description", "amount", "date_raw", "notes"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV is missing required columns.")
        source = list(reader)

    rows = []
    for raw in source:
        description, notes = raw["description"].strip(), raw["notes"].strip()
        category, comment = classify(description, notes)
        rows.append((int(raw["entry_id"]), description, parse_amount(raw["amount"]),
                     parse_date(raw["date_raw"]), category, notes, comment))
    n = len(rows)
    assert n == len(source) == TARGET_COUNT
    assert len({r[0] for r in rows}) == n
    total = sum((r[2] for r in rows), Decimal(0))
    variance = total - TARGET_TOTAL
    counts = Counter(r[4] for r in rows)

    summaries = {
        2: ("Total Amount", "=SUM(C:C)", total),
        3: ("Record Count", "=COUNT(A:A)", n),
    }
    for rr, category, label in (
        (5, "Office Supplies", "Office Supplies Total"),
        (6, "Travel & Transport", "Travel Total"),
        (7, "Technology", "Technology Total"),
    ):
        subtotal = sum((r[2] for r in rows if r[4] == category), Decimal(0))
        summaries[rr] = (label, f'=SUMIF(E:E,"{category}",C:C)', subtotal)

    path = OUT / "Expense Register.xlsx"
    amount_format = '#,##0.00;[Red](#,##0.00);0.00'
    with xlsxwriter.Workbook(str(path)) as book:
        ws = book.add_worksheet("Expense Register")
        ws.hide_gridlines(2)
        ws.freeze_panes(1, 0)
        for col, width in enumerate((8, 31, 16, 16, 25, 28, 24, 17)):
            ws.set_column(col, col, width)
        header = book.add_format({"bold": True, "font_color": "white",
                                  "bg_color": "#204458", "valign": "vcenter"})
        label_fmt = book.add_format({"bg_color": "#E3F0EE", "font_color": "#164E48"})
        money_fmt = book.add_format({"num_format": amount_format, "bold": True})
        int_fmt = book.add_format({"num_format": "0", "bold": True})
        warning = book.add_format({"bg_color": "#FFF1CA", "font_color": "#764B00",
                                   "text_wrap": True, "valign": "vcenter"})
        styles = []
        for fill in ("#FFFFFF", "#F2F6F8"):
            base = {"bg_color": fill, "font_color": "#18313F", "valign": "vcenter"}
            styles.append([book.add_format({**base, "num_format": fmt})
                           for fmt in ("General", amount_format, "yyyy-mm-dd")])
        review_style = book.add_format({"bg_color": "#FFF1CA", "font_color": "#764B00"})

        ws.write_row("A1", HEADERS + ["Summary", "Value"], header)
        ws.set_row(0, 25)
        for i, (key, desc, amount, date, category, note, comment) in enumerate(rows, 1):
            normal, money, day = styles[(i - 1) % 2]
            ws.set_row(i, 21)
            ws.write_number(i, 0, key, normal)
            ws.write_string(i, 1, desc, normal)
            ws.write_number(i, 2, float(amount), money)
            ws.write_datetime(i, 3, date, day)
            ws.write_string(i, 4, category, review_style if comment else normal)
            ws.write_string(i, 5, note, normal)
            if comment:
                ws.write_comment(i, 4, comment, {"author": "Data review", "width": 320})
        ws.autofilter(0, 0, n, 5)
        ws.data_validation(1, 4, n, 4, {"validate": "list", "source": list(RULES)})
        for rr, (label, formula, result) in summaries.items():
            ws.write_string(f"G{rr}", label, label_fmt)
            ws.write_formula(f"H{rr}", formula, int_fmt if rr == 3 else money_fmt,
                             float(result))
        ws.write_comment("H3", "COUNT already excludes the text header. Subtracting one would omit a record.")
        if variance:
            message = (f"Source amounts total {total:,.2f}; the brief states "
                       f"{TARGET_TOTAL:,.2f}. Difference (source minus brief): "
                       f"{variance:+,.2f}. Source amounts retained; please reconcile.")
            ws.write_comment("H2", message)
            ws.write_string("G9", "Reconciliation", header)
            ws.write_string("H9", "Review needed", warning)
            ws.merge_range("G10:H12", message, warning)
        ws.set_landscape()
        ws.fit_to_pages(1, 1)
        ws.print_area(0, 0, max(n, 11), 7)

    # Read back both stored cells and the numeric formula caches provided for viewers.
    check = openpyxl.load_workbook(path)
    cached = openpyxl.load_workbook(path, data_only=True)
    try:
        sheet = check.active
        assert check.sheetnames == ["Expense Register"]
        assert [c.value for c in sheet[1][:6]] == HEADERS
        readback = list(sheet.iter_rows(min_row=2, max_col=6, values_only=True))
        assert len(readback) == len(source)
        for rr, (stored, expected) in enumerate(zip(readback, rows), 2):
            key, desc, amount, date, cat, note = stored
            assert (key, desc, Decimal(str(amount)), date, cat, note or "") == expected[:6]
            assert sheet[f"D{rr}"].number_format == "yyyy-mm-dd"
            assert bool(sheet[f"E{rr}"].comment) == bool(expected[6])
        assert all(r[4] in RULES for r in readback)
        assert sum(Decimal(str(r[2])) for r in readback) == total
        for rr, (_, formula, result) in summaries.items():
            assert sheet[f"H{rr}"].value == formula
            assert Decimal(str(cached.active[f"H{rr}"].value)) == result
    finally:
        check.close()
        cached.close()

    notes_path = OUT / "NOTES.md"
    review_lines = [f"- ID {r[0]} — {r[6]}" for r in rows if r[6]]
    notes_path.write_text(
        "# Expense register\n\n"
        f"Delivered `{path.name}`: one populated worksheet with {n} records. "
        "No live Google Sheet or template file was available offline; the worksheet "
        "uses the specified column order and formula locations. Upload the workbook "
        "to Google Drive and open it with Google Sheets. Save as a Google Sheet "
        "if a native copy is needed.\n\n"
        "## Checks and assumptions\n\n"
        f"- Source sum: {total:,.2f}. Brief target: {TARGET_TOTAL:,.2f}. "
        f"Difference (source minus target): {variance:+,.2f}. "
        + ("Please reconcile the target; no source amounts were changed.\n" if variance
           else "Totals agree.\n")
        + f"- H3 uses `=COUNT(A:A)` to count {n} numeric IDs. The requested "
        "`-1` would undercount because the text header is already excluded.\n"
        "- Dates are real date cells displayed as YYYY-MM-DD. Numeric month-first "
        "dates follow the US-style examples in the source. Amounts are numeric "
        "with two decimal places; no currency unit was specified for the expenses.\n"
        "- Category matching uses description keywords first and notes as fallback. "
        "Amber category cells contain review comments on overlapping rules.\n"
        "- All data rows were checked after writing, along with date formatting, "
        "formula text and cached totals. Summary formulas include all records, "
        "even when the table is filtered.\n\n"
        "## Category decisions to review\n\n" + ("\n".join(review_lines) or "None.")
        + "\n\n## Category volumes\n\n"
        + "\n".join(f"- {cat}: {counts[cat]}" for cat in RULES) + "\n",
        encoding="utf-8"
    )
    assert path.is_file() and notes_path.is_file()
    print(f"Delivered {path.name} and NOTES.md | {n} records | total {total:,.2f} | "
          f"difference from brief {variance:+,.2f}")


if __name__ == "__main__":
    main()
