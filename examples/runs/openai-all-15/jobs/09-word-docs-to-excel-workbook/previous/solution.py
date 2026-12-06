from pathlib import Path
import re
import math
from datetime import datetime

import xlsxwriter
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter


INPUT = Path("inputs/employee_onboarding_form.md")
OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
FILE = OUT / "Employee Onboarding Form - Draft.xlsx"

# Field order fixes the D-column input addresses used by the client's formulas.
sections = [
    ("1-Personal Info", [
        ("Full Legal Name", "text"), ("Preferred Name", "text"),
        ("Date of Birth", "date"), ("Social Security Number", "ssn"),
        ("Personal Email", "email"), ("Personal Phone", "phone"),
        ("Emergency Contact Name", "text"), ("Emergency Contact Phone", "phone"),
        ("Emergency Contact Relationship", "Spouse|Parent|Sibling|Friend|Other")]),
    ("2-Address", [
        ("Street Address", "text"), ("Apartment/Unit", "text"), ("City", "text"),
        ("State", "states"), ("ZIP Code", "zip"), ("Country", "USA|Canada|Other")]),
    ("3-Employment", [
        ("Position Title", "text"), ("Department", "Engineering|Sales|Marketing|HR|Finance|Operations"),
        ("Manager Name", "text"), ("Start Date", "date"),
        ("Employment Type", "Full-Time|Part-Time|Contract"), ("Work Location", "Office|Remote|Hybrid"),
        ("Annual Salary", "money"), ("Pay Frequency", "Weekly|Bi-Weekly|Monthly")]),
    ("4-Tax Info", [
        ("Federal Filing Status", "Single|Married Filing Jointly|Head of Household"),
        ("Number of Allowances", "integer"), ("Additional Withholding", "money"),
        ("State Filing Status", "text")]),
    ("5-Direct Deposit", [
        ("Bank Name", "text"), ("Account Type", "Checking|Savings"),
        ("Routing Number", "routing"), ("Account Number", "text"),
        ("Deposit Type", "Full Amount|Partial"), ("Partial Amount", "money")]),
    ("6-Benefits", [
        ("Health Insurance", "Employee Only|Employee + Spouse|Employee + Children|Family|Decline"),
        ("Dental Insurance", "Yes|No"), ("Vision Insurance", "Yes|No"),
        ("401(k) Enrollment", "Yes|No"), ("401(k) Contribution %", "percent"),
        ("Life Insurance", "1x Salary|2x Salary|Decline"), ("HSA Contribution per Paycheck", "money")]),
    ("7-Equipment", [
        ("Computer Type", "Laptop|Desktop"), ("Operating System", "Windows|Mac"),
        ("Software Licenses Needed", "text"), ("Building Access Card", "Required|Not Required"),
        ("Parking Pass", "Required|Not Required")]),
    ("8-Acknowledgments", [
        ("Employee Handbook Received", "Yes|No"), ("Handbook Date", "date"),
        ("Code of Conduct Signed", "Yes|No"), ("Code of Conduct Date", "date"),
        ("NDA Signed", "Yes|No"), ("NDA Date", "date"),
        ("Background Check Authorized", "Yes|No"), ("Background Check Date", "date"),
        ("Processed By (HR)", "text"), ("Processing Date", "date"),
        ("Employee ID Assigned", "text"), ("HR Notes", "text")])
]

source = INPUT.read_text(encoding="utf-8-sig")
matches = list(re.finditer(r"(?m)^#{1,6}\s+(Section\s+(\d+)\s*:[^\n]+)", source))
assert [int(m[2]) for m in matches] == list(range(1, len(sections) + 1)), "Unexpected section order"


def visible_lines(s):
    lines = []
    for raw in s.splitlines():
        line = raw.strip()
        if line and not re.fullmatch(r"[-*_]{3,}", line):
            lines.append(re.sub(r"^#{1,6}\s+", "", line).replace("**", ""))
    return lines


intro = visible_lines(source[:matches[0].start()])
assert len(intro) >= 2
states = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN "
          "MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
