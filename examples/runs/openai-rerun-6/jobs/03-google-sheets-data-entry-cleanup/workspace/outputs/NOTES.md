# Expense register — delivery and checks

`Expense Register.xlsx` is the completed offline register (25 rows). A live Google Sheet cannot be created or verified in this offline run: only the CSV was supplied, not an accessible template or Google account. The workbook is not a native Sheet. No link has been fabricated.

## Populate the existing native template

1. In Google Sheets, make a copy of the client's empty template and select its register tab. A1:F1 must read ID, Description, Amount, Date, Category, Notes. Use an empty, editable, unmerged register area with G:H available for the summary.
2. Choose **Extensions → Apps Script**. Add a script file and paste the full text of `PopulateTemplate.gs`. Save and run `populateExpenseTemplate`. Authorize access to the current spreadsheet. The script contains the CSV-derived rows and checks the selected tab before writing. It refuses to replace existing records.
3. Check the execution log for the verified tab URL. Share that Sheet using the client's normal permissions. If the template is unavailable, the Excel workbook can instead be uploaded to Drive and converted with **File → Save as Google Sheets**; this alternative does not verify use of the original template.

## Conflicting acceptance criteria

- **Total:** CSV total 7,739.40; brief total 7,439.41; source minus brief +299.99. Source amounts retained. Please confirm the benchmark or supply corrected source entries. H2 is the specified live SUM; the reconciliation figures are a snapshot of the supplied batch.
- **Record count:** COUNT excludes the text header. =COUNT(A:A)-1 would report 24, not the 25 numeric IDs present. H3 therefore uses `=COUNT(A:A)`. Please confirm the corrected specification. No dummy numeric cells were added.

## Data handling

- Amounts remain numeric, with two decimal places and no assumed currency symbol. Dates are real date cells displayed as YYYY-MM-DD; slash-separated numeric dates with the year last are month-first, consistent with 01/17/24.
- Categories follow description keywords, with notes as fallback. Amber cells have review comments in Excel and cell notes in the native builder (not discussion threads).
  - ID 5: Review: matches Technology and Facilities. Printer maintenance is a repair rather than a purchase.
  - ID 7: Review: matches Office Supplies and Marketing & Sales. The brochures are for marketing.
  - ID 20: Review: matches Travel & Transport and Finance & Admin. The charge is for parking.
- The workbook was reopened to compare every record, formula text and stored formula cache with the processed input. The native builder independently checks the written rows, displayed dates and Google Sheets' calculated summary results when run.
