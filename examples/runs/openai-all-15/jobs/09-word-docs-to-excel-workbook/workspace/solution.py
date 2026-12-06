from pathlib import Path
from datetime import datetime
import math
import re

import xlsxwriter
from openpyxl import load_workbook
from openpyxl.formula.tokenizer import Tokenizer


SOURCE = Path("inputs/employee_onboarding_form.md")
OUT = Path("outputs")
OUT.mkdir(parents=True, exist_ok=True)
FILE = OUT / "Employee Onboarding Form - Draft.xlsx"

# Rows in each section are kept in the brief's order. D is the response column.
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
        ("Position Title", "text"),
        ("Department", "Engineering|Sales|Marketing|HR|Finance|Operations"),
        ("Manager Name", "text"), ("Start Date", "date"),
        ("Employment Type", "Full-Time|Part-Time|Contract"),
        ("Work Location", "Office|Remote|Hybrid"),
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
        ("Life Insurance", "1x Salary|2x Salary|Decline"),
        ("HSA Contribution per Paycheck", "money")]),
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

source = SOURCE.read_text(encoding="utf-8-sig")
matches = list(re.finditer(r"(?m)^#{1,6}[ \t]+(Section\s+(\d+)\s*:[^\n]+)", source))
assert [int(m[2]) for m in matches] == list(range(1, len(sections) + 1))


def visible_lines(raw):
    return [
        re.sub(r"^#{1,6}\s+", "", line).replace("**", "")
        for line in map(str.strip, raw.splitlines())
        if line and not re.fullmatch(r"[-*_]{3,}", line)
    ]


intro = visible_lines(source[:matches[0].start()])
assert len(intro) >= 2
states = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN "
          "MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY").split()
money_fmt = '"$"#,##0.00;("$"#,##0.00);"$"0.00'
salary = "'3-Employment'!D7"
freq = "'3-Employment'!D8"
start = "'3-Employment'!D4"
period_income = (
    f'IF({freq}="Weekly",\'3-Employment\'!D12,'
    f'IF({freq}="Bi-Weekly",\'3-Employment\'!D13,\'3-Employment\'!D14))'
)

calc = {
    3: [(row, label, f'=IF(D7="","",D7/{periods})', money_fmt, "")
        for row, label, periods in [(12, "Weekly Rate", 52), (13, "Bi-Weekly Rate", 26),
                                    (14, "Monthly Rate", 12)]],
    6: [
        (10, "Annual 401k Contribution", f'=IF(D4="Yes",({salary}*D5/100),0)', money_fmt, 0),
        (11, "401(k) + HSA per paycheck",
         f'=IF(OR(D4="",D7="",AND(D4="Yes",OR(D5="",{salary}="",{freq}=""))),"",'
         f'SUM(D7,IF(D4="Yes",{period_income}*D5/100,0)))', money_fmt, "")
    ],
    8: [
        (15, "Onboarding Status", '=IF(AND(D1="Yes",D3="Yes",D5="Yes",D7="Yes"),'
         '"COMPLETE","INCOMPLETE")', None, "INCOMPLETE"),
        (16, "Start to processing · days", f'=IF(OR(D10="",{start}=""),"",D10-{start})', '0', ""),
        (17, "Mean acknowledgment day", f'=IF(OR(COUNT(D2,D4,D6,D8)=0,{start}=""),"",'
         f'AVERAGE(D2,D4,D6,D8)-{start})', '0.0', "")
    ]
}


def check_expression(formula):
    """Check delimiters using Excel tokens, not characters inside quoted strings."""
    stack = []
    for token in Tokenizer(formula).items:
        if token.subtype == "OPEN":
            stack.append(token.type)
        elif token.subtype == "CLOSE":
            assert stack and stack.pop() == token.type, formula
    assert not stack, formula


def digits(expr, n):
    # A numeric round trip with an exact-width mask preserves leading zeros and
    # rejects spaces, signs and scientific notation.
    return f'IFERROR(TEXT(VALUE({expr}),"{"0" * n}")={expr},FALSE)'


