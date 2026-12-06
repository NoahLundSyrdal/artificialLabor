#!/usr/bin/env python3
import calendar
import math
import re
import warnings
from collections import Counter
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.formula import Tokenizer
from openpyxl.styles.colors import COLOR_INDEX
from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.utils.datetime import to_excel
from openpyxl.worksheet.cell_range import CellRange
from openpyxl.formula.translate import Translator

warnings.filterwarnings("ignore", category=UserWarning, module=r"openpyxl.*")

IN, OUT = Path("inputs"), Path("outputs")
NAMES = ["1-Personal Info", "2-Address", "3-Employment", "4-Tax Info",
         "5-Direct Deposit", "6-Benefits", "7-Equipment", "8-Acknowledgments"]
STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN "
          "MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
# Each line is label | entry/validation contract.
SCHEMA = [
    """Full Legal Name
Preferred Name
Date of Birth|date
Social Security Number|ssn
Personal Email|email
Personal Phone|phone
Emergency Contact Name
Emergency Contact Phone|phone
Emergency Contact Relationship|Spouse,Parent,Sibling,Friend,Other""",
    """Street Address
Apartment/Unit
City
State|states
ZIP Code|zip
Country|USA,Canada,Other""",
    """Position Title
Department|Engineering,Sales,Marketing,HR,Finance,Operations
Manager Name
Start Date|date
Employment Type|Full-Time,Part-Time,Contract
Work Location|Office,Remote,Hybrid
Annual Salary|currency
Pay Frequency|Weekly,Bi-Weekly,Monthly""",
    """Federal Filing Status|Single,Married Filing Jointly,Head of Household
Number of Allowances|integer
Additional Withholding|currency
State Filing Status""",
    """Bank Name
Account Type|Checking,Savings
Routing Number|nine
Account Number
Deposit Type|Full Amount,Partial
Partial Amount|currency""",
    """Health Insurance|Employee Only,Employee + Spouse,Employee + Children,Family,Decline
Dental Insurance|Yes,No
Vision Insurance|Yes,No
401(k) Enrollment|Yes,No
401(k) Contribution %|percent
Life Insurance|1x Salary,2x Salary,Decline
HSA Contribution per Paycheck|currency""",
    """Computer Type|Laptop,Desktop
Operating System|Windows,Mac
Software Licenses Needed
Building Access Card|Required,Not Required
Parking Pass|Required,Not Required""",
    """Employee Handbook Received|Yes,No
Handbook Date|date
Code of Conduct Signed|Yes,No
Code of Conduct Date|date
NDA Signed|Yes,No
NDA Date|date
Background Check Authorized|Yes,No
Background Check Date|date
Processed By (HR)
Processing Date|date
Employee ID Assigned
HR Notes"""
]
FIELDS = [[(l.partition("|")[0], l.partition("|")[2]) for l in s.splitlines()] for s in SCHEMA]
FORMULAS = [
    (2, "D12", "Weekly Rate", '=IF(D7="","",D7/52)'),
    (2, "D13", "Bi-Weekly Rate", '=IF(D7="","",D7/26)'),
    (2, "D14", "Monthly Rate", '=IF(D7="","",D7/12)'),
    (5, "D10", "Annual 401k Contribution", '=IF(D4="Yes",(\'3-Employment\'!D7*D5/100),0)'),
    (7, "D15", "Onboarding Status", '=IF(AND(D1="Yes",D3="Yes",D5="Yes",D7="Yes"),"COMPLETE","INCOMPLETE")')
]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def check(title, fn):
    try:
        evidence = fn()
        print(f"PASS: {title} - {' '.join(str(evidence).split())}")
    except Exception as exc:
        print(f"FAIL: {title} - {' '.join(str(exc).split()) or type(exc).__name__}")


def norm(s):
    return " ".join(str(s).casefold().split()).rstrip(":")


book = None
sections = {}
intro = []