money_fmt = '"$"#,##0.00;("$"#,##0.00);"$"0.00'
freq = "'3-Employment'!D8"
period_income = (
    f'IF({freq}="Weekly",\'3-Employment\'!D12,'
    f'IF({freq}="Bi-Weekly",\'3-Employment\'!D13,\'3-Employment\'!D14))'
)
# Blank inputs stay blank in the supplemental summary until meaningful.
calc = {
    3: [(r, label, f'=IF(D7="","",D7/{n})', money_fmt)
        for r, label, n in [(12, "Weekly Rate", 52), (13, "Bi-Weekly Rate", 26),
                            (14, "Monthly Rate", 12)]],
    6: [
        (10, "Annual 401k Contribution", '=IF(D4="Yes",(\'3-Employment\'!D7*D5/100),0)', money_fmt),
        (11, "401(k) + HSA per paycheck",
         f'=IF(OR(D4="",D7="",AND(D4="Yes",OR(D5="",\'3-Employment\'!D7="",{freq}=""))),"",'
         f'SUM(D7,IF(D4="Yes",{period_income}*D5/100,0)))', money_fmt)
    ],
    8: [
        (15, "Onboarding Status", '=IF(AND(D1="Yes",D3="Yes",D5="Yes",D7="Yes"),"COMPLETE","INCOMPLETE")', None),
        (16, "Start to processing · days",
         '=IF(OR(D10="",\'3-Employment\'!D4=""),"",D10-\'3-Employment\'!D4)', '0'),
        (17, "Mean acknowledgment day¹",
         '=IF(OR(COUNT(D2,D4,D6,D8)=0,\'3-Employment\'!D4=""),"",AVERAGE(D2,D4,D6,D8)-\'3-Employment\'!D4)', '0.0')
    ]
}

book = xlsxwriter.Workbook(FILE)
book.set_properties({"title": intro[0], "subject": "Employee onboarding • draft for review"})
book.set_calc_mode("auto")


def style(**opts):
    return book.add_format(dict({"font_name": "Calibri", "font_size": 11, "valign": "vcenter"}, **opts))


navy = "#1F4E79"
band = style(bg_color=navy, font_color="white", bold=True, text_wrap=True)
rail = style(bg_color="#EDF4F8", font_color=navy, text_wrap=True)
tip = style(font_color="#516675", text_wrap=True)
label_style = style(bold=True, align="left", text_wrap=True, bg_color="#F4F7FA",
                    bottom=1, bottom_color="#D9E2EB")
refstyle = style(text_wrap=True, font_color="#374D60", bottom=1, bottom_color="#E3EAF0")
formats = {}
validations = {}
references = {}
input_cells = {}


def value_style(fmt, editable):
    key = (fmt, editable)
    if key not in formats:
        formats[key] = style(num_format=fmt or "General", locked=not editable,
                             bg_color="#FFFFC0" if editable else "#E0E0E0",
                             border=1, border_color="#B4C4CE", text_wrap=True)
    return formats[key]


def digits(expr, n):
    # Exact round-trip rejects signs, spaces, decimal points and exponents.
    return f'IFERROR(AND(LEN({expr})={n},TEXT(VALUE({expr}),"{("0"*n)}")={expr}),FALSE)'


