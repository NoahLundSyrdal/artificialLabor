from pathlib import Path
from collections import Counter, defaultdict
from datetime import date, datetime
import math
import re
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.datetime import from_excel
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.page import PageMargins


INPUT = Path("inputs")
OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
DEST = OUT / "Hiring Tracker.xlsx"

# This is a proposed intake schema, not a claim about the missing source.
FIELDS = {
    "Candidate ID": ["applicant id", "candidate number"],
    "Candidate name": ["name", "applicant", "applicant name", "candidate", "full name"],
    "Email": ["e-mail", "email address", "candidate email"],
    "Role": ["position", "job title", "job role", "role applied for"],
    "Source": ["application source", "recruitment source", "candidate source"],
    "Applied date": ["date applied", "application date", "applied on"],
    "Stage": ["current stage", "status", "hiring stage", "application status"],
    "Stage entered": ["stage entry date", "stage start date", "date entered stage"],
    "Hire date": ["date hired", "hired date"],
    "Recruiter": ["recruiter name"],
    "Notes": ["comments", "remarks"],
}
STAGES = {
    "Applied": ["application received", "new applicant"],
    "Screening": ["screen", "phone screen", "initial screening"],
    "Interview": ["interviewing", "interview stage"],
    "Assessment": ["testing", "skills assessment"],
    "Offer": ["offer extended", "offer sent"],
    "Hired": ["hired"],
    "Rejected": ["not selected", "declined by employer"],
    "Withdrawn": ["candidate withdrew", "withdrawal"],
    "On hold": ["paused", "on-hold"],
}
DATES = {"Applied date", "Stage entered", "Hire date"}
REQUIRED = {"Candidate name", "Role", "Stage"}
METRIC = "Days to hire"
FLAG = "Review status"
REF = "Source row"


def tidy(v):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(v))).strip()


def key(v):
    return tidy(v).casefold()


def dictionary(spec):
    return {key(alias): field for field, aliases in spec.items()
            for alias in [field] + aliases}


field_map = dictionary(FIELDS)
stage_map = dictionary(STAGES)
files = sorted(p for p in INPUT.glob("*") if p.is_file() and not p.name.startswith("~$"))
if len(files) > 1 or any(p.suffix.lower() not in {".xlsx", ".xlsm"} for p in files):
    raise ValueError("Supply one .xlsx or .xlsm tracker in ./inputs/.")
wb = Workbook()
report = wb.active
report.title = "Hiring brief"
tracker = wb.create_sheet("Tracker")
dashboard = wb.create_sheet("Evidence")
audit = wb.create_sheet("Change log")
layout = wb.create_sheet("Layout proposal")
log = []
source = []
mapped = []
extras = []
origin = "No source workbook supplied"
epoch = None


def event(row, field, action, before="", after=""):
    log.append([str(row), field, action, before, after])


def date_value(v):
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 1 <= v < 2958466:
        return from_excel(v, epoch).date()
    s = tidy(v)
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", s)
    if m:
        a, b, y = map(int, m.groups())
        if a > 12 or a == b:
            return date(y, b, a)
        if b > 12:
            return date(y, a, b)
    raise ValueError("unclear date")


if files:
    raw = load_workbook(files[0], data_only=False)
    cached = load_workbook(files[0], data_only=True)
    epoch = raw.epoch
    sheets = [s for s in raw if any(c.value is not None for row in s for c in row)]
    if len(sheets) != 1:
        raise ValueError("Expected exactly one non-empty tracker sheet.")
    ws = sheets[0]
    origin = f"{files[0].name} / {ws.title}"
    matrix = list(ws.values)
    h = next(i for i, row in enumerate(matrix) if any(v is not None for v in row))
    used = [j for j in range(len(matrix[h]))
            if any(row[j] is not None for row in matrix[h:])]
    taken = set()
    for j in used:
        header = matrix[h][j]
        label = tidy(header) if header is not None else f"Column {get_column_letter(j+1)}"
        target = field_map.get(key(label), label)
        if target in {REF, METRIC, FLAG} or key(target) in taken:
            target = f"Original {get_column_letter(j+1)}: {label}"
        taken.add(key(target))
        mapped.append(target)
        if target not in FIELDS:
            extras.append(target)
        event(h + 1, target, "Source header mapping", header, target)
    for i, row in enumerate(matrix[h + 1:], h + 2):
        if any(row[j] is not None for j in used):
            source.append((i, [ws.cell(i, j+1) for j in used]))
    for field in FIELDS:
        if field not in mapped:
            event("Sheet", field, "Source column absent; added empty field")
