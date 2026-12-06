from pathlib import Path
from functools import lru_cache
from datetime import date, datetime, time
from decimal import Decimal
import csv
import re

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries

INPUTS, OUTPUTS = Path("./inputs"), Path("./outputs")
HEADERS = ("ID", "Description", "Amount", "Date", "Category", "Notes")
RULES = {
    "Office Supplies": ("supplies", "staples", "snacks", "materials"),
    "Travel & Transport": ("travel", "taxi", "parking", "shipping"),
    "Technology": ("software", "web hosting", "domain", "hardware", "equipment"),
    "Professional Services": ("legal", "cleaning", "insurance", "consultation"),
    "Facilities": ("rent", "utilities", "repair"),
    "Marketing & Sales": ("marketing", "advertising", "client", "gift"),
    "Team & HR": ("team", "catering", "conference", "professional development"),
    "Finance & Admin": ("bank", "phone", "fees"),
}
SUMMARY = {
    2: ("Total Amount", "=SUM(C:C)", None),
    3: ("Record Count", "=COUNT(A:A)-1", None),
    5: ("Office Supplies Total", '=SUMIF(E:E,"Office Supplies",C:C)', "Office Supplies"),
    6: ("Travel Total", '=SUMIF(E:E,"Travel & Transport",C:C)', "Travel & Transport"),
    7: ("Technology Total", '=SUMIF(E:E,"Technology",C:C)', "Technology"),
}
TARGET = Decimal("7439.41")


def check(name, fn):
    try:
        ok, evidence = fn()
        status = "PASS" if ok else "FAIL"
    except Exception as exc:
        status, evidence = "FAIL", f"{type(exc).__name__}: {exc}"
    print(f"{status}: {name} - {' '.join(str(evidence).split())}")


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