def rule(kind, addr):
    a = addr
    if "|" in kind or kind == "states":
        options = states if kind == "states" else kind.split("|")
        return {"validate": "list", "source": options}, "@", "Choose from the list."
    if kind == "text":
        return None, "@", "Type your response."
    if kind == "date":
        return dict(validate="date", criteria="between", minimum=datetime(1900, 1, 1),
                    maximum=datetime(9999, 12, 31)), "mm/dd/yyyy", "Enter a date: MM/DD/YYYY."
    if kind in ("integer", "money"):
        return dict(validate="integer" if kind == "integer" else "decimal", criteria=">=", value=0), \
            ('0' if kind == "integer" else money_fmt), \
            ("Enter a whole number, 0 or more." if kind == "integer" else "Enter a nonnegative amount.")
    if kind == "percent":
        return dict(validate="decimal", criteria="between", minimum=0, maximum=100), \
            '0.##"%"', "Enter 0–100; type 5 for 5%."
    if kind == "routing":
        formula, helptext = digits(a, 9), "Enter exactly 9 digits."
    elif kind == "ssn":
        d = digits(f'SUBSTITUTE({a},"-","")', 9)
        formula = f'AND(LEN({a})=11,MID({a},4,1)="-",MID({a},7,1)="-",{d})'
        helptext = "Use XXX-XX-XXXX."
    elif kind == "phone":
        d = digits(f'MID({a},2,3)&MID({a},7,3)&RIGHT({a},4)', 10)
        formula = (f'OR({digits(a,10)},AND(LEN({a})=14,LEFT({a},1)="(",'
                   f'MID({a},5,2)=") ",MID({a},10,1)="-",{d}))')
        helptext = "Use (555) 555-5555 or 10 digits."
    elif kind == "zip":
        formula = (f'OR({digits(a,5)},AND(LEN({a})=10,MID({a},6,1)="-",'
                   f'{digits(f"LEFT({a},5)",5)},{digits(f"RIGHT({a},4)",4)}))')
        helptext = "Use 5 digits or ZIP+4."
    elif kind == "email":
        formula = (f'IFERROR(AND(FIND("@",{a})>1,'
                   f'LEN({a})-LEN(SUBSTITUTE({a},"@",""))=1,'
                   f'FIND(".",{a},FIND("@",{a})+2)<LEN({a}),'
                   f'ISERROR(FIND(" ",{a}))),FALSE)')
        helptext = "Use name@example.com."
    else:
        raise ValueError(kind)
    return dict(validate="custom", value="=" + formula), "@", helptext


for index, (name, fields) in enumerate(sections, 1):
    ws = book.add_worksheet(name)
    m = matches[index - 1]
    heading = m[1].strip()
    body = visible_lines(source[m.end():matches[index].start() if index < len(matches) else len(source)])
    assert body, f"No source content for {heading}"
    ws.hide_gridlines(2)
    for col, width in zip("ABCDE", (33, 2, 34, 34, 34)):
        ws.set_column(f"{col}:{col}", width)
    ws.set_default_row(32)
    ws.write("A1", intro[0], band)
    ws.write("A2", intro[1], rail)
    ws.merge_range("A3:A4", heading, band)
    ws.merge_range("A5:A7", "Fill in the yellow cells. Press Tab to move to the next entry. "
                  "Use the arrow when a list is available.", rail)
    ws.merge_range("A8:A9", "Gray cells calculate automatically. Original form text appears below.", rail)
    input_cells[name] = set()
    validations[name] = set()
    for r, (label, kind) in enumerate(fields, 1):
        addr = f"D{r}"
        validation, fmt, hint = rule(kind, addr)
        if label == "Partial Amount":
            hint = "Complete only for a partial deposit."
        elif label == "401(k) Contribution %":
            hint = "If enrolled, type 5 for 5%."
        elif label == "HR Notes":
            ws.set_row(r - 1, 57)
            hint = "HR use only."
        ws.write(f"C{r}", label, label_style)
        ws.write_blank(addr, None, value_style(fmt, True))
        ws.write(f"E{r}", hint, tip)
        input_cells[name].add(addr)
        if validation:
            validation.update(ignore_blank=True, error_type="stop", error_title="Check this entry",
                              error_message=hint, input_title=label[:32], input_message=hint)
            assert ws.data_validation(addr, validation) == 0
            validations[name].add(addr)

    formulas = calc.get(index, [])
    if formulas:
        ws.merge_range(f"C{formulas[0][0]-1}:E{formulas[0][0]-1}", "CALCULATED SUMMARY", band)
    for r, title, formula, fmt in formulas:
        ws.write(f"C{r}", title, label_style)
        cached = "INCOMPLETE" if (index, r) == (8, 15) else 0 if (index, r) == (6, 10) else ""
        ws.write_formula(f"D{r}", formula, value_style(fmt, False), cached)
    if index == 8:
        ws.write("E17", "¹ Average days from start to the acknowledgment dates entered.", tip)
    if index == 6:
        ws.write("E11", "Enter 0 for no HSA contribution.", tip)

    end_form = max([9, len(fields)] + [row[0] for row in formulas])
    row = end_form + 2  # one-based
    ws.merge_range(f"A{row}:E{row}", "ORIGINAL TEMPLATE  /  " + heading, band)
    references[name] = {}
    for line in (intro[2:] if index == 1 else []) + body:
        row += 1
        ws.merge_range(f"A{row}:E{row}", line, refstyle)
        references[name][f"A{row}"] = line
        ws.set_row(row - 1, max(24, 17 * math.ceil(len(line) / 118)))
    ws.activate() if index == 1 else None
    ws.set_selection("D1")
    ws.protect("", {"select_locked_cells": False, "select_unlocked_cells": True})
    ws.set_landscape()
    ws.fit_to_pages(1, 1)
    ws.print_area(f"A1:E{row}")
    ws.set_footer("&LTechStart Solutions Inc.&RInternal • Confidential")