def rule(kind, a):
    if "|" in kind or kind == "states":
        options = states if kind == "states" else kind.split("|")
        return dict(validate="list", source=options), "@", "Choose from the list."
    if kind == "text":
        return None, "@", "Type your response."
    if kind == "date":
        return dict(validate="date", criteria="between", minimum=datetime(1900, 1, 1),
                    maximum=datetime(9999, 12, 31)), "mm/dd/yyyy", "Enter a date: MM/DD/YYYY."
    if kind in ("integer", "money"):
        return (dict(validate="integer" if kind == "integer" else "decimal",
                     criteria=">=", value=0), "0" if kind == "integer" else money_fmt,
                "Enter a whole number, 0 or more." if kind == "integer" else "Enter a nonnegative amount.")
    if kind == "percent":
        return (dict(validate="decimal", criteria="between", minimum=0, maximum=100),
                '0.##"%"', "If enrolled, type 5 for 5%.")
    if kind == "routing":
        # Nine genuine digit characters, not merely a nine-character string.
        formula = f'AND(LEN({a})=9,{digits(a, 9)})'
        hint = "Enter exactly 9 digits."
    elif kind == "ssn":
        d = digits(f'SUBSTITUTE({a},"-","")', 9)
        formula = f'AND(LEN({a})=11,MID({a},4,1)="-",MID({a},7,1)="-",{d})'
        hint = "Use XXX-XX-XXXX."
    elif kind == "phone":
        d = digits(f'MID({a},2,3)&MID({a},7,3)&RIGHT({a},4)', 10)
        formula = (f'OR(AND(LEN({a})=10,{digits(a,10)}),AND(LEN({a})=14,'
                   f'LEFT({a},1)="(",MID({a},5,2)=") ",MID({a},10,1)="-",{d}))')
        hint = "Use (555) 555-5555 or 10 digits."
    elif kind == "zip":
        formula = (f'OR(AND(LEN({a})=5,{digits(a,5)}),AND(LEN({a})=10,MID({a},6,1)="-",'
                   f'{digits(f"LEFT({a},5)",5)},{digits(f"RIGHT({a},4)",4)}))')
        hint = "Use 5 digits or ZIP+4."
    elif kind == "email":
        formula = (f'IFERROR(AND(FIND("@",{a})>1,LEN({a})-LEN(SUBSTITUTE({a},"@",""))=1,'
                   f'FIND(".",{a},FIND("@",{a})+2)<LEN({a}),ISERROR(FIND(" ",{a}))),FALSE)')
        hint = "Use name@example.com."
    else:
        raise ValueError(kind)
    check_expression("=" + formula)
    assert len(formula) <= 255, (kind, formula)
    return dict(validate="custom", value="=" + formula), "@", hint


book = xlsxwriter.Workbook(FILE)
book.set_properties({"title": intro[0], "subject": "Employee onboarding · draft for review"})
book.set_calc_mode("auto")


def style(**kwargs):
    return book.add_format(dict(font_name="Calibri", font_size=11, valign="vcenter", **kwargs))


navy = "#1F4E79"
band = style(bg_color=navy, font_color="white", bold=True, text_wrap=True)
rail = style(bg_color="#EDF4F8", font_color=navy, text_wrap=True)
tip = style(font_color="#516675", text_wrap=True)
label_style = style(bold=True, align="left", text_wrap=True, bg_color="#F4F7FA",
                    bottom=1, bottom_color="#D9E2EB")
refstyle = style(text_wrap=True, font_color="#374D60", bottom=1, bottom_color="#E3EAF0")
formats = {}


def value_style(fmt, editable):
    key = fmt, editable
    if key not in formats:
        formats[key] = style(num_format=fmt or "General", locked=not editable,
                             bg_color="#FFFFC0" if editable else "#E0E0E0",
                             border=1, border_color="#B4C4CE", text_wrap=True)
    return formats[key]


expected_inputs = {}
expected_dv = {}
references = {}
supplements = {}


def write_input(ws, row, label, kind, hint_override=None):
    addr = f"D{row}"
    validation, fmt, hint = rule(kind, addr)
    hint = hint_override or hint
    ws.write_string(f"C{row}", label, label_style)
    ws.write_blank(addr, None, value_style(fmt, True))
    ws.write_string(f"E{row}", hint, tip)
    expected_inputs[ws.name][addr] = (label, kind, fmt)
    if validation:
        validation.update(ignore_blank=True, error_type="stop", error_title="Check this entry",
                          error_message=hint, input_title=label[:32], input_message=hint)
        rc = ws.data_validation(addr, validation)
        assert rc == 0, (ws.name, addr)
        expected_dv[ws.name][addr] = validation