def source():
    lines = (IN / "employee_onboarding_form.md").read_text(encoding="utf-8-sig").splitlines()
    dest = intro
    for raw in lines:
        s = re.sub(r"^\s*#{1,6}\s+", "", raw).replace("**", "").strip()
        if not s or s == "---":
            continue
        m = re.match(r"Section (\d+):", s, re.I)
        if m:
            n = int(m[1])
            need(n not in sections, f"duplicate section {n}")
            dest = sections[n] = []
        dest.append(s)
    need(list(sections) == list(range(1, 9)), f"source sections {list(sections)}")
    return "read all eight sections from employee_onboarding_form.md"


def files():
    p = sorted(p for p in OUT.rglob("*") if p.is_file())
    need(len(p) == 1 and p[0].suffix.lower() == ".xlsx", f"delivered files: {[x.name for x in p]}")
    return p[0].name


def load():
    global book
    p = sorted(p for p in OUT.rglob("*") if p.is_file() and p.suffix.lower() == ".xlsx")
    need(len(p) == 1, f"found {len(p)} .xlsx files")
    book = openpyxl.load_workbook(p[0], data_only=False)
    return f"opened {p[0].name} as review copy"


def tabs():
    need(book.sheetnames == NAMES, f"actual tab order: {book.sheetnames}")
    return ", ".join(book.sheetnames)


def textcells(ws):
    return [c for c in ws._cells.values() if c.data_type != "f" and isinstance(c.value, str)]


def fidelity(i):
    ws = book[NAMES[i]]
    def clean(s):
        # Blanks and checkbox glyphs belong to the paper form, not its wording.
        return " ".join(re.findall(r"[\w]+|[&%$+@'-]", re.sub(r"_+|\[\s*\]|[☐□]", " ", s.casefold())))
    text = " | ".join(clean(c.value) for c in textcells(ws))
    lines = sections[i+1] + (intro if i == 0 else [])
    for s in lines:
        needle = clean(s)
        if needle and needle not in text and needle not in text.replace(" | ", " "):
            raise ValueError("missing source wording: " + s)
    return f"{len(lines)} heading/instruction/template lines traced to sheet text"


def layout(ws, label):
    hits = [c for c in textcells(ws) if norm(c.value) == norm(label)]
    pairs = []
    for c in hits:
        for d in [ws.cell(c.row, c.column+1), ws.cell(c.row+1, c.column)]:
            if d.coordinate not in ws.merged_cells and not d.protection.locked:
                pairs.append((c, d))
    # Prefer adjacent right-hand entry; a vertical form can also use cells below.
    right = [p for p in pairs if p[0].row == p[1].row]
    pairs = right or pairs
    need(len(pairs) == 1, f"{label}: found {len(pairs)} unambiguous editable entries adjacent to label")
    return pairs[0]


def fields(i):
    ws = book[NAMES[i]]
    pairs = [layout(ws, l) for l, _ in FIELDS[i]]
    addresses = [d.coordinate for _, d in pairs]
    need(len(set(addresses)) == len(addresses), "fields share entry cells")
    for (_, d), (l, _) in zip(pairs, FIELDS[i]):
        need(d.value is None, f"{l} ({d.coordinate}) is not a blank template input")
    return f"{len(addresses)} distinct labeled, blank inputs"


def protect(i):
    ws = book[NAMES[i]]
    need(ws.protection.sheet, "worksheet protection disabled")
    need(not ws.protection.selectUnlockedCells, "selection of unlocked cells prohibited")
    allowed = {layout(ws, l)[1].coordinate for l, _ in FIELDS[i]}
    extras = [c.coordinate for c in ws._cells.values() if not c.protection.locked and c.coordinate not in allowed]
    need(not extras, f"unexpected unlocked cells {extras[:8]}")
    for dim in [*ws.row_dimensions.values(), *ws.column_dimensions.values()]:
        need(dim.protection.locked, f"unlocked row/column dimension {dim.index}")
    need(ws.sheet_state == "visible", "section tab hidden")
    return f"protected; only {len(allowed)} input cells unlocked"


def rgb(c):
    if c and c.type == "rgb":
        return c.rgb[-6:].upper()
    if c and c.type == "indexed" and c.indexed < len(COLOR_INDEX):
        return COLOR_INDEX[c.indexed][-6:].upper()
    if c and c.type == "theme" and c.theme == 0 and not c.tint:
        return "FFFFFF"  # light1 in standard Office theme
    return ""