else:
    event("Sheet", "Intake", "No file supplied; no candidate records created")

records = []
seen = {}
spelling = defaultdict(Counter)
for i, cells in source:
    # Drop only identical source records, including types and formula text.
    signature = tuple((c.data_type, type(c.value).__name__, repr(c.value)) for c in cells)
    if signature in seen and all(c.data_type != "f" for c in cells):
        event(i, "Whole row", "Exact duplicate omitted", f"Matches row {seen[signature]}")
        continue
    seen[signature] = i
    d = {REF: i}
    issues = set()
    for f, c in zip(mapped, cells):
        v = c.value
        if c.data_type == "f":
            v = cached[ws.title][c.coordinate].value
            event(i, f, "Formula replaced by cached value; verify freshness", c.value, v)
            issues.add("formula snapshot")
        if c.data_type == "e" or (c.data_type == "f" and
                                  cached[ws.title][c.coordinate].data_type == "e"):
            event(i, f, "Excel error cleared; verify source", v)
            issues.add("source error")
            v = None
        old = v
        if isinstance(v, str):
            v = (v.strip() if f == "Notes" or f in extras else tidy(v)) or None
        if v is not None and f in DATES:
            try:
                v = date_value(v)
                if v < date(1900, 1, 1):
                    raise ValueError()
            except (ValueError, OverflowError):
                issues.add("unresolved date")
                event(i, f, "Unparseable or ambiguous date held out", old)
                v = None
        elif v is not None and f in FIELDS:
            if f == "Candidate ID" and isinstance(v, int) and re.fullmatch("0+", c.number_format):
                v = str(v).zfill(len(c.number_format))
            else:
                v = str(v)
            if f == "Stage":
                if key(v) not in stage_map:
                    issues.add("unmapped stage")
                    event(i, f, "Unmapped label held out; confirm mapping", old)
                    v = None
                else:
                    v = stage_map[key(v)]
            elif f == "Email":
                if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
                    local, domain = v.rsplit("@", 1)
                    v = local + "@" + domain.lower()
                else:
                    issues.add("invalid email")
                    event(i, f, "Invalid email held out", old)
                    v = None
            elif f in {"Role", "Source", "Recruiter", "Candidate name"}:
                spelling[(f, key(v))][v] += 1
        if v != old and v is not None or (isinstance(old, str) and not old.strip()):
            event(i, f, "Standardized value/type", old, v)
        d[f] = v
    records.append((d, issues))

identities = Counter()
for d, issues in records:
    for f in ("Candidate ID", "Email", "Candidate name"):
        if d.get(f):
            identities[(f, key(d[f]), key(d.get("Role") or ""))] += 1

metrics = []
for d, issues in records:
    for f in ("Role", "Source", "Recruiter", "Candidate name"):
        if d.get(f):
            variants = spelling[(f, key(d[f]))]
            # Prefer the most frequent mixed-case rendering; do not title-case proper names.
            best = max(variants, key=lambda s: (not s.isupper() and not s.islower(), variants[s]))
            if best != d[f]:
                event(d[REF], f, "Aligned case variant", d[f], best)
                d[f] = best
    for f in sorted(REQUIRED):
        if not d.get(f):
            issues.add("missing core field")
            event(d[REF], f, "Required value unavailable; verify")
    for f in ("Candidate ID", "Email", "Candidate name"):
        if d.get(f) and identities[(f, key(d[f]), key(d.get("Role") or ""))] > 1:
            issues.add("possible repeat")
            event(d[REF], f, "Same identifier/name and role; retained for review")
            break
    a, b = d.get("Applied date"), d.get("Hire date")
    if b and ((a and b < a) or d.get("Stage") != "Hired"):
        issues.add("hire conflict")
        event(d[REF], "Hire date", "Date order or stage conflicts; excluded from timing")
    if d.get("Stage") == "Hired" and not (a and b):
        issues.add("incomplete timing")
        event(d[REF], METRIC, "Missing endpoint; excluded from timing")
    if a and b and b >= a and d.get("Stage") == "Hired":
        metrics.append((d.get("Role") or "(unspecified)", (b-a).days))
    d[FLAG] = "; ".join(sorted(issues)) or "OK"