for index, (name, fields) in enumerate(sections, 1):
    ws = book.add_worksheet(name)
    expected_inputs[name], expected_dv[name], references[name] = {}, {}, {}
    m = matches[index - 1]
    heading = m[1].strip()
    body = visible_lines(source[m.end():matches[index].start() if index < len(matches) else len(source)])
    assert body, heading
    ws.hide_gridlines(2)
    for col, width in zip("ABCDE", (33, 2, 34, 34, 34)):
        ws.set_column(f"{col}:{col}", width)
    ws.set_default_row(32)
    ws.write_string("A1", intro[0], band)
    ws.write_string("A2", intro[1], rail)
    ws.merge_range("A3:A4", heading, band)
    ws.merge_range("A5:A7", "Fill in the yellow cells. Press Tab to move to the next entry. "
                   "Use the arrow when a list is available.", rail)
    ws.merge_range("A8:A9", "Gray cells calculate automatically. Original form text appears below.", rail)
    for row, (label, kind) in enumerate(fields, 1):
        hint = None
        if label == "Partial Amount":
            hint = "Complete only for a partial deposit."
        elif index == 8 and row >= 9:
            hint = "HR use only." + (" Enter MM/DD/YYYY." if kind == "date" else "")
        if label == "HR Notes":
            ws.set_row(row - 1, 57)
        write_input(ws, row, label, kind, hint)

    formulas = calc.get(index, [])
    if formulas:
        hdr = formulas[0][0] - 1
        ws.merge_range(f"C{hdr}:E{hdr}", "CALCULATED SUMMARY", band)
    for row, title, formula, fmt, cached in formulas:
        check_expression(formula)
        ws.write_string(f"C{row}", title, label_style)
        ws.write_formula(f"D{row}", formula, value_style(fmt, False), cached)
    if index == 8:
        ws.write("E17", "Average days from start to the acknowledgment dates entered.", tip)
    if index == 6:
        ws.write("E11", "Enter 0 for no HSA contribution.", tip)

    row = max([9, len(fields)] + [item[0] for item in formulas])
    # Do not change the source form or invent employee facts. Supply only missing
    # input capabilities as optional, separate HR review metadata.
    kinds = {kind for _, kind in fields}
    extra = []
    if not kinds.intersection({"integer", "percent", "money"}):
        extra.append(("Items to follow up", "integer", "Optional count for this section."))
    if "date" not in kinds:
        extra.append(("Section review date", "date", "Optional HR review date: MM/DD/YYYY."))
    supplements[name] = [label for label, _, _ in extra]
    if extra:
        row += 2
        ws.merge_range(f"C{row}:E{row}", "OPTIONAL HR REVIEW  /  Not part of the original form", band)
        for label, kind, hint in extra:
            row += 1
            write_input(ws, row, label, kind, hint)

    row += 2
    ws.merge_range(f"A{row}:E{row}", "ORIGINAL TEMPLATE  /  " + heading, band)
    for line in (intro[2:] if index == 1 else []) + body:
        row += 1
        ws.merge_range(f"A{row}:E{row}", line, refstyle)
        references[name][f"A{row}"] = line
        ws.set_row(row - 1, max(24, 17 * math.ceil(len(line) / 118)))
    if index == 1:
        ws.activate()
    ws.set_selection("D1")
    ws.protect("", {"select_locked_cells": False, "select_unlocked_cells": True})
    ws.set_landscape()
    ws.fit_to_pages(1, 1)
    ws.print_area(f"A1:E{row}")
    ws.set_footer("&LTechStart Solutions Inc.&RInternal • Confidential")

book.close()