def background(c, color):
    return c.fill.patternType == "solid" and rgb(c.fill.fgColor) == color


def style(i):
    ws = book[NAMES[i]]
    heading = sections[i+1][0]
    heads = [c for c in textcells(ws) if norm(heading) in norm(c.value)]
    need(any(c.font.bold and rgb(c.font.color) == "FFFFFF" and background(c, "1F4E79") for c in heads),
         "section heading lacks bold white text on #1F4E79")
    for l, k in FIELDS[i]:
        a, b = layout(ws, l)
        need(a.font.bold and a.alignment.horizontal in (None, "general", "left"), f"{l}: label style")
        need(background(b, "FFFFC0"), f"{b.coordinate}: input fill")
        need(all(getattr(getattr(b.border, edge, None), "style", None)
                 for edge in ("left", "right", "top", "bottom")), f"{b.coordinate}: missing border")
        fmt = b.number_format
        if k == "date":
            need(b.is_date or openpyxl.styles.numbers.is_date_format(fmt), f"{l}: format {fmt}")
        if k == "currency":
            need("$" in fmt or "USD" in fmt.upper(), f"{l}: format {fmt}")
        if k == "percent":
            need(not re.search(r'(?<!\\)%(?!")', re.sub(r'"[^"]*"', "", fmt)), "percent format scales whole percentage points twice")
        if l in ("ZIP Code", "Account Number", "Routing Number", "Social Security Number",
                 "Personal Phone", "Emergency Contact Phone", "Employee ID Assigned"):
            need(fmt == "@" or (l in ("ZIP Code", "Routing Number") and fmt == "0"*(5 if k=="zip" else 9)),
                 f"{l}: format {fmt} does not protect text identifiers/leading zeros")
    return "section header, labels, bordered yellow inputs and field formats checked"


def list_values(ws, expr):
    s = str(expr or "").strip().lstrip("=")
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1].split(",")
    ranges = []
    if "!" in s:
        name, ref = s.rsplit("!", 1)
        ranges = [(name.strip("'").replace("''", "'"), ref)]
    elif re.fullmatch(r"\$?[A-Z]+\$?\d+(?::\$?[A-Z]+\$?\d+)?", s, re.I):
        ranges = [(ws.title, s)]
    else:
        dn = getattr(ws, "defined_names", {}).get(s) or book.defined_names.get(s)
        need(dn is not None, f"unresolved list source {s}")
        ranges = list(dn.destinations)
    vals = []
    for name, ref in ranges:
        x1, y1, x2, y2 = range_boundaries(ref)
        need(all((x1, y1, x2, y2)) and (x1 == x2 or y1 == y2), f"not a finite 1D list: {ref}")
        for row in book[name].iter_rows(min_col=x1, max_col=x2, min_row=y1, max_row=y2):
            vals.extend(c.value for c in row)
    return vals


def tokens(expr):
    return [(t.type, t.subtype, t.value) for t in Tokenizer("=" + str(expr).lstrip("=")).items
            if t.type != "WSPACE"]


