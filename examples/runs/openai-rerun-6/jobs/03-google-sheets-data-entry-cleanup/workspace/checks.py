from pathlib import Path
from functools import lru_cache
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
import csv
import re

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


INPUTS = Path("./inputs")
OUTPUTS = Path("./outputs")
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
    "H2": ("Total Amount", "=SUM(C:C)", None),
    "H3": ("Record Count", "=COUNT(A:A)-1", None),
    "H5": ("Office Supplies Total", '=SUMIF(E:E,"Office Supplies",C:C)', "Office Supplies"),
    "H6": ("Travel Total", '=SUMIF(E:E,"Travel & Transport",C:C)', "Travel & Transport"),
    "H7": ("Technology Total", '=SUMIF(E:E,"Technology",C:C)', "Technology"),
}
BENCHMARK = Decimal("7439.41")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(name, fn, *args):
    try:
        evidence = fn(*args)
        status = "PASS"
    except Exception as exc:
        status = "FAIL"
        evidence = str(exc) or type(exc).__name__
    print(f"{status}: {name} - {' '.join(str(evidence).split())}")


def report(errors, success):
    require(not errors, "; ".join(errors[:8]) +
            (f"; {len(errors)-8} more" if len(errors) > 8 else ""))
    return success


@lru_cache(None)
def source():
    paths = list(INPUTS.rglob("raw_data.csv"))
    require(len(paths) == 1, f"found {len(paths)} copies of raw_data.csv")
    with paths[0].open(encoding="utf-8-sig", newline="") as f:
        result = {}
        for r in csv.DictReader(f):
            key = int(r["entry_id"])
            require(key not in result, f"duplicate source ID {key}")
            result[key] = r
    require(len(result) == 25, f"source contains {len(result)} IDs, expected 25")
    return result


@lru_cache(None)
def workbook_path():
    paths = sorted(p for p in OUTPUTS.rglob("*") if p.is_file()
                   and p.suffix.lower() in (".xlsx", ".xlsm")
                   and not p.name.startswith("~$"))
    require(len(paths) == 1, f"expected one inspectable workbook; found {paths}")
    return paths[0]


@lru_cache(None)
def book(cached=False):
    return load_workbook(workbook_path(), data_only=cached, read_only=False)


@lru_cache(None)
def sheet():
    sheets = book().worksheets
    hits = [s for s in sheets if tuple(s.cell(1, c).value for c in range(1, 7)) == HEADERS]
    if len(hits) == 1:
        return hits[0]
    require(len(sheets) == 1, f"cannot identify one register among {book().sheetnames}")
    return sheets[0]


def headers():
    actual = tuple(sheet().cell(1, i).value for i in range(1, 7))
    require(actual == HEADERS, f"A1:F1 = {actual!r}")
    return f"A1:F1 = {actual}"


@lru_cache(None)
def rows():
    s = sheet()
    return tuple(i for i in range(2, s.max_row + 1)
                 if any(s.cell(i, j).value is not None for j in range(1, 7)))


def numeric(v):
    return type(v) in (int, float, Decimal) and Decimal(str(v)).is_finite()


@lru_cache(None)
def paired():
    s = sheet()
    ids = [s.cell(i, 1).value for i in rows()]
    require(all(numeric(x) and x == int(x) for x in ids),
            f"non-integer ID in A: {ids!r}")
    expected = Counter(source().keys())
    actual = Counter(ids)
    require(actual == expected,
            f"missing IDs {list((expected-actual).elements())}; "
            f"unexpected/duplicate IDs {list((actual-expected).elements())}")
    return tuple((i, int(k), source()[int(k)]) for i, k in zip(rows(), ids))


def parse_date(raw):
    for fmt in ("%b %d %Y", "%B %d %Y", "%Y-%m-%d", "%m/%d/%y",
                "%Y/%m/%d", "%d-%b-%Y", "%m/%d/%Y", "%m-%d-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(raw.replace(".", "").strip(), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unrecognized source date {raw!r}")


def trace(col, field):
    errors = []
    for i, k, r in paired():
        v = sheet().cell(i, col).value
        expected = r[field]
        if field == "date_raw":
            expected = parse_date(expected)
            if isinstance(v, datetime) and v == datetime.combine(v.date(), datetime.min.time()):
                v = v.date()
            ok = type(v) is date and v == expected
        elif field == "amount":
            expected = Decimal(expected)
            ok = numeric(v) and Decimal(str(v)) == expected
        else:
            ok = v == expected
        if not ok:
            errors.append(f"ID {k}: {v!r} vs source {expected!r}")
    return report(errors, f"all {len(paired())} {field} values match raw_data.csv by ID")