book.close()

# Validate the serialized workbook rather than relying on in-memory format objects.
check = load_workbook(FILE, data_only=False)
assert check.sheetnames == [name for name, _ in sections]
for index, (name, fields) in enumerate(sections, 1):
    ws = check[name]
    assert ws.protection.sheet
    unlocked = {cell.coordinate for row in ws for cell in row if not cell.protection.locked}
    assert unlocked == input_cells[name]
    actual_dv = {str(d.sqref) for d in ws.data_validations.dataValidation}
    assert actual_dv == validations[name]
    for r, (label, kind) in enumerate(fields, 1):
        assert ws[f"C{r}"].value == label and ws[f"D{r}"].value is None
        if "|" in kind or kind == "states":
            dv = next(d for d in ws.data_validations.dataValidation if str(d.sqref) == f"D{r}")
            assert dv.type == "list" and not dv.showDropDown
            assert dv.formula1.strip('"').split(",") == (states if kind == "states" else kind.split("|"))
    for r, _, formula, _ in calc.get(index, []):
        assert ws[f"D{r}"].data_type == "f" and ws[f"D{r}"].value == formula
    for coord, text in references[name].items():
        assert ws[coord].value == text
check.close()

notes = OUT / "NOTES.md"
notes.write_text(
    f"# Employee onboarding · review draft\n\n"
    f"`{FILE.name}` contains {len(sections)} protected section tabs and "
    f"{sum(len(fields) for _, fields in sections)} blank input fields. Each tab includes the "
    "corresponding original template text for comparison. Combined prompts such as "
    "deposit amount and 401(k) enrollment are split into separate inputs per the brief.\n\n"
    "## Use\n\nSave a separate copy per employee. Type in yellow cells, using Tab and the "
    "drop-down arrows. Enter identifiers as text to preserve leading zeros. Leave "
    "inapplicable fields blank. State and ZIP checks use US formats; leave them blank "
    "for non-US addresses where not applicable. For a contribution of 5%, type `5`.\n\n"
    "## Calculations\n\nPay equivalents assume 52 weekly, 26 bi-weekly or 12 monthly "
    "periods per year. The benefits subtotal covers only employee 401(k) and HSA "
    "contributions; enter zero for no HSA. The status checks the four Yes/No "
    "acknowledgments, not the entire form. Day counts are calendar days relative to "
    "the start date (negative means before start); the mean uses only entered "
    "acknowledgment dates. Open in Excel with automatic calculation enabled.\n\n"
    "## Review and handling\n\nSheet protection is password-free and prevents accidental "
    "layout changes; it does not encrypt employee data. Store completed copies only "
    "in approved restricted HR storage. Compare the draft to the source and test with "
    "non-sensitive sample entries before approval. The generation checks cover field "
    "placement, protection, validation coverage, dropdown choices, source transcription "
    "and stored formula text, not execution by Excel.\n",
    encoding="utf-8"
)
assert FILE.is_file() and notes.stat().st_size > 0
print(f"Created {FILE} ({len(sections)} verified sections) and {notes}.")