# Evaluate a constrained subset of Excel expressions; unknown syntax fails the
# affected check rather than being executed or silently treated as valid.
def evaluate(expr, ws, inputs):
    ts = tokens(expr)
    pos = 0

    def num(x):
        return float(x or 0)

    def txt(x):
        if x is None:
            return ""
        if isinstance(x, float) and x.is_integer():
            return str(int(x))
        return str(x)

    def call(name, a):
        f = name.upper().rstrip("(")
        if f == "IF":
            return a[1] if a[0] else a[2]
        if f == "AND":
            return all(a)
        if f == "OR":
            return any(a)
        if f == "NOT":
            return not a[0]
        if f == "ISNUMBER":
            return type(a[0]) in (int, float)
        if f == "ISTEXT":
            return isinstance(a[0], str)
        if f == "ISERROR":
            return a[0] is ERROR
        if f == "IFERROR":
            return a[1] if a[0] is ERROR else a[0]
        if ERROR in a:
            return ERROR
        if f == "LEN":
            return len(txt(a[0]))
        if f == "VALUE":
            return num(a[0])
        if f == "SUBSTITUTE":
            return txt(a[0]).replace(txt(a[1]), txt(a[2]))
        if f in ("FIND", "SEARCH"):
            s, sub = txt(a[1]), txt(a[0])
            if f == "SEARCH":
                s, sub = s.lower(), sub.lower()
            return 1 + s.index(sub, int(a[2])-1 if len(a)>2 else 0)
        if f == "MID":
            return txt(a[0])[int(a[1])-1:int(a[1])-1+int(a[2])]
        if f in ("LEFT", "RIGHT"):
            n = int(a[1]) if len(a)>1 else 1
            return txt(a[0])[:n] if f == "LEFT" else txt(a[0])[-n:] if n else ""
        if f == "DATE":
            return to_excel(date(*map(int, a)), book.epoch)
        if f == "TODAY":
            return to_excel(date.today(), book.epoch)
        if f == "INT":
            return math.floor(num(a[0]))
        raise NotImplementedError("unsupported Excel function " + f)

    def parse(level=0):
        nonlocal pos
        typ, sub, v = ts[pos]
        pos += 1
        if typ == "OP_PRE":
            val = parse(6)
            try:
                val = num(val) * (-1 if v == "-" else 1)
            except (TypeError, ValueError):
                val = ERROR
        elif typ in ("FUNC", "PAREN") and sub == "OPEN":
            args = []
            if ts[pos][1] != "CLOSE":
                args.append(parse())
                while pos < len(ts) and ts[pos][0] == "SEP":
                    pos += 1
                    args.append(parse())
            need(ts[pos][1] == "CLOSE", "unbalanced Excel expression")
            pos += 1
            try:
                val = args[0] if typ == "PAREN" else call(v, args)
            except (ValueError, TypeError, IndexError, OverflowError):
                val = ERROR
        elif typ == "OPERAND":
            if sub == "NUMBER":
                val = float(v)
            elif sub == "TEXT":
                val = v[1:-1].replace('""', '"')
            elif sub == "LOGICAL":
                val = v.upper() == "TRUE"
            elif sub == "RANGE":
                name, _, addr = v.rpartition("!")
                name = name.strip("'").replace("''", "'") or ws.title
                addr = addr.replace("$", "").upper()
                need(bool(re.fullmatch(r"[A-Z]{1,3}[1-9]\d*", addr)), f"unsupported reference {v}")
                val = inputs.get((name, addr), book[name][addr].value)
            else:
                val = ERROR
        else:
            raise ValueError("unexpected Excel token " + v)
        prec = {"=":1, "<>":1, "<":1, ">":1, "<=":1, ">=":1, "&":2, "+":3, "-":3, "*":4, "/":4}
        while pos < len(ts) and ts[pos][0] == "OP_IN" and prec.get(ts[pos][2], -1) >= level:
            op = ts[pos][2]
            pos += 1
            b = parse(prec[op]+1)
            a = val
            if ERROR in (a, b):
                val = ERROR
                continue
            try:
                if op in ("=", "<>"):
                    eq = txt(a).casefold() == txt(b).casefold() if (a is None or b is None or
                         isinstance(a, str) and isinstance(b, str)) else a == b
                    val = eq if op == "=" else not eq
                else:
                    val = {"&":lambda:txt(a)+txt(b), "+":lambda:num(a)+num(b), "-":lambda:num(a)-num(b),
                           "*":lambda:num(a)*num(b), "/":lambda:num(a)/num(b), "<":lambda:a<b,
                           ">":lambda:a>b, "<=":lambda:a<=b, ">=":lambda:a>=b}[op]()
            except (ValueError, TypeError, ArithmeticError):
                val = ERROR
        return val

    value = parse()
    need(pos == len(ts), "unhandled Excel expression: " + str(expr))
    return value


ERROR = object()