headers = [REF] + list(FIELDS) + extras + [METRIC, FLAG]
tracker.append(headers)
col = {f: get_column_letter(i) for i, f in enumerate(headers, 1)}


def literal(sheet, row, column, value):
    c = sheet.cell(row, column)
    c.value = value
    if isinstance(value, str):
        c.data_type = "s"  # never execute source strings, including audit evidence
    return c


def formula(r):
    a, b, s = (col[f] + str(r) for f in ("Applied date", "Hire date", "Stage"))
    return f'=IF(AND({s}="Hired",ISNUMBER({a}),ISNUMBER({b}),{b}>={a}),{b}-{a},"")'


for r, (d, _) in enumerate(records, 2):
    for j, f in enumerate(headers, 1):
        c = literal(tracker, r, j, d.get(f))
        if f in DATES:
            c.number_format = "yyyy-mm-dd"
        if f == METRIC:
            c.value = formula(r)
last = max(2, len(records) + 1)
if not records:
    tracker[f"{col[METRIC]}2"] = formula(2)
for f in DATES:
    tracker[f"{col[f]}2"].number_format = "yyyy-mm-dd"
table = Table(displayName="HiringTracker", ref=f"A1:{col[FLAG]}{last}")
table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True,
                                      showFirstColumn=False, showLastColumn=False,
                                      showColumnStripes=False)
tracker.add_table(table)
for f in ["Stage"] + sorted(DATES):
    dv = (DataValidation(type="list", formula1='"' + ",".join(STAGES) + '"')
          if f == "Stage" else DataValidation(type="date", operator="between",
                                              formula1="1", formula2="2958465"))
    dv.allow_blank = True
    dv.showErrorMessage = True
    dv.error = "Select a listed stage or enter a valid Excel date."
    tracker.add_data_validation(dv)
    dv.add(f"{col[f]}2:{col[f]}1048576")
for f, expr, color in [(FLAG, f'AND({col[FLAG]}2<>"OK",{col[FLAG]}2<>"")', "FFDFAC"),
                       ("Stage", f'{col["Stage"]}2="Hired"', "CDF0DC")]:
    tracker.conditional_formatting.add(f"{col[f]}2:{col[f]}1048576",
        FormulaRule(formula=[expr], fill=PatternFill("solid", fgColor=color)))

audit.append(["Source row", "Field", "Decision / change", "Before / evidence", "After"])
for r, entry in enumerate(log, 2):
    for j, value in enumerate(entry, 1):
        literal(audit, r, j, value)

layout.append(["Proposed field", "Purpose / transformation", "Handling rule"])
rules = [
    (REF, "Trace back to the source sheet", "Original Excel row number"),
    ("Candidate ID", "Stable candidate identifier", "Text; preserve leading zeros"),
    ("Candidate name", "Display name", "Normalize spaces; align case variants only"),
    ("Email", "Contact detail", "Lowercase domain; hold malformed addresses in change log"),
    ("Role", "Position sought", "Align capitalization, not job families"),
    ("Source", "Recruiting channel", "Align capitalization, not broader channel definitions"),
    ("Applied date", "Start of hiring interval", "Excel date • yyyy-mm-dd"),
    ("Stage", "Current pipeline position", "Controlled labels; unknowns held for confirmation"),
    ("Stage entered", "When current stage began", "Excel date; do not infer from application"),
    ("Hire date", "End of hiring interval", "Excel date; not offer date or start date"),
    ("Recruiter", "Accountable owner", "Normalize spaces and case variants"),
    ("Notes", "Context for next action", "Preserve free text"),
] + [(f, "Additional source column", "Retained; no semantic remapping") for f in extras] + [
    (METRIC, "Calendar days from application to hire", "Hired only; both dates required in order"),
    (FLAG, "Cleanup review queue", "Snapshot of unresolved issues at build time")]
for row in rules:
    layout.append(row)

