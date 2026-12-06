# Expense register

Delivered `Expense Register.xlsx`: one populated worksheet with 25 records. No live Google Sheet or template file was available offline; the worksheet uses the specified column order and formula locations. Upload the workbook to Google Drive and open it with Google Sheets. Save as a Google Sheet if a native copy is needed.

## Checks and assumptions

- Source sum: 7,739.40. Brief target: 7,439.41. Difference (source minus target): +299.99. Please reconcile the target; no source amounts were changed.
- H3 uses `=COUNT(A:A)` to count 25 numeric IDs. The requested `-1` would undercount because the text header is already excluded.
- Dates are real date cells displayed as YYYY-MM-DD. Numeric month-first dates follow the US-style examples in the source. Amounts are numeric with two decimal places; no currency unit was specified for the expenses.
- Category matching uses description keywords first and notes as fallback. Amber category cells contain review comments on overlapping rules.
- All data rows were checked after writing, along with date formatting, formula text and cached totals. Summary formulas include all records, even when the table is filtered.

## Category decisions to review

- ID 5 — Review category: Technology and Facilities both match. Used Facilities. The expense is a repair, not an equipment purchase.
- ID 7 — Review category: Office Supplies and Marketing & Sales both match. Used Marketing & Sales. The materials are for marketing.
- ID 20 — Review category: Travel & Transport and Finance & Admin both match. Used Travel & Transport. The charge is for parking, not a bank or administrative fee.

## Category volumes

- Office Supplies: 2
- Travel & Transport: 3
- Technology: 4
- Professional Services: 3
- Facilities: 3
- Marketing & Sales: 4
- Team & HR: 4
- Finance & Admin: 2