def validation(i, l, k):
    ws = book[NAMES[i]]
    _, c = layout(ws, l)
    rules = [d for d in ws.data_validations.dataValidation if c.coordinate in d.sqref]
    need(len(rules) == 1, f"{c.coordinate}: {len(rules)} applicable rules")
    d = rules[0]
    need(d.showErrorMessage and d.errorStyle in (None, "stop"), f"{c.coordinate}: invalid direct entry not blocked")
    if "," in k or k == "states":
        need(d.type == "list" and not d.showDropDown, "missing visible dropdown")
        vals = list_values(ws, d.formula1)
        if k == "states":
            need(set(STATES) <= set(vals) <= set(STATES + ["DC","AS","GU","MP","PR","VI","AA","AE","AP"])
                 and len(vals) == len(set(vals)), f"incomplete/invalid state list ({len(vals)} items)")
        else:
            need(Counter(vals) == Counter(k.split(",")), f"options differ: {vals}")
        return f"{c.coordinate}: resolved {len(vals)} allowed options"

    dateserial = to_excel(date(2020, 6, 15), book.epoch)
    samples = {
        "ssn": (["123-45-6789"], ["abc-de-fghi", "123456", "12345678900"]),
        "phone": (["(212) 555-0123"], ["(abc) def-ghij", "123"]),
        "email": (["a.b@example.com"], ["bad", "@example.com", "a@"]),
        "zip": (["02108"], ["1234", "abcde"]),
        "nine": (["012345678"], ["01234567", "0123456789"]),
        "date": ([dateserial], ["not a date"]),
        "integer": ([0, 2], [1.5, "abc"]),
        "currency": ([1234.56], ["abc"]),
        "percent": ([0, 5, 100], [-1, 101, "abc"])
    }
    origin = min(d.sqref.ranges, key=lambda r:(r.min_row, r.min_col))
    anchor = f"{get_column_letter(origin.min_col)}{origin.min_row}"

    def ev(f, value):
        form = Translator("=" + str(f).lstrip("="), origin=anchor).translate_formula(c.coordinate)
        return evaluate(form, ws, {(ws.title, c.coordinate):value})

    def accepts(value):
        if d.type == "custom":
            v = ev(d.formula1, value)
            return v is not ERROR and bool(v)
        if d.type == "textLength":
            n = len(str(value))
        elif d.type in ("decimal", "whole", "date"):
            if not isinstance(value, (int, float)):
                return False
            n = value
            if d.type == "whole" and int(n) != n:
                return False
        else:
            raise ValueError(f"unexpected validation type {d.type}")
        a = ev(d.formula1, value)
        b = ev(d.formula2, value) if d.formula2 is not None else None
        op = d.operator or "between"
        return {"between":lambda:a<=n<=b, "notBetween":lambda:not a<=n<=b,
                "equal":lambda:n==a, "notEqual":lambda:n!=a, "greaterThan":lambda:n>a,
                "lessThan":lambda:n<a, "greaterThanOrEqual":lambda:n>=a,
                "lessThanOrEqual":lambda:n<=a}[op]()

    good, bad = samples[k]
    for want, values in ((True, good), (False, bad)):
        for v in values:
            need(accepts(v) == want, f"{c.coordinate}: rule {'rejects valid' if want else 'accepts invalid'} test {v!r}")
    return f"{c.coordinate}: {d.type} rule passed {len(good)+len(bad)} boundary/example tests"