# Read the actual saved spreadsheet. Do not mistake formula text (or cached
# blank-form values) for a calculation engine.
check = load_workbook(FILE, data_only=False)
assert check.sheetnames == [name for name, _ in sections]
assert check.calculation.calcMode in (None, "auto")
for index, (name, fields) in enumerate(sections, 1):
    ws = check[name]
    inputs = expected_inputs[name]
    assert ws.protection.sheet
    assert {c.coordinate for row in ws for c in row if not c.protection.locked} == set(inputs)
    assert len(inputs) == len(fields) + len(supplements[name])
    dvs = {str(d.sqref): d for d in ws.data_validations.dataValidation}
    assert set(dvs) == set(expected_dv[name])
    for addr, (label, kind, fmt) in inputs.items():
        c = ws[addr]
        assert ws[f"C{c.row}"].value == label and c.value is None
        assert c.number_format == fmt and c.fill.fgColor.rgb.endswith("FFFFC0")
        if addr in dvs:
            dv = dvs[addr]
            spec = expected_dv[name][addr]
            assert dv.type == {"integer": "whole"}.get(spec["validate"], spec["validate"])
            assert dv.showErrorMessage and dv.allowBlank
            if dv.type == "list":
                assert not dv.showDropDown
                assert dv.formula1.strip('"').split(",") == spec["source"]
            if dv.type == "custom":
                assert dv.formula1 == spec["value"][1:]
                check_expression("=" + dv.formula1)
    assert any(ws[a].number_format == "@" for a in inputs)
    assert any(d.type == "date" for d in dvs.values())
    assert any(d.type in {"decimal", "whole"} for d in dvs.values())
    for row, _, formula, _, _ in calc.get(index, []):
        c = ws[f"D{row}"]
        assert c.data_type == "f" and c.value == formula and c.protection.locked
        check_expression(c.value)
    assert all(ws[a].value == text for a, text in references[name].items())
check.close()

extra_count = sum(map(len, supplements.values()))
field_count = sum(len(fields) for _, fields in sections)
notes = OUT / "NOTES.md"
notes.write_text(
    f"# Employee onboarding · review draft\n\n`{FILE.name}` contains {len(sections)} protected "
    f"section tabs, {field_count} original/brief-mapped response cells and {extra_count} "
    "optional HR review cells. Each tab includes its original template wording. Combined "
    "prompts (deposit amount, retirement election and dated acknowledgments) are split "
    "into the response cells specified by the brief.\n\n"
    "## Scope decision for review\n\nThe draft treats “text, numeric, and date inputs on "
    "every sheet” literally. Where a section lacks a number or date input, the separate "
    "**Optional HR Review** block supplies only the missing type. These blank cells are "
    "not employee requirements and do not affect calculations. Please confirm before "
    "approval whether to keep them or use only the source fields.\n\n"
    + "\n".join(f"- {name}: {', '.join(labels) if labels else 'no additions needed'}."
                for name, labels in supplements.items())
    + "\n\n## Fill-in instructions\n\nSave a separate copy per employee. Type in yellow "
    "cells, use Tab to advance and use dropdown arrows for listed choices. Leave "
    "inapplicable entries blank. Identifiers are text so initial zeros are retained. "
    "State and ZIP lists/checks use US formats; leave them blank if not applicable. "
    "For a contribution of 5%, type `5`. HR completes the processing fields.\n\n"
    "## Calculations\n\nPay equivalents use 52 weekly, 26 bi-weekly or 12 monthly "
    "periods per year. The benefits subtotal covers employee 401(k) and HSA contributions "
    "per paycheck; enter zero for no HSA. Status checks the four acknowledgment choices, "
    "not completion of the entire workbook. Day differences are calendar days from the "
    "employment start date; a negative value means before start. The mean includes only "
    "entered acknowledgment dates.\n\n"
    "## QA and approval\n\nThe reported unbalanced-expression findings do not match the "
    "Excel expressions: each function or grouping has a matching close delimiter. The "
    "salary-rate, annual 401(k) and status formulas therefore retain the brief's logic. "
    "The routing rule explicitly checks length and an exact nine-digit text round trip; "
    "it accepts leading zeros. The script checks Excel token nesting and compares saved "
    "formula text and custom rules with the intended expressions. It also checks field "
    "placement, transcription, editable scope, dropdown contents and per-tab input types. "
    "These are structural checks, not execution by Excel. Open in Excel with automatic "
    "calculation enabled and review with non-sensitive test entries before approval.\n\n"
    "Sheet protection prevents accidental edits; it is password-free and does not encrypt "
    "employee information. Keep completed copies in approved restricted HR storage.\n",
    encoding="utf-8",
)
assert FILE.stat().st_size and notes.stat().st_size
print(f"Created {FILE.name} and {notes.name}: {len(sections)} verified tabs, "
      f"{field_count} mapped fields, {extra_count} optional review inputs.")