stages = Counter(d.get("Stage") or "(unclassified)" for d, _ in records)
dashboard.append(["Current stage", "Applications", None, "Role", "Timed hires", "Mean days"])
for i, s in enumerate(list(STAGES) + ["(unclassified)"], 2):
    dashboard.cell(i, 1, s)
    if records:
        dashboard.cell(i, 2, stages[s])
groups = defaultdict(list)
for role, days in metrics:
    groups[role].append(days)
for i, (role, vals) in enumerate(sorted(groups.items()), 2):
    literal(dashboard, i, 4, role)
    dashboard.cell(i, 5, len(vals))
    dashboard.cell(i, 6, sum(vals)/len(vals)).number_format = "0.0"
chart = BarChart()
chart.type = "bar"
chart.title = "Applications by current stage" if records else "Current stage • awaiting records"
chart.x_axis.title = "Applications"
chart.legend = None
chart.add_data(Reference(dashboard, min_col=2, min_row=1, max_row=len(STAGES)+2),
               titles_from_data=True)
chart.set_categories(Reference(dashboard, min_col=1, min_row=2, max_row=len(STAGES)+2))
chart.height, chart.width = 10, 19
dashboard.add_chart(chart, "A16")

n = len(records)
review = sum(bool(issues) for _, issues in records)
omitted = sum(entry[2] == "Exact duplicate omitted" for entry in log)
if n:
    leaders = ", ".join(s for s in stages if stages[s] == max(stages.values()))
    observation = (f"{n} application rows remain from {len(source)} nonblank source rows. "
                   f"The largest current-stage count is {max(stages.values())} ({leaders}). "
                   "These are positions in the pipeline today as recorded in the file, "
                   "not stage-to-stage conversion rates.")
    timing = (f"{len(metrics)} of {stages['Hired']} hired rows have usable date pairs. "
              + (f"Their mean application-to-hire interval is "
                 f"{sum(days for _, days in metrics)/len(metrics):.1f} calendar days. "
                 "Compare role means alongside the number of timed hires on Evidence."
                 if metrics else "No time-to-hire estimate is supported."))
    quality = (f"{omitted} exact repeats were omitted; {review} retained rows need review. "
               "Filter Review status, then use Source row to reconcile each decision in Change log.")
else:
    observation = ("No candidate records are available for analysis. The blank tracker is an intake "
                   "template, not a finding of zero applicants, zero hires or an empty pipeline.")
    timing = ("A hiring-speed estimate needs both an application date and a confirmed hire date. "
              "Until those endpoints are available, no role or channel can be described as faster.")
    quality = ("No source values have been corrected, removed or validated. Evidence contains "
               "the intended stage categories without invented counts. The proposed fields on "
               "Layout proposal are for approval before migration.")

sections = [
    ("RECRUITING OPERATIONS   /   DECISION BRIEF", "Hiring pipeline review"),
    ("01   |   Coverage", observation),
    ("02   |   Hiring speed", timing),
    ("03   |   Bottleneck check", "A crowded stage can reflect new arrivals rather than delay. "
     "At the next review, check when active candidates entered their current stage and confirm "
     "the next action with the recruiter. Do not infer a stall from volume alone."),
    ("04   |   Data readiness", quality),
    ("05   |   Next update", "Confirm the proposed column order and stage vocabulary with the hiring "
     "lead. Use one row per application, select stages from the list and update Stage entered "
     "when status changes. Keep the original file unchanged; regenerate the brief from each "
     "new source snapshot."),
]
navy, teal = "19324A", "147B78"
for idx, (label, text) in enumerate(sections):
    r = idx * 2 + 1
    report.cell(r, 1, label)
    report.cell(r+1, 1, text)
    report.cell(r, 1).font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    report.cell(r, 1).fill = PatternFill("solid", fgColor=teal if idx else navy)
    report.cell(r+1, 1).font = Font(name="Calibri", size=20 if not idx else 12, color=navy)
    report.cell(r+1, 1).alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    report.row_dimensions[r].height = 22
    report.row_dimensions[r+1].height = 46 if not idx else 78