def format_check(col):
    errors, formats = [], set()
    for i in rows():
        c = sheet().cell(i, col)
        fmt = c.number_format
        formats.add(fmt)
        positive = fmt.split(";")[0].lower()
        if col == 4:
            code = re.sub(r"\[\$-[^\]]+\]", "", positive)
            ok = code.replace("\\", "").replace('"', "").strip() == "yyyy-mm-dd"
        else:
            cents = bool(re.search(r"[0#]\.00(?![0#])", positive))
            unit = bool(re.search(r"[$€£₹¥]|inr|usd|eur|gbp|\brs\.?", positive))
            ok = cents and unit
        if not ok:
            errors.append(f"{c.coordinate}: format {fmt!r}")
    if col == 3 and len(formats) != 1:
        errors.append(f"{len(formats)} different Amount formats")
    require(rows(), "no data rows")
    return report(errors, f"{len(rows())} cells; formats {sorted(formats)}")


def matches(text):
    return [category for category, words in RULES.items()
            if any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text, re.I) for w in words)]


def categories():
    counts, errors = Counter(), []
    for i, k, r in paired():
        v = sheet().cell(i, 5).value
        candidates = matches(r["description"])
        if v not in candidates:
            errors.append(f"ID {k}: {v!r}, description matches {candidates}")
        counts[v] += 1
    return report(errors, f"all 25 assigned to matching categories: {dict(counts)}")


def comments():
    errors, ambiguous = [], []
    for i, k, r in paired():
        options = matches(r["description"])
        if len(options) != 1:
            ambiguous.append(k)
            cells = [sheet().cell(i, j) for j in range(1, 7)]
            if not any(c.comment and (c.comment.text or "").strip() for c in cells):
                errors.append(f"ID {k}: matches {options}, no row comment")
    return report(errors, f"checked row comments for unresolved keyword choices at IDs {ambiguous}")


def canon(f):
    require(isinstance(f, str) and f.startswith("="), f"not a formula: {f!r}")
    # Ignore reference absoluteness, function case and whitespace outside strings.
    return "".join(p if idx % 2 else re.sub(r"\s+", "", p).replace("$", "").upper()
                   for idx, p in enumerate(re.split(r'("(?:[^"]|"")*")', f)))


def formula(addr):
    c = sheet()[addr]
    expected = SUMMARY[addr][1]
    require(c.data_type == "f" and canon(c.value) == canon(expected),
            f"{addr} contains {c.value!r}; specified {expected}")
    return f"{addr} contains {c.value}"


def labels():
    errors = []
    for addr, (label, _, _) in SUMMARY.items():
        c = sheet()["G" + addr[1:]]
        if c.value != label:
            errors.append(f"{c.coordinate} = {c.value!r}, expected {label!r}")
    return report(errors, "all five summary formulas have the specified adjacent labels")


def evaluated(addr):
    """Evaluate the small formula language used in this template, independently of caches."""
    s = sheet()
    f = canon(s[addr].value)
    if addr == "H3":
        m = re.fullmatch(r"=COUNT\(A:A\)(?:-([0-9]+))?", f)
        require(m, f"cannot verify count formula {s[addr].value!r}")
        value = Decimal(sum(numeric(c.value) for c in s["A"])) - int(m[1] or 0)
    else:
        if addr == "H2":
            require(f == "=SUM(C:C)", f"cannot verify SUM formula {f!r}")
            category = None
        else:
            m = re.fullmatch(r'=SUMIF\(E:E,"([^"]+)",C:C\)', f)
            require(m, f"cannot verify SUMIF formula {f!r}")
            category = m[1]
        value = Decimal(0)
        for c in s["C"]:
            if category is not None and str(s.cell(c.row, 5).value).casefold() != category.casefold():
                continue
            require(c.data_type not in ("e", "f"), f"unverified operand at {c.coordinate}")
            if numeric(c.value):
                value += Decimal(str(c.value))
    cached = book(True)[s.title][addr].value
    if cached is not None:
        require(numeric(cached) and abs(Decimal(str(cached)) - value) < Decimal("0.0000001"),
                f"{addr} cache {cached!r} disagrees with recalculation {value}")
    return value


