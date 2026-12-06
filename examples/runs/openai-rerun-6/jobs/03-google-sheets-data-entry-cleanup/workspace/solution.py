from pathlib import Path
from datetime import datetime
from decimal import Decimal
import csv
import json
import re

import openpyxl
import xlsxwriter


INPUT = Path("inputs/raw_data.csv")
OUT = Path("outputs")
HEADERS = ["ID", "Description", "Amount", "Date", "Category", "Notes"]
BENCHMARK = Decimal("7439.41")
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
OVERLAPS = {
    "Equipment repair": ("Facilities", "Printer maintenance is a repair rather than a purchase."),
    "Marketing materials": ("Marketing & Sales", "The brochures are for marketing."),
    "Parking fees": ("Travel & Transport", "The charge is for parking."),
}
MONEY = "#,##0.00;[Red](#,##0.00);0.00"


def category(desc, notes):
    for text in (desc, notes):
        matches = [cat for cat, words in RULES.items()
                   if any(re.search(r"\b" + re.escape(word) + r"\b", text, re.I)
                          for word in words)]
        if len(matches) == 1:
            return matches[0], ""
        if matches:
            cat, why = OVERLAPS.get(desc, ("Needs review", "Please assign a category."))
            assert cat in matches or cat == "Needs review"
            return cat, f"Review: matches {' and '.join(matches)}. {why}"
    return "Needs review", "Review: no template keyword matched."


def parsedate(s):
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%b %d %Y", "%B %d %Y",
                "%d-%b-%Y", "%d %b %Y", "%m/%d/%y", "%m/%d/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(s.strip().replace(".", ""), fmt)
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date: {s!r}")


def amount(s):
    m = re.fullmatch(r"[$₹€£]?\s*(-?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?)",
                     s.strip())
    if not m:
        raise ValueError(f"Unrecognized amount: {s!r}")
    return Decimal(m[1].replace(",", ""))


