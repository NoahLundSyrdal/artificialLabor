from collections import Counter, defaultdict
from datetime import date, datetime, time
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
import re

import pdfplumber
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn
from openpyxl import load_workbook
from openpyxl.styles.numbers import is_date_format

INPUT = Path("./inputs")
OUTPUT = Path("./outputs")
FIELDS = ("Voucher ID", "Expense Date", "Branch", "Supplier", "Description",
          "Category", "Amount (INR)", "Payment Mode", "Remarks")
ID, DATE, AMOUNT = FIELDS[0], FIELDS[1], FIELDS[6]
CATEGORIES = {"Branch", "Category", "Payment Mode"}


def clean(value):
    return " ".join(str(value).split()) if value is not None else ""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(name, function):
    try:
        evidence = function()
        print(f"PASS: {name} - {clean(evidence)}")
    except Exception as exc:
        print(f"FAIL: {name} - {clean(str(exc) or type(exc).__name__)}")


def report(errors, success):
    if errors:
        raise ValueError(f"{len(errors)} issue(s): " + "; ".join(errors[:5]))
    return success


def files(folder, extensions):
    return sorted(p for p in folder.iterdir()
                  if p.is_file() and not p.name.startswith("~$")
                  and p.suffix.lower() in extensions)


@lru_cache(None)
def book(folder):
    paths = files(folder, {".xlsx"})
    require(len(paths) == 1, f"expected one .xlsx in {folder}, found {len(paths)}")
    return load_workbook(paths[0], data_only=False)


@lru_cache(None)
def layout():
    matches = []
    for sheet in book(INPUT).worksheets:
        for row in sheet.iter_rows():
            values = [cell.value for cell in row]
            if all(values.count(field) == 1 for field in FIELDS):
                matches.append((sheet.title, row[0].row,
                                {field: values.index(field) + 1 for field in FIELDS}))
    require(len(matches) == 1, f"found {len(matches)} template register headers")
    return matches[0]


def worksheet():
    return book(OUTPUT)[layout()[0]]


def artifact():
    book(OUTPUT)
    return f"opened {files(OUTPUT, {'.xlsx'})[0].name}"


def schema():
    template, output = book(INPUT), book(OUTPUT)
    require(template.sheetnames == output.sheetnames,
            f"sheets {output.sheetnames!r}, expected {template.sheetnames!r}")
    name, h, cols = layout()
    t, s = template[name], output[name]
    width = max(t.max_column, s.max_column)
    expected = [t.cell(h, i).value for i in range(1, width + 1)]
    actual = [s.cell(h, i).value for i in range(1, width + 1)]
    require(expected == actual, f"header {actual!r}, expected {expected!r}")
    extras = [c.coordinate for row in s.iter_rows(min_row=h + 1) for c in row
              if c.value is not None and c.column not in cols.values()
              and t[c.coordinate].value is None]
    require(not extras, f"data outside template columns at {extras[:5]}")
    return f"{name!r}, row {h}, template columns in exact order"


def pattern(field):
    return re.escape(field).replace(r"\ ", r"\s+")


label_re = re.compile(r"^\s*(" + "|".join(map(pattern, FIELDS)) +
                      r")(?=\s|:|$)\s*:?\s*(.*?)\s*$", re.I)
field_names = {f.casefold(): f for f in FIELDS}


def deserialize(path):
    # Feed the same state machine in reading order for both source formats.
    if path.suffix.lower() == ".pdf":
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text() or ""
                require(text.strip(), f"{path.name} page {i}: no extractable text")
                yield from text.splitlines()
    else:
        doc = Document(path)
        for element in doc.element.body.iterchildren():
            if element.tag == qn("w:p"):
                yield from Paragraph(element, doc).text.splitlines()
            elif element.tag == qn("w:tbl"):
                for row in Table(element, doc).rows:
                    cells = [clean(c.text) for c in row.cells]
                    require(len(cells) == 2, f"{path.name}: expected label/value table")
                    yield f"{cells[0].rstrip(':')}: {cells[1]}"


@lru_cache(None)
def source():
    paths = files(INPUT, {".docx", ".pdf"})
    require(paths, "no source documents")
    records, counts = {}, {}
    for path in paths:
        count = 0
        rec, last = {}, None

        def store():
            missing = set(FIELDS) - rec.keys()
            require(not missing, f"{path.name}, {rec.get(ID)}: missing {sorted(missing)}")
            empty = [f for f in FIELDS if f != "Remarks" and not rec[f]]
            require(not empty, f"{path.name}, {rec.get(ID)}: empty {empty}")
            key = rec[ID]
            require(key not in records, f"duplicate source ID {key} in {path.name}")
            records[key] = rec.copy()

        for line in deserialize(path):
            line = clean(line)
            if not line:
                continue
            m = label_re.match(line)
            if m:
                field = field_names[clean(m[1]).casefold()]
                if field == ID:
                    if rec:
                        store()
                    rec = {}
                    count += 1
                require(field == ID or ID in rec, f"{path.name}: {field} before ID")
                require(field not in rec, f"{path.name}: repeated {field} in {rec.get(ID)}")
                rec[field] = clean(m[2])
                last = field
            elif re.match(r"^(?:Branch expenses\s*\||Accounts desk\s*/|Packet\s+\S+\s*(?:\||/)|Page\s+\d+\s*$)",
                          line, re.I):
                continue
            elif last:
                rec[last] = clean(rec[last] + " " + line)
        if rec:
            store()
        require(count, f"no vouchers parsed from {path.name}")
        counts[path.name] = count
    return records, counts