def source_sum():
    return sum((Decimal(r["amount"]) for r in source().values()), Decimal(0))


def result(addr, benchmark=False):
    value = evaluated(addr)
    if benchmark:
        expected = BENCHMARK
        basis = f"brief benchmark (CSV sums to {source_sum()})"
    elif addr == "H2":
        expected, basis = source_sum(), "CSV total"
    elif addr == "H3":
        expected, basis = Decimal(len(source())), "source record count"
    else:
        cat = SUMMARY[addr][2]
        expected = Decimal(0)
        for i, k, r in paired():
            assigned = sheet().cell(i, 5).value
            options = matches(r["description"])
            if cat in options or assigned == cat:
                require(assigned in options, f"ID {k}: invalid assignment {assigned!r} for {options}")
                if assigned == cat:
                    expected += Decimal(r["amount"])
        basis = f"CSV subtotal for records assigned to {cat}"
    evidence = f"{addr} recalculates to {value}; {basis} = {expected}"
    require(value == expected, evidence)
    return evidence


def layout():
    s = sheet()
    errors = []
    if s.sheet_state != "visible":
        errors.append("register sheet is hidden")
    if rows() != tuple(range(2, 27)):
        errors.append("expected a continuous 25-record block immediately below headers")
    for i in range(1, 27):
        if s.row_dimensions[i].hidden:
            errors.append(f"hidden row {i}")
    for key, dim in s.column_dimensions.items():
        if dim.hidden and (dim.min or 1) <= 8:
            errors.append(f"hidden column group at {key}")
    for rng in s.merged_cells.ranges:
        if rng.min_col <= 6 and rng.min_row <= 26:
            errors.append(f"merge {rng} intersects template data")
    for i in range(1, 27):
        for j in range(1, 9):
            if s.cell(i, j).data_type == "e":
                errors.append(f"spreadsheet error at {get_column_letter(j)}{i}")
    return report(errors, "visible continuous record block, no merged data fields or literal cell errors")


def google_delivery():
    # Local XLSX data can be audited, but an import script is not a hosted sheet.
    refs = []
    for p in OUTPUTS.rglob("*"):
        if p.is_file() and p.suffix.lower() in {".gsheet", ".txt", ".url", ".webloc", ".md"}:
            if re.search(r"https://docs\.google\.com/spreadsheets/d/[\w-]+",
                         p.read_text(encoding="utf-8", errors="replace")):
                refs.append(p.name)
    if refs:
        raise ValueError(f"sheet reference(s) in {refs}; live population/access not verifiable offline")
    raise ValueError("no verifiable native Google Sheet in local delivery; an XLSX or Apps Script alone is not a hosted sheet")


def count_rows():
    n = len(rows())
    require(n == 25, f"{n} populated record rows, expected 25")
    return "25 populated record rows in A:F"


if __name__ == "__main__":
    check("One populated Google Sheet delivered", google_delivery)
    check("One inspectable expense register", lambda: f"{workbook_path().name}, worksheet {sheet().title!r}")
    check("Template columns in specified left-to-right order", headers)
    check("Record volume", count_rows)
    check("Integer IDs cover the source exactly once", lambda: f"{len(paired())} matched unique IDs")
    for col, field in ((2, "description"), (3, "amount"), (4, "date_raw"), (6, "notes")):
        check(f"{HEADERS[col-1]} values traced to input", trace, col, field)
    check("Consistent two-decimal currency display", format_check, 3)
    check("Dates displayed as YYYY-MM-DD", format_check, 4)
    check("All records categorized by predefined rules", categories)
    check("Ambiguous entries flagged with sheet comments", comments)
    check("Summary labels", labels)
    for addr in SUMMARY:
        check(f"Specified {SUMMARY[addr][0]} formula at {addr}", formula, addr)
    check("SUM agrees with source amounts", result, "H2")
    check("SUM meets stated manual benchmark", result, "H2", True)
    check("COUNT shows 25 actual records", result, "H3")
    for addr in ("H5", "H6", "H7"):
        check(f"{SUMMARY[addr][0]} agrees with source amounts", result, addr)
    check("Ready-to-use register layout", layout)