report.column_dimensions["A"].width = 91
report.print_area = "A1:A12"
report.page_setup.paperSize = report.PAPERSIZE_A4
report.page_setup.fitToWidth = report.page_setup.fitToHeight = 1
report.sheet_properties.pageSetUpPr.fitToPage = True
report.page_margins = PageMargins(left=.45, right=.45, top=.55, bottom=.55, header=.2, footer=.2)

for sheet in wb:
    sheet.sheet_view.showGridLines = False
    if sheet == report:
        continue
    sheet.freeze_panes = "C2" if sheet == tracker else "A2"
    sheet.row_dimensions[1].height = 29
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(vertical="center")
    for j in range(1, sheet.max_column+1):
        vals = [str(c.value) for c in list(sheet.columns)[j-1] if c.value is not None
                and c.data_type != "f"]
        sheet.column_dimensions[get_column_letter(j)].width = min(63, max([15]+[len(s)+3 for s in vals]))
    if sheet in [layout, audit]:
        sheet.auto_filter.ref = sheet.dimensions

wb.save(DEST)

# Round-trip the same literal data and formulas to a new, otherwise empty workbook.
check = load_workbook(DEST)
ct = check["Tracker"]
paste = Workbook()
test = paste.active
assert n == len(source) - omitted
assert sum(stages.values()) == n and sum(map(len, groups.values())) == len(metrics)
assert ct.tables["HiringTracker"].ref == f"A1:{col[FLAG]}{last}"
assert len(check["Change log"]["A"]) == len(log) + 1
for r in range(2, n+2):
    for j, f in enumerate(headers, 1):
        src = ct.cell(r, j)
        dst = literal(test, r, j, src.value)
        if f == METRIC:
            dst.value = src.value
            assert dst.value == formula(r)
        else:
            assert src.data_type not in {"e", "f"} and dst.value == src.value
        if f == "Stage":
            assert dst.value is None or dst.value in STAGES
        if f in DATES:
            assert dst.value is None or isinstance(dst.value, date)
assert len(ct.data_validations.dataValidation) == 1 + len(DATES)
if not n:
    assert ct["A2"].value is None and ct[f"{col[METRIC]}2"].value == formula(2)
notes = OUT / "NOTES.md"
notes.write_text(
    f"# Hiring tracker | handoff\n\nSource: {origin}.\n\n"
    f"Processed {len(source)} nonblank rows; retained {n}; omitted {omitted} exact repeats. "
    f"{review} rows carry review flags.\n\n"
    "## Workbook guide\n"
    "- **Hiring brief** is the printable one-page narrative. **Evidence** supports it with a "
    "stage chart and a role-level timing summary. Both are build-time snapshots.\n"
    "- **Layout proposal** describes the proposed order, meanings and rules. Confirm this "
    "layout before adopting the Tracker copy; no original workbook is overwritten.\n"
    "- **Tracker** has filters, controlled stage and date entry, and a calculated days-to-hire "
    "field. Amber review labels indicate a decision for the hiring team; green indicates Hired.\n"
    "- **Change log** records mappings, corrections, exclusions and unresolved values. "
    "It can contain personal data: restrict access to the hiring team.\n\n"
    "## Intake and limits\n"
    "Place one Excel .xlsx/.xlsm file with one populated sheet in `./inputs/` and rerun. "
    "The first populated row must contain headers. One record is assumed to mean one "
    "application, not one unique person. Case-equivalent role/source values are consolidated; "
    "similar names alone never justify deletion. Missing values are not guessed. Ambiguous "
    "numeric date strings are held for confirmation. Optional blanks are left blank. "
    "Excel serial dates use the source workbook epoch. Use Change log to reconcile held-out "
    "values before operational use.\n\n"
    + ("No client data was supplied. The workbook shows the proposed structure only; its "
       "blank table row is for entry, not an application. No client-specific findings or "
       "row-level paste-test results can be claimed until the source arrives.\n"
       if not files else
       "Checks cover row reconciliation, workbook reopening, a fresh-sheet cell copy, allowed "
       "stage/date types, literal error exclusion and formula text. These are programmatic "
       "checks, not an interactive Excel clipboard test.\n"),
    encoding="utf-8")
assert DEST.is_file() and notes.stat().st_size > 0
print(f"Delivered {DEST} and {notes}. Source rows: {len(source)}; retained: {n}.")