@lru_cache(None)
def rows():
    s = worksheet()
    _, h, cols = layout()
    return [(i, {f: s.cell(i, col) for f, col in cols.items()})
            for i in range(h + 1, s.max_row + 1)
            if any(s.cell(i, col).value is not None for col in cols.values())]


def counts_check():
    records, counts = source()
    n = len(rows())
    require(n == len(records), f"{n} populated rows versus {len(records)} source vouchers")
    return f"{n} rows; source counts {counts}"


def coverage():
    expected = Counter(source()[0].keys())
    found = Counter(clean(r[ID].value) for _, r in rows())
    require(found == expected,
            f"missing {dict(expected - found)}, extra or duplicate {dict(found - expected)}")
    return f"{len(found)} unique source IDs represented once; matched by ID (no sort order specified)"


def source_date(value):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unrecognized source date {value!r}")


def source_amount(value):
    text = re.sub(r"^(?:INR|Rs\.?|₹)\s*", "", value, flags=re.I).replace(",", "")
    number = Decimal(text)
    require(number.is_finite(), f"invalid amount {value!r}")
    return number


def amount(cell):
    require(cell.data_type == "n" and type(cell.value) in (int, float, Decimal),
            f"{cell.coordinate} must be numeric, got {cell.value!r}")
    return Decimal(str(cell.value))


def trace(field):
    records = source()[0]
    errors = []
    for i, row in rows():
        key = clean(row[ID].value)
        cell = row[field]
        try:
            expected = records[key][field]
            actual = cell.value
            if field == DATE:
                expected = source_date(expected)
                require(isinstance(actual, date), f"not an Excel date: {actual!r}")
                if isinstance(actual, datetime):
                    require(actual.time() == time.min, f"unexpected time {actual.time()}")
                    actual = actual.date()
            elif field == AMOUNT:
                actual, expected = amount(cell), source_amount(expected)
            else:
                require(actual is None or isinstance(actual, str), "not text")
                actual = "" if actual is None else actual
                if field in CATEGORIES:
                    actual, expected = actual.casefold(), expected.casefold()
            require(actual == expected, f"{cell.value!r} versus source {records[key][field]!r}")
        except Exception as exc:
            errors.append(f"row {i} ({key}): {exc}")
    require(rows(), "empty register")
    return report(errors, f"{len(rows())} cells compared with corresponding source field")


def total():
    expected = sum(source_amount(rec[AMOUNT]) for rec in source()[0].values())
    actual = sum(amount(r[AMOUNT]) for _, r in rows())
    require(expected == actual, f"workbook INR {actual}, source INR {expected}")
    return f"source and workbook both INR {actual:,.2f}"


def consistency():
    spellings = defaultdict(set)
    errors = []
    for i, r in rows():
        for f in CATEGORIES | {"Supplier"}:
            v = r[f].value
            if not isinstance(v, str) or not v or v != clean(v):
                errors.append(f"row {i} {f}: invalid or untrimmed text {v!r}")
            else:
                spellings[f, v.casefold()].add(v)
    errors.extend(f"{f}: {sorted(variants)}" for (f, _), variants in spellings.items()
                  if len(variants) > 1)
    require(rows(), "empty register")
    return report(errors, "repeated branch, supplier, category and payment labels are consistent")


def formats():
    s = worksheet()
    name, h, cols = layout()
    t = book(INPUT)[name]
    errors = []
    for f in (DATE, AMOUNT):
        formats_seen = set()
        for i, row in rows():
            c = row[f]
            fmt = c.number_format
            formats_seen.add(fmt)
            prescribed = t.cell(i, cols[f]).number_format
            if prescribed == "General":
                prescribed = t.cell(h + 1, cols[f]).number_format
            if prescribed != "General" and prescribed != fmt:
                errors.append(f"{s.title}!{c.coordinate}: {fmt!r} versus template {prescribed!r}")
            if f == DATE and not is_date_format(fmt):
                errors.append(f"{c.coordinate}: no date format")
            if f == AMOUNT and (is_date_format(fmt) or fmt == "@" or "%" in fmt):
                errors.append(f"{c.coordinate}: inappropriate INR format {fmt!r}")
        if len(formats_seen) != 1:
            errors.append(f"{f} column formats: {sorted(formats_seen)!r}")
    return report(errors, "uniform Excel date and INR number formats; template formats retained")


def formulas():
    errors = []
    t, o = book(INPUT), book(OUTPUT)
    required = 0
    for sheet in t.worksheets:
        for row in sheet.iter_rows():
            for c in row:
                if c.data_type == "f":
                    required += 1
                    if o[sheet.title][c.coordinate].value != c.value:
                        errors.append(f"changed template formula {sheet.title}!{c.coordinate}")
    for _, row in rows():
        for c in row.values():
            if c.data_type in ("e", "f"):
                errors.append(f"{c.coordinate}: error/formula instead of entered value")
    return report(errors, f"{required} template formulas required; no formulas/errors in entered data")


if __name__ == "__main__":
    check("Completed Excel workbook", artifact)
    check("Template sheets and column placement", schema)
    check("Source-to-register row count", counts_check)
    check("Voucher coverage and uniqueness", coverage)
    for field in FIELDS:
        check(f"Source fidelity: {field}", lambda f=field: trace(f))
    check("Batch expense total", total)
    check("Categorical text consistency", consistency)
    check("Analysis-ready cell formatting", formats)
    check("Formula integrity", formulas)
    # Deadline and communication are process obligations, not workbook properties.
    # No agreed timestamp or correspondence is supplied for an automated audit.
