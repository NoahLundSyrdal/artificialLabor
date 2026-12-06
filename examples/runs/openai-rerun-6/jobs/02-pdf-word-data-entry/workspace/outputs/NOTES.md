# Expense register delivery

Open `Branch_Expense_Entry_Template_Completed.xlsx`, sheet **Expense Register**. Filter by the template headers or sum the numeric INR column. Dates are Excel dates; empty remarks are blank.

## Reconciliation

- `06A_Counter_Vouchers.pdf`: 9 source entries
- `06A_Desk_Addendum.docx`: 7 source entries
- Matching repeat entries removed: 1 (BV-26-0325)
- Delivered: 15 distinct vouchers, totalling INR 19,063.50.

Slash dates are day/month/year. Rows are ordered by expense date, then voucher ID. Only matching normalized records with the same ID are consolidated. All written field values were checked after reopening the workbook.

## Text consistency changes

- Branch: `copper square` → `Copper Square` (1 source entries)
- Category: `Stationrey` → `Stationery` (1 source entries)
- Payment Mode: `Bank transfer` → `Bank Transfer` (3 source entries)

For the next batch, replace the files in `inputs/` with a blank template and text PDFs or Word addenda using the same labelled voucher structure, then rerun the script.
