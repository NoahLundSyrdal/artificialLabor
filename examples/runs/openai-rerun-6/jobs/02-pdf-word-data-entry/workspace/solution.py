from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from copy import copy
import re

import pdfplumber
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

INPUT = Path("inputs")
OUTPUT = Path("outputs")
ID, DATE, BRANCH, SUPPLIER, DESC, CAT, AMOUNT, MODE, REM = (
    "Voucher ID", "Expense Date", "Branch", "Supplier", "Description",
    "Category", "Amount (INR)", "Payment Mode", "Remarks"
)
FIELDS = (ID, DATE, BRANCH, SUPPLIER, DESC, CAT, AMOUNT, MODE, REM)


def clean(value):
    return " ".join(str(value or "").split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


labels = {f.casefold(): f for f in FIELDS}
pattern = re.compile(
    r"^(" + "|".join(re.escape(f) for f in FIELDS) +
    r")(?=$|[\s:])\s*:?\s*(.*)$", re.I
)


class Reader:
    def __init__(self, path):
        self.path = path
        self.records = []
        self.current = {}
        self.last = None

    def finish(self):
        if self.current:
            missing = set(FIELDS) - self.current.keys()
            require(not missing, f"{self.path}: {self.current.get(ID)} missing {missing}")
            self.records.append(self.current)
            self.current = {}
        self.last = None

    def field(self, key, value):
        if key == ID:
            self.finish()
        require(key == ID or ID in self.current, f"{self.path}: field before voucher ID")
        require(key not in self.current, f"{self.path}: repeated field {key}")
        self.current[key] = clean(value)
        self.last = key

    def line(self, text):
        s = clean(text)
        if not s:
            return
        if re.match(r"^(?:Branch expenses\s*\||Accounts desk\s*/|Packet\s+\S+\s*[|/])", s, re.I):
            self.last = None
            return
        m = pattern.match(s)
        if m:
            self.field(labels[m[1].casefold()], m[2])
        elif self.last:
            self.current[self.last] = clean(self.current[self.last] + " " + s)
        elif self.current:
            raise ValueError(f"{self.path}: unexpected text: {s}")

    def read(self):
        if self.path.suffix.lower() == ".pdf":
            with pdfplumber.open(self.path) as pdf:
                for i, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    require(clean(text), f"{self.path} page {i}: no extractable text")
                    for line in text.splitlines():
                        self.line(line)
        else:
            doc = Document(self.path)
            for element in doc.element.body.iterchildren():
                if element.tag == qn("w:p"):
                    for line in Paragraph(element, doc).text.splitlines():
                        self.line(line)
                elif element.tag == qn("w:tbl"):
                    for row in Table(element, doc).rows:
                        cells = [clean(c.text) for c in row.cells]
                        require(len(cells) == 2, f"{self.path}: expected label/value table")
                        key = labels.get(cells[0].rstrip(": ").casefold())
                        require(key, f"{self.path}: unknown field {cells[0]}")
                        self.field(key, cells[1])
        self.finish()
        require(self.records, f"{self.path}: no vouchers read")
        return self.records


def date_value(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d %b %Y", "%d %B %Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    raise ValueError(f"Unrecognized expense date: {s}")


def money(s):
    s = re.sub(r"^(?:INR|Rs\.?|₹)\s*", "", s, flags=re.I)
    require(re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?", s),
            f"Invalid INR amount: {s}")
    return Decimal(s.replace(",", ""))


def main():
    OUTPUT.mkdir(exist_ok=True)
    paths = sorted(p for p in INPUT.iterdir() if p.is_file() and not p.name.startswith("~$"))
    templates = [p for p in paths if p.suffix.lower() == ".xlsx"]
    require(len(templates) == 1, "Expected one Excel template per batch")
    template = templates[0]
    wb = load_workbook(template)
    matches = []
    for ws in wb:
        for row in ws.iter_rows():
            columns = {labels[clean(c.value).casefold()]: c.column for c in row
                       if clean(c.value).casefold() in labels}
            if set(columns) == set(FIELDS):
                require(len([c for c in row if clean(c.value)]) == len(columns),
                        "Unexpected extra or duplicate template column")
                matches.append((ws, row[0].row, columns))
                break
    require(len(matches) == 1, "Expected one matching expense register")
    ws, header, columns = matches[0]
    require(not any(c.value is not None for row in ws.iter_rows(min_row=header + 1)
                    for c in row), "Expected a blank register below the headers")

    raw = []
    counts = {}
    for p in paths:
        if p.suffix.lower() in (".pdf", ".docx"):
            records = Reader(p).read()
            raw.extend(records)
            counts[p.name] = len(records)
    require(raw, "No source vouchers found")

    # Reconcile case-only variants; never fuzzy-match names or voucher IDs.
    variants = defaultdict(Counter)
    for r in raw:
        for f in (BRANCH, SUPPLIER, CAT, MODE):
            variants[f, r[f].casefold()][r[f]] += 1
    changes = Counter()
    unique = {}
    duplicates = []
    for r in raw:
        for f in FIELDS:
            require(r[f] or f == REM, f"{r[ID]}: empty {f}")
        for f in (BRANCH, SUPPLIER, CAT, MODE):
            old = r[f]
            choices = variants[f, old.casefold()]
            v = max(choices, key=lambda x: (x.istitle(), choices[x], x))
            if f == CAT and v.casefold() == "stationrey":
                v = "Stationery"
            if f == MODE and v.casefold() == "bank transfer":
                v = "Bank Transfer"
            if old != v:
                changes[f, old, v] += 1
            r[f] = v
        r[DATE] = date_value(r[DATE])
        r[AMOUNT] = money(r[AMOUNT])
        r[REM] = r[REM] or None
        if r[ID] in unique:
            require(unique[r[ID]] == r, f"Conflicting entries for {r[ID]}")
            duplicates.append(r[ID])
        else:
            unique[r[ID]] = r
    records = sorted(unique.values(), key=lambda r: (r[DATE], r[ID]))
    assert len(records) == sum(counts.values()) - len(duplicates)

    for n, r in enumerate(records, header + 1):
        for f, col in columns.items():
            c = ws.cell(n, col)
            if not c.has_style and n > header + 1:
                c._style = copy(ws.cell(header + 1, col)._style)
            c.value = r[f]
            if isinstance(r[f], str):
                c.data_type = "s"
            if f == DATE:
                c.number_format = "dd mmm yyyy"
            elif f == AMOUNT:
                c.number_format = '#,##0.00'
    end = header + len(records)
    for f, col in columns.items():
        key = get_column_letter(col)
        width = max([len(f)] + [len(str(r[f] or "")) for r in records]) + 2
        ws.column_dimensions[key].width = max(ws.column_dimensions[key].width or 0,
                                               min(width, 65))
    ws.auto_filter.ref = (f"{get_column_letter(min(columns.values()))}{header}:"
                          f"{get_column_letter(max(columns.values()))}{end}")
    if not ws.freeze_panes:
        ws.freeze_panes = f"A{header + 1}"

    dest = OUTPUT / (template.stem + "_Completed.xlsx")
    temp = OUTPUT / ".register.tmp.xlsx"
    try:
        wb.save(temp)
        check = load_workbook(temp)
        sheet = check[ws.title]
        written = [sheet.cell(i, columns[ID]).value for i in range(header + 1, sheet.max_row + 1)
                   if sheet.cell(i, columns[ID]).value is not None]
        assert written == [r[ID] for r in records]
        for i, r in enumerate(records, header + 1):
            for f, col in columns.items():
                val = sheet.cell(i, col).value
                if f == AMOUNT:
                    val = Decimal(str(val))
                assert val == r[f], (r[ID], f, val, r[f])
        check.close()
        temp.replace(dest)
    finally:
        if temp.exists():
            temp.unlink()

    notes = [
        "# Expense register delivery", "",
        f"Open `{dest.name}`, sheet **{ws.title}**. Filter by the template headers "
        "or sum the numeric INR column. Dates are Excel dates; empty remarks are blank.", "",
        "## Reconciliation", "",
        *[f"- `{name}`: {n} source entries" for name, n in counts.items()],
        f"- Matching repeat entries removed: {len(duplicates)}"
        + (f" ({', '.join(duplicates)})" if duplicates else ""),
        f"- Delivered: {len(records)} distinct vouchers, totalling "
        f"INR {sum(r[AMOUNT] for r in records):,.2f}.", "",
        "Slash dates are day/month/year. Rows are ordered by expense date, then voucher ID. "
        "Only matching normalized records with the same ID are consolidated. "
        "All written field values were checked after reopening the workbook.", "",
        "## Text consistency changes", "",
        *([f"- {f}: `{old}` → `{new}` ({n} source entries)"
           for (f, old, new), n in sorted(changes.items())] or ["- None."]), "",
        "For the next batch, replace the files in `inputs/` with a blank template and "
        "text PDFs or Word addenda using the same labelled voucher structure, then rerun the script."
    ]
    note_path = OUTPUT / "NOTES.md"
    note_path.write_text("\n".join(notes) + "\n", encoding="utf-8")
    assert dest.is_file() and note_path.stat().st_size > 0
    print(f"Delivered {len(records)} vouchers; {len(duplicates)} repeat(s) removed. See {dest}.")


if __name__ == "__main__":
    main()