@lru_cache(None)
def source():
    with (INPUTS / "raw_data.csv").open(encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    result = {int(r["entry_id"]): r for r in records}
    ensure(len(result) == len(records), "duplicate IDs in CSV")
    return result


@lru_cache(None)
def path():
    files = sorted(p for p in OUTPUTS.rglob("*") if p.is_file()
                   and p.suffix.lower() == ".xlsx" and not p.name.startswith("~$"))
    ensure(len(files) == 1, f"found {len(files)} .xlsx workbooks: {[p.name for p in files]}")
    return files[0]


@lru_cache(None)
def book(cached=False):
    return load_workbook(path(), data_only=cached)


@lru_cache(None)
def sheet():
    wb = book()
    candidates = [s for s in wb.worksheets if s["A1"].value == "ID"]
    if len(candidates) == 1:
        return candidates[0]
    ensure(len(wb.worksheets) == 1, f"cannot identify a unique register among {wb.sheetnames}")
    return wb.worksheets[0]


@lru_cache(None)
def rows():
    return [r for r in range(2, sheet().max_row + 1)
            if any(sheet().cell(r, c).value is not None for c in range(1, 7))]


def numeric(x):
    return type(x) in (float, int, Decimal)


def money(x):
    ensure(numeric(x), f"not a numeric amount: {x!r}")
    return Decimal(str(x))


def source_date(s):
    for fmt in ("%b %d %Y", "%Y-%m-%d", "%m/%d/%y", "%B %d %Y", "%Y/%m/%d",
                "%d-%b-%Y", "%m/%d/%Y", "%b. %d %Y", "%m-%d-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unparsed CSV date: {s!r}")


def categories(record):
    def matches(text):
        return {cat for cat, keys in RULES.items()
                if any(re.search(r"\b" + re.escape(k) + r"\b", text, re.I) for k in keys)}
    return matches(record["description"]) or matches(record["notes"])


def compare_records(test):
    bad, seen = [], set()
    for r in rows():
        i = sheet().cell(r, 1).value
        if type(i) is not int or i not in source() or i in seen:
            bad.append(f"row {r}: invalid, duplicate or unknown ID {i!r}")
            continue
        seen.add(i)
        try:
            problem = test(r, source()[i])
            if problem:
                bad.append(f"ID {i}: {problem}")
        except Exception as exc:
            bad.append(f"ID {i}: {exc}")
    missing = sorted(source().keys() - seen)
    if missing:
        bad.append(f"missing IDs {missing}")
    return not bad, "; ".join(bad) if bad else f"verified {len(seen)} source IDs"


def text_field(r, rec, col, key):
    actual = sheet().cell(r, col).value
    if actual != rec[key]:
        return f"{actual!r} instead of {rec[key]!r}"


def amount_field(r, rec):
    actual = sheet().cell(r, 3).value
    if money(actual) != Decimal(rec["amount"]):
        return f"{actual!r} instead of {rec['amount']}"


def date_field(r, rec):
    cell = sheet().cell(r, 4)
    val = cell.value
    if isinstance(val, datetime) and val.time() == time.min:
        val = val.date()
    if type(val) is not date or val != source_date(rec["date_raw"]):
        return f"{val!r} does not represent {rec['date_raw']!r}"
    fmt = re.sub(r'\[\$-[^\]]+\]|["\\]', "", cell.number_format.lower())
    if fmt != "yyyy-mm-dd":
        return f"{cell.coordinate} uses {cell.number_format!r}"


def category_field(r, rec):
    opts = categories(rec)
    actual = sheet().cell(r, 5).value
    if actual not in opts:
        return f"{actual!r} not supported by keywords {sorted(opts)}"


def comment_field(r, rec):
    opts = categories(rec)
    if len(opts) != 1 and not any(
        cell.comment and cell.comment.text.strip() for cell in sheet()[r][:6]
    ):
        return f"category candidates {sorted(opts)}; no row comment"


def amount_formats():
    formats = {sheet().cell(r, 3).number_format for r in rows()}
    ok = len(formats) == 1 and all(
        re.search(r"[0#],?[0#]*\.00(?![0#%])", fmt.split(";")[0])
        and "%" not in fmt for fmt in formats)
    return ok, f"Amount display formats: {sorted(formats)}"


def formula_key(s):
    # Ignore case, absolute references and whitespace outside string literals.
    pieces = re.split(r'("(?:[^"]|"")*")', str(s))
    return "".join(p if n % 2 else re.sub(r"[\s$]", "", p).upper()
                   for n, p in enumerate(pieces))


def formula_check(n):
    actual = sheet()[f"H{n}"].value
    expected = SUMMARY[n][1]
    return formula_key(actual) == formula_key(expected), f"H{n}={actual!r}; specified {expected!r}"


def colvals(ref):
    a, lo, b, hi = range_boundaries(ref)
    ensure(a == b and a is not None, f"not a column range: {ref}")
    return [sheet().cell(r, a).value
            for r in range(lo or 1, min(hi or sheet().max_row, sheet().max_row) + 1)]


def evaluate(n):
    addr = f"H{n}"
    cell = sheet()[addr]
    ensure(cell.data_type == "f", f"{addr} is not a formula")
    f = formula_key(cell.value)
    rng = r"([A-Z]+\d*:[A-Z]+\d*)"
    m = re.fullmatch(r"=(SUM|COUNT)\(" + rng + r"\)([+-]\d+)?", f)
    if m:
        vals = [money(v) for v in colvals(m[2]) if numeric(v)]
        result = (len(vals) if m[1] == "COUNT" else sum(vals)) + int(m[3] or 0)
    else:
        m = re.fullmatch(r'=SUMIF\(' + rng + r',"([^"]+)",' + rng + r'\)', f)
        ensure(m, f"cannot independently verify formula {cell.value!r}")
        keys, vals = colvals(m[1]), colvals(m[3])
        ensure(len(keys) == len(vals), "unaligned SUMIF ranges")
        result = sum(money(v) for k, v in zip(keys, vals)
                     if str(k).casefold() == m[2].casefold() and numeric(v))
    cached = book(True)[sheet().title][addr].value
    if cached is not None:
        ensure(numeric(cached) and abs(money(cached) - result) < Decimal("0.000001"),
               f"{addr} cache {cached!r} disagrees with evaluated result {result}")
    return result


def source_total():
    return sum(Decimal(rec["amount"]) for rec in source().values())


def accuracy(n):
    value = evaluate(n)
    cat = SUMMARY[n][2]
    if n == 2:
        expected = source_total()
    elif n == 3:
        expected = len(source())
        ensure(expected == 25, f"CSV contains {expected} IDs, not 25")
    else:
        ok, detail = compare_records(category_field)
        ensure(ok, detail)
        expected = sum(Decimal(source()[sheet().cell(r, 1).value]["amount"]) for r in rows()
                       if sheet().cell(r, 5).value == cat)
    return value == expected, f"H{n} evaluates to {value}; source-based expectation {expected}"


def ready():
    s = sheet()
    issues = []
    if s.sheet_state != "visible":
        issues.append("register hidden")
    for dim in s.column_dimensions.values():
        if dim.hidden and (dim.min or 1) <= 8:
            issues.append(f"hidden column group {dim.index}")
    for r in [1] + rows():
        if s.row_dimensions[r].hidden:
            issues.append(f"hidden row {r}")
        for cell in s[r][:8]:
            if cell.data_type == "e":
                issues.append(f"{cell.coordinate}: {cell.value}")
    return not issues, "; ".join(issues) or "register, headers and records visible; no cell error literals"


def main():
    check("One readable spreadsheet register", lambda: (
        len(book().worksheets) == 1, f"{path().name}: worksheets {book().sheetnames}"))
    check("Native Google Sheet delivery evidenced locally", lambda: (
        False, f"{path().name} is an Excel workbook; a live Google Sheet cannot be verified offline"))
    check("Template columns in left-to-right order", lambda: (
        tuple(c.value for c in sheet()[1][:6]) == HEADERS,
        f"A1:F1 = {[sheet().cell(1, c).value for c in range(1, 7)]}"))
    check("25 populated records", lambda: (
        len(rows()) == len(source()) == 25, f"register {len(rows())}; CSV {len(source())}; expected 25"))
    check("Integer IDs match CSV exactly once", lambda: compare_records(lambda r, rec: None))
    for label, col, key in (("Descriptions", 2, "description"), ("Notes", 6, "notes")):
        check(label + " match CSV by ID", lambda: compare_records(
            lambda r, rec: text_field(r, rec, col, key)))
    check("Numeric amounts match CSV by ID", lambda: compare_records(amount_field))
    check("Consistent two-decimal monetary format", amount_formats)
    check("Source dates preserved and displayed YYYY-MM-DD", lambda: compare_records(date_field))
    check("All records assigned supported template categories", lambda: compare_records(category_field))
    check("Unclear category assignments flagged with cell comments", lambda: compare_records(comment_field))
    for n, (label, _, _) in SUMMARY.items():
        check(label + " label", lambda: (
            sheet()[f"G{n}"].value == label, f"G{n}={sheet()[f'G{n}'].value!r}; expected {label!r}"))
        check(label + " specified formula", lambda: formula_check(n))
        check(label + " calculated value against source", lambda: accuracy(n))
    check("Total matches stated manual benchmark", lambda: (
        evaluate(2) == TARGET, f"H2={evaluate(2)}; brief={TARGET}; independent CSV sum={source_total()}"))
    check("Ready-to-use register visibility and cell error check", ready)


if __name__ == "__main__":
    main()