# This companion runs only if the owner later installs it in Google Sheets.
# All data is embedded; no external service, file upload or library is needed.
NATIVE = r'''
/** @OnlyCurrentDoc */
function populateExpenseTemplate() {
  const p = __PAYLOAD__;
  const lock = LockService.getDocumentLock();
  if (!lock.tryLock(5000)) throw Error('Another update is in progress.');
  try {
    const sh = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
    if (!same(sh.getRange('A1:F1').getValues()[0], p.headers))
      throw Error('Select the template tab with the specified ID through Notes headers.');
    if (sh.getMaxColumns() < 8 || sh.getMaxRows() < p.rows.length + 1)
      throw Error('The template needs at least eight columns and room for the data rows.');

    // Do not mix records with an existing register or overwrite summary content.
    const height = Math.max(sh.getLastRow(), p.rows.length + 1, 12);
    if (sh.getMaxRows() < height) throw Error('Insufficient template rows.');
    const area = sh.getRange(1,1,height,8);
    if (!area.canEdit() || area.isPartOfMerge())
      throw Error('Use an editable, unmerged template copy.');
    const old = area.getValues(), formulas = area.getFormulas(), notes = area.getNotes();
    const summary = new Map(p.summary.map(x => [x.r,x]));
    for (let i=0; i<height; ++i) {
      for (let j=0; j<8; ++j) {
        if (i===0 && j<6) continue;
        if (old[i][j]==='' && !formulas[i][j] && !notes[i][j]) continue;
        if (notes[i][j]) throw Error('Use a blank template copy; existing notes found.');
        if (i===0 && !formulas[i][j] && old[i][j]===['Summary','Value'][j-6]) continue;
        const s=summary.get(i+1);
        if (s && j===6 && !formulas[i][j] && old[i][j]===s.label) continue;
        if (s && j===7 && (formulas[i][j]===s.f ||
            (s.r===3 && formulas[i][j]==='=COUNT(A:A)-1'))) continue;
        throw Error('Existing content at row '+(i+1)+', column '+(j+1)+
                    '. Nothing written. Use an empty template copy.');
      }
    }
    const n=p.rows.length;
    const range=sh.getRange(2,1,n,6);
    range.setValues(p.rows);
    sh.getRange(2,3,n,1).setNumberFormat('#,##0.00');
    sh.getRange(2,4,n,1).setNumberFormat('yyyy-mm-dd');
    sh.getRange(2,5,n,1).setDataValidation(SpreadsheetApp.newDataValidation()
      .requireValueInList(p.categories,true).setAllowInvalid(false).build());
    p.reviews.forEach(([r,note])=>sh.getRange(r,5).setNote(note).setBackground('#fff1ca'));
    sh.getRange('G1:H1').setValues([['Summary','Value']]);
    sh.getRange('A1:H1').setBackground('#204458').setFontColor('white').setFontWeight('bold');
    p.summary.forEach(s=>{
      sh.getRange(s.r,7).setValue(s.label);
      sh.getRange(s.r,8).setFormula(s.f).setNumberFormat(s.r===3?'0':'#,##0.00');
    });
    sh.getRange('H2').setNote(p.recon);
    sh.getRange('H3').setNote(p.countNote);
    sh.getRange('G9:H12').setValues(p.audit);
    sh.getRange('H10:H12').setNumberFormat('#,##0.00');
    sh.getRange('G9:H9').setBackground('#fff1ca').setFontWeight('bold');
    [65,210,110,115,185,210,175,140].forEach((w,i)=>sh.setColumnWidth(i+1,w));
    sh.setFrozenRows(1);
    SpreadsheetApp.flush();
    const dates=sh.getRange(2,4,n,1).getDisplayValues();
    range.getValues().forEach((row,i)=>row.forEach((v,j)=>{
      if (j===3 ? dates[i][0]!==p.dates[i] : v!==p.rows[i][j])
        throw Error('Readback mismatch at row '+(i+2)+', column '+(j+1));
    }));
    p.summary.forEach(s=>{
      const cell=sh.getRange(s.r,8), v=cell.getValue();
      if (cell.getFormula()!==s.f || typeof v!=='number' || Math.abs(v-s.value)>0.000001)
        throw Error('Formula check failed at '+cell.getA1Notation());
    });
    console.log('Verified native register: '+sh.getParent().getUrl()+'#gid='+sh.getSheetId());
  } finally { lock.releaseLock(); }
}
'''


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    with INPUT.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert set(reader.fieldnames or []) >= {"entry_id", "description", "amount", "date_raw", "notes"}
        raw = list(reader)

    rows, reviews = [], {}
    for r in raw:
        cat, note = category(r["description"], r["notes"])
        rows.append([int(r["entry_id"]), r["description"], amount(r["amount"]),
                     parsedate(r["date_raw"]), cat, r["notes"]])
        if note:
            reviews[len(rows) + 1] = note
    n = len(rows)
    assert n == len(raw) == 25 and len({r[0] for r in rows}) == n
    assert all(r[4] in RULES for r in rows)
    total = sum(r[2] for r in rows)
    diff = total - BENCHMARK
    recon = (f"CSV total {total:,.2f}; brief total {BENCHMARK:,.2f}; "
             f"source minus brief {diff:+,.2f}. Source amounts retained. "
             "Please confirm the benchmark or supply corrected source entries.")
    count_note = (f"COUNT excludes the text header. =COUNT(A:A)-1 would report {n-1}, "
                  f"not the {n} numeric IDs present.")
    sums = [(2, "Total Amount", "=SUM(C:C)", total),
            (3, "Record Count", "=COUNT(A:A)", n)]
    for pos, cat, label in [(5, "Office Supplies", "Office Supplies Total"),
                            (6, "Travel & Transport", "Travel Total"),
                            (7, "Technology", "Technology Total")]:
        sums.append((pos, label, f'=SUMIF(E:E,"{cat}",C:C)',
                     sum(r[2] for r in rows if r[4] == cat)))
    audit = [["Source reconciliation", "Review needed" if diff else "Agreed"],
             ["CSV at delivery", float(total)], ["Brief benchmark", float(BENCHMARK)],
             ["CSV minus benchmark", float(diff)]]

    xlsx = OUT / "Expense Register.xlsx"
    with xlsxwriter.Workbook(str(xlsx), {"strings_to_urls": False,
                                         "strings_to_formulas": False}) as wb:
        ws = wb.add_worksheet("Expense Register")
        head = wb.add_format({"bold": True, "bg_color": "#204458", "font_color": "white"})
        alert = wb.add_format({"bg_color": "#FFF1CA", "font_color": "#704700"})
        label = wb.add_format({"bg_color": "#E3F0EE"})
        money = wb.add_format({"num_format": MONEY})
        date = wb.add_format({"num_format": "yyyy-mm-dd"})
        ws.write_row(0, 0, HEADERS + ["Summary", "Value"], head)
        ws.set_row(0, 25)
        for i, width in enumerate((8, 29, 16, 16, 25, 26, 24, 18)):
            ws.set_column(i, i, width)
        ws.freeze_panes(1, 0)
        ws.hide_gridlines(2)
        ws.autofilter(0, 0, n, 5)
        ws.data_validation(1, 4, n, 4, {"validate": "list", "source": list(RULES)})
        for i, (key, desc, amt, dt, cat, note) in enumerate(rows, 1):
            ws.set_row(i, 20)
            ws.write_number(i, 0, key)
            ws.write_string(i, 1, desc)
            ws.write_number(i, 2, float(amt), money)
            ws.write_datetime(i, 3, dt, date)
            ws.write_string(i, 4, cat, alert if i+1 in reviews else None)
            ws.write_string(i, 5, note)
            if i+1 in reviews:
                ws.write_comment(i, 4, reviews[i+1], {"author": "Data review", "width": 320})
        for pos, name, formula, value in sums:
            ws.write_string(pos-1, 6, name, label)
            ws.write_formula(pos-1, 7, formula, None if pos == 3 else money, float(value))
        ws.write_comment("H2", recon)
        ws.write_comment("H3", count_note)
        for i, (name, val) in enumerate(audit, 8):
            ws.write(i, 6, name, alert if i == 8 else label)
            ws.write(i, 7, val, alert if i == 8 else money)
        ws.set_landscape()
        ws.fit_to_pages(1, 1)
        ws.print_area(0, 0, n, 7)

    book = openpyxl.load_workbook(xlsx)
    cache = openpyxl.load_workbook(xlsx, data_only=True)
    try:
        sh = book.active
        assert sh.max_row == n+1
        assert [c.value for c in sh[1][:6]] == HEADERS
        for pos, row in enumerate(rows, 2):
            actual = [c.value for c in sh[pos][:6]]
            actual[2] = Decimal(str(actual[2]))
            assert actual == row
            assert sh[f"D{pos}"].number_format == "yyyy-mm-dd"
            assert bool(sh[f"E{pos}"].comment) == (pos in reviews)
        for pos, name, formula, val in sums:
            assert sh[f"G{pos}"].value == name and sh[f"H{pos}"].value == formula
            assert Decimal(str(cache.active[f"H{pos}"].value)) == val
    finally:
        book.close()
        cache.close()

    epoch = datetime(1899, 12, 30)
    payload = dict(headers=HEADERS, categories=list(RULES),
                   rows=[[k, d, float(a), (dt-epoch).days, c, text]
                         for k, d, a, dt, c, text in rows],
                   dates=[r[3].strftime("%Y-%m-%d") for r in rows],
                   reviews=list(reviews.items()), audit=audit,
                   summary=[dict(r=p, label=name, f=f, value=float(v))
                            for p, name, f, v in sums],
                   countNote=count_note, recon=recon)
    builder = OUT / "PopulateTemplate.gs"
    builder.write_text(NATIVE.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=True)),
                       encoding="utf-8")

    notes = OUT / "NOTES.md"
    notes.write_text(
        "# Expense register — delivery and checks\n\n"
        f"`Expense Register.xlsx` is the completed offline register ({n} rows). "
        "A live Google Sheet cannot be created or verified in this offline run: only the "
        "CSV was supplied, not an accessible template or Google account. The workbook is "
        "not a native Sheet. No link has been fabricated.\n\n"
        "## Populate the existing native template\n\n"
        "1. In Google Sheets, make a copy of the client's empty template and select its "
        "register tab. A1:F1 must read ID, Description, Amount, Date, Category, Notes. "
        "Use an empty, editable, unmerged register area with G:H available for the summary.\n"
        "2. Choose **Extensions → Apps Script**. Add a script file and paste the full text "
        "of `PopulateTemplate.gs`. Save and run `populateExpenseTemplate`. Authorize access "
        "to the current spreadsheet. The script contains the CSV-derived rows and checks "
        "the selected tab before writing. It refuses to replace existing records.\n"
        "3. Check the execution log for the verified tab URL. Share that Sheet using the "
        "client's normal permissions. If the template is unavailable, the Excel workbook "
        "can instead be uploaded to Drive and converted with **File → Save as Google Sheets**; "
        "this alternative does not verify use of the original template.\n\n"
        "## Conflicting acceptance criteria\n\n"
        f"- **Total:** {recon} H2 is the specified live SUM; the reconciliation figures "
        "are a snapshot of the supplied batch.\n"
        f"- **Record count:** {count_note} H3 therefore uses `=COUNT(A:A)`. "
        "Please confirm the corrected specification. No dummy numeric cells were added.\n\n"
        "## Data handling\n\n"
        "- Amounts remain numeric, with two decimal places and no assumed currency symbol. "
        "Dates are real date cells displayed as YYYY-MM-DD; slash-separated numeric dates "
        "with the year last are month-first, consistent with 01/17/24.\n"
        "- Categories follow description keywords, with notes as fallback. Amber cells "
        "have review comments in Excel and cell notes in the native builder (not discussion threads).\n"
        + "".join(f"  - ID {rows[pos-2][0]}: {text}\n" for pos, text in reviews.items())
        + "- The workbook was reopened to compare every record, formula text and stored formula "
        "cache with the processed input. The native builder independently checks the written "
        "rows, displayed dates and Google Sheets' calculated summary results when run.\n",
        encoding="utf-8")
    assert all(p.is_file() and p.stat().st_size for p in (xlsx, builder, notes))
    print(f"Verified {n} records | CSV {total:,.2f} | variance {diff:+,.2f} | "
          "offline register and native template builder in outputs/")


if __name__ == "__main__":
    main()