def formula(i, addr, label, expected):
    ws = book[NAMES[i]]
    c = ws[addr]
    need(c.data_type == "f", f"{addr} is not a formula")
    need(any(norm(t.value) == norm(label) and t.row == c.row for t in textcells(ws)), f"{addr}: missing result label")
    need(background(c, "E0E0E0") and c.protection.locked, f"{addr}: result must be gray and locked")
    # Compare token streams, ignoring only inconsequential lexical differences.
    def signature(f):
        return [(ty, st, (v.replace("$", "").upper() if st != "TEXT" else v))
                for ty, st, v in tokens(f)]
    need(signature(c.value) == signature(expected), f"{addr}: expected {expected}; got {c.value}")

    def inp(j, label, address):
        dst = layout(book[NAMES[j]], label)[1]
        need(dst.coordinate == address, f"{address} is not the {label} entry")
        return NAMES[j], address

    cases = []
    if i == 2:
        sal = inp(2, "Annual Salary", "D7")
        divisor = {"D12":52,"D13":26,"D14":12}[addr]
        cases = [({sal:n}, "" if n is None else n/divisor) for n in (None, 0, 78000, 43210.56)]
    elif i == 5:
        sal = inp(2, "Annual Salary", "D7")
        yes = inp(5, "401(k) Enrollment", "D4")
        pct = inp(5, "401(k) Contribution %", "D5")
        cases = [({sal:60000, yes:y, pct:p}, 600*p if y == "Yes" else 0)
                 for y in (None, "No", "Yes") for p in (0, 5, 100)]
    else:
        flags = [inp(i, FIELDS[i][j][0], f"D{j+1}") for j in (0,2,4,6)]
        for mask in range(16):
            cases.append(({key:"Yes" if mask & (1<<j) else "No" for j,key in enumerate(flags)},
                          "COMPLETE" if mask == 15 else "INCOMPLETE"))
        cases.append(({key:None for key in flags}, "INCOMPLETE"))
    for data, want in cases:
        got = evaluate(c.value, ws, data)
        need(math.isclose(got, want) if isinstance(want, (float,int)) and isinstance(got, (float,int))
             else got == want, f"{addr}: expected {want}, got {got}")
    return f"{addr}: specified formula, input links and {len(cases)} recalculation scenarios checked"


def automatic():
    need(book.calculation is None or book.calculation.calcMode in ("auto", "autoNoTable", None),
         "manual calculation mode")
    errors = [f"{ws.title}!{c.coordinate}" for ws in book.worksheets for c in ws._cells.values()
              if c.data_type == "e" or c.data_type == "f" and "#REF!" in str(c.value)]
    need(not errors, f"error cells/broken references: {errors[:8]}")
    return "automatic calculation; no stored Excel errors or #REF! formulas"


def general_calc(kind):
    # The broad job asks for these additional calculations but supplies no
    # operands or target addresses. Check identifiable formulas, not invented totals.
    patterns = {"Subtotal":r"\b(?:SUBTOTAL|SUM|SUMIF|SUMIFS)\(",
                "Average":r"\bAVERAGE(?:A|IF|IFS)?\(",
                "Date difference":r"\b(?:DAYS|DATEDIF|NETWORKDAYS(?:\.INTL)?|YEARFRAC)\("}
    date_refs = {(NAMES[i], layout(book[NAMES[i]], l)[1].coordinate)
                 for i, fs in enumerate(FIELDS) for l,k in fs if k == "date"} if kind == "Date difference" else set()
    for ws in book.worksheets:
        for c in list(ws._cells.values()):
            if c.data_type != "f":
                continue
            f = str(c.value).upper().replace("$", "")
            if re.search(patterns[kind], f):
                return f"{ws.title}!{c.coordinate}: {c.value}"
            if kind == "Date difference" and "-" in f:
                refs = set()
                for ty, st, v in tokens(c.value):
                    if st == "RANGE":
                        name, _, a = v.rpartition("!")
                        refs.add((name.strip("'") or ws.title, a.replace("$","").upper()))
                if len(refs & date_refs) >= 2 or refs & date_refs and "TODAY()" in f:
                    return f"{ws.title}!{c.coordinate}: {c.value}"
    raise ValueError("no recognizable calculation; broad job requests it but section brief specifies no target")


if __name__ == "__main__":
    check("Source template readable and section order established", source)
    check("Single .xlsx deliverable", files)
    check("Workbook readable for draft review", load)
    check("Eight named section tabs in source order", tabs)
    for i, name in enumerate(NAMES):
        for title, fn in [("source wording and instructions", fidelity), ("complete input field mapping", fields),
                          ("protection and editable scope", protect), ("professional form and entry formatting", style)]:
            check(f"{name}: {title}", lambda i=i,fn=fn:fn(i))
        for label, kind in FIELDS[i]:
            if kind:
                check(f"{name}: {label} validation", lambda i=i,l=label,k=kind:validation(i,l,k))
    for args in FORMULAS:
        check(f"{NAMES[args[0]]}: {args[2]} result", lambda args=args:formula(*args))
    check("Automatic updates and formula integrity", automatic)
    for kind in ("Subtotal", "Average", "Date difference"):
        check(f"{kind} calculation requested in job", lambda k=kind:general_calc(k))
