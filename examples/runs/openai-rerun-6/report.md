# Artificial Labor run report

Models: openai: gpt-6.2-sol (analysis), gpt-6.2-astra (code)  
LLM usage: 45 calls, 294,759 tokens, $4.3754

| Job | Feasibility | Revenue | Est. cost | Margin | Outcome | QA | Actual cost |
|---|---|---|---|---|---|---|---|
| [Sales Data Visualization](jobs/01-sales-data-visualization/) | 0.97 | $0.90 | $0.2912 | 67.6% | delivered | 1.00 | $0.3326 |
| [PDF-Word Data Entry Conversion](jobs/02-pdf-word-data-entry/) | 0.78 | $18.00 | $0.4992 | 97.2% | delivered (sample data) | 1.00 | $0.3775 |
| [Google Sheets Data Entry Cleanup](jobs/03-google-sheets-data-entry-cleanup/) | 0.87 | $11.25 | $0.2912 | 97.4% | QA failed | 0.85 | $1.1027 |
| [Astrology Event Database & Interface](jobs/05-astrology-event-database/) | 0.82 | $150.00 | $1.3520 | 99.1% | QA failed | 0.47 | $2.4438 |
| [Personal Expense Categorization & Budgeting](jobs/06-personal-expense-budgeting/) | 0.58 | $6.00 | $0.5616 | 90.6% | no bid | - | $0.0110 |
| [Excel Sheet Modification. Simple task for someone who knows excel](jobs/07-excel-csv-prefix-sort-dedupe/) | 0.98 | $10.00 | $0.1664 | 98.3% | delivered | 1.00 | $0.1079 |

## Review queue

Nothing has been sent. Read the proposal (and deliverables, if any) before bidding.

- **Sales Data Visualization**: bid 250 INR/hour x ~0.75h, delivered - [proposal](jobs/01-sales-data-visualization/proposal.md)
- **PDF-Word Data Entry Conversion**: bid 1000 INR/hour x ~2h, delivered (sample data) - [proposal](jobs/02-pdf-word-data-entry/proposal.md)
- **Google Sheets Data Entry Cleanup**: bid 1000 INR/hour x ~1.25h, QA failed - [proposal](jobs/03-google-sheets-data-entry-cleanup/proposal.md)
- **Astrology Event Database & Interface**: bid 25000 INR, QA failed - [proposal](jobs/05-astrology-event-database/proposal.md)
- **Excel Sheet Modification. Simple task for someone who knows excel**: bid 20 USD, delivered - [proposal](jobs/07-excel-csv-prefix-sort-dedupe/proposal.md)

## Details

### Sales Data Visualization
- Decision: Feasible and profitable.
- Assessment: The agent can deliver both named PNGs end-to-end with pandas and matplotlib, provided the supplied CSV supports the requested aggregation and pie chart. The brief resolves the ad's Excel-versus-CSV ambiguity and fixes the grouping, metric, output formats, and filenames. Both charts can use the same product-level totals, with QA checks for 10 products, reconciliation to the source revenue total, and agreement between the plotted values and the aggregation. A pie legend and horizontal bars reduce label crowding. The token estimate covers file preview, a complete script, one execution round trip, QA, and a minor revision.
- Bid: 250 INR/hour x ~0.75h (~$2.25)
- Execution: succeeded (1 attempt(s), 26.9s) 
- Outputs: `outputs/NOTES.md`, `outputs/revenue_by_product_bar.png`, `outputs/revenue_by_product_pie.png`
- QA: pass (1.00) - Accept as delivered. Both required PNGs show revenue grouped by individual product, include all 10 products, and reconcile to 120,822.94.
- Automated checks (`checks.py`): 3 passed, 5 failed
  - [x] Pie chart delivered as revenue_by_product_pie.png - The file decodes as a 2160 × 1260 PNG and shows revenue share by product in a doughnut-style pie chart.
  - [x] Bar graph delivered as revenue_by_product_bar.png - The file decodes as a 2160 × 1260 PNG and shows horizontal bars ranked by product revenue.
  - [x] Pie chart slices sum to total revenue - The ten legend amounts sum to 120,822.94, matching the source total shown at the center. The script checks each wedge angle against its product's share. Displayed percentages sum to 99.9% because they are rounded to one decimal place.
  - [x] Bar chart values match product-level revenue aggregations - All ten displayed bar values match the sums of the CSV revenue field grouped by product_name.
  - [x] All 10 products are represented in both charts - The pie chart has ten distinct slices with matching legend entries, and the bar chart has ten distinct bars.
  - [x] Labels are readable and accurate - Product names match the CSV and are legible in the pie legend and on the bar chart. Revenue annotations are also legible.

### PDF-Word Data Entry Conversion
- Decision: Feasible and profitable.
- Assessment: The agent can deliver a typical small batch end-to-end if the PDFs contain extractable text, the Word files are .docx, and the source-to-column mapping is clear. It can demonstrate the workflow on sample data now; actual delivery requires the source files and Excel template. It can populate the template without changing its column order or existing formatting, then reconcile row counts and field values against the source and flag ambiguous entries rather than guessing. Automated checks can catch many transcription and formatting errors but cannot guarantee an error-free result on poorly extracted documents. The estimates cover one initial small batch, including sample setup, a run on client files, and QA with one retry; they do not cover the open-ended recurring engagement.
- Bid: 1000 INR/hour x ~2h (~$24.00)
- Execution: succeeded (1 attempt(s), 36.8s) 
- Inputs: synthetic sample data in `sample/inputs/` (`06A_Counter_Vouchers.pdf`, `06A_Desk_Addendum.docx`, `Branch_Expense_Entry_Template.xlsx`)
- Outputs: `outputs/Branch_Expense_Entry_Template_Completed.xlsx`, `outputs/NOTES.md`
- QA: pass (1.00) - Accept the sample delivery as is. The completed Excel template reconciles to 15 distinct vouchers totaling INR 19,063.50 after one identical repeat was removed. The script can be rerun without edits for batches that use the same source structure. Compatibility with unseen layouts, deadline performance, and communication responsiveness cannot be verified from this sample and were not scored.
- Automated checks (`checks.py`): 5 passed, 12 failed
  - [x] Completed Excel workbook - The delivered .xlsx opened successfully. NOTES.md is supplementary.
  - [x] Template sheet and exact column order - The 'Expense Register' sheet retains all nine template headers in their original order.
  - [x] Source-to-register row count - Nine PDF entries plus seven DOCX entries minus one identical repeat yield 15 data rows. The workbook reports 16 rows including the header.
  - [x] Voucher coverage and uniqueness - The batch covers BV-26-0317 through BV-26-0331. BV-26-0325 matches across both sources and is counted once. BV-26-0331 is beyond the displayed preview, not missing from the reported row count.
  - [x] Source fidelity: Voucher ID - Visible IDs match the sources; the script writes IDs directly and checks them after reopening the workbook.
  - [x] Source fidelity: Expense Date - Mixed date formats are converted to Excel dates; slash dates are interpreted as day/month/year.
  - [x] Source fidelity: Branch - The case-only variant 'copper square' is standardized to 'Copper Square', as spelled elsewhere in the source.
  - [x] Source fidelity: Supplier - Visible supplier names match the sources, with no supplier correction reported.
  - [x] Source fidelity: Description - Visible descriptions match the sources, including punctuation and quantities.
  - [x] Source fidelity: Category - 'Stationrey' is corrected to 'Stationery', the category used elsewhere for the same item.
  - [x] Source fidelity: Amount (INR) - Currency prefixes and grouping separators are removed without changing the amounts; Excel stores the values as numbers.
  - [x] Source fidelity: Payment Mode - 'Bank transfer' is standardized to 'Bank Transfer' without changing the payment method.
  - [x] Source fidelity: Remarks - Visible remarks match the sources, and empty remarks are left blank.
  - [x] Batch expense total - The 15 distinct source vouchers sum to INR 19,063.50, matching the reconciliation note.
  - [x] Typo correction and categorical consistency - The consistency check passed, and the handover note documents the spelling and case changes.
  - [x] Analysis-ready cell formatting - The automated check confirmed uniform Excel date and INR number formats and retained template formatting.
  - [x] Formula and cell error integrity - The template requires no formulas, and the automated check found no formulas or errors in the entered data.
  - [x] Unchanged rerun on sample-compatible batches - The script discovers input files and maps columns from the template headers rather than hard-coding sample filenames or voucher rows. It requires extractable PDF text or DOCX files in the supported labelled structure and a blank matching .xlsx template.

### Google Sheets Data Entry Cleanup
- Decision: Feasible and profitable.
- Assessment: The agent can deliver an import-ready .xlsx using standard Python tools and independently verify the 25-record count, normalized dates, category subtotals, and 7439.41 grand total against the CSV. The scope is small and fixed, but date interpretation, keyword conflicts, and the count formula discrepancy require judgment. No live editing requirement is explicit. If the client requires direct edits or native comments in the existing Google Sheet rather than an import-ready workbook, the agent cannot complete that part without account access.
- Bid: 1000 INR/hour x ~1.25h (~$15.00)
- Execution: succeeded (1 attempt(s), 138.5s) 
- Outputs: `outputs/Expense Register.xlsx`, `outputs/NOTES.md`, `outputs/PopulateTemplate.gs`
- QA: fail (0.85) - 22 of 26 criteria met. The Excel register preserves all 25 source records and its totals recalculate correctly, but no populated Google Sheet was delivered. The client would still need to supply an accessible template and run the script or import the workbook. The brief also contains two conflicts: the CSV totals 7,739.40 rather than 7,439.41, and the prescribed COUNT formula returns 24 rather than 25.
- Fix rounds: 2 (QA scores 0.80 -> 0.80 -> 0.85)
- Automated checks (`checks.py`): 22 passed, 4 failed
  - [ ] Deliver one populated native Google Sheet using the client's template - An XLSX workbook and a script were delivered, but there is no verifiable populated Google Sheet or evidence that the client's template was used. No accessible template was supplied with the CSV.
  - [x] Provide one inspectable expense register - Expense Register.xlsx contains one expense-register worksheet. It is inspectable but does not replace the requested Google Sheet.
  - [x] Use the predefined columns in the specified left-to-right order - A1:F1 contains ID, Description, Amount, Date, Category, and Notes in order.
  - [x] Populate all 25 records - The workbook contains 25 populated record rows.
  - [x] Preserve each source ID exactly once as an integer - All 25 source IDs are present and unique.
  - [x] Preserve source descriptions - All descriptions match the CSV by ID.
  - [x] Preserve source amounts as numeric values - All amounts match the CSV by ID; none were changed to force the benchmark.
  - [x] Preserve source dates during normalization - All 25 normalized dates match their source entries.
  - [x] Preserve source notes - All notes match the CSV by ID.
  - [ ] Display amounts in a consistent two-decimal currency format - The workbook uses a consistent two-decimal numeric format, but not a currency format. The source does not identify the transaction currency.
  - [x] Display all dates as YYYY-MM-DD - All 25 date cells use the yyyy-mm-dd display format.
  - [x] Categorize all 25 records using the predefined rules - All records were assigned to predefined categories that match the rules.
  - [x] Flag unclear entries with cell comments - The Excel workbook comments flag the overlapping category matches for IDs 5, 7, and 20. The Apps Script would create cell notes rather than Google Sheets discussion comments.
  - [x] Label the five summary values clearly - All five formulas have the specified adjacent labels.
  - [x] Use the specified SUM formula in H2 - H2 contains =SUM(C:C).
  - [ ] Use the exact prescribed record-count formula in H3 - H3 uses =COUNT(A:A) instead of =COUNT(A:A)-1. The change is documented and avoids subtracting a text header that COUNT already excludes.
  - [x] Use the specified Office Supplies SUMIF in H5
  - [x] Use the specified Travel & Transport SUMIF in H6
  - [x] Use the specified Technology SUMIF in H7
  - [x] Verify that the SUM agrees with the supplied amounts - H2 recalculates to 7,739.40, matching the CSV.
  - [ ] Meet the stated manual total of 7,439.41 - The source total is 299.99 higher than the benchmark. The discrepancy is documented and requires client confirmation or corrected source data.
  - [x] Show a record count of 25 - H3 recalculates to 25. The exact formula in the brief would return 24.
  - [x] Verify the Office Supplies subtotal against the categorized source rows - H5 recalculates to 302.39.
  - [x] Verify the Travel & Transport subtotal against the categorized source rows - H6 recalculates to 122.67.
  - [x] Verify the Technology subtotal against the categorized source rows - H7 recalculates to 984.96.
  - [x] Provide an organized register layout requiring no reformatting - The Excel register has a visible, continuous data block with no merged data fields or literal cell errors. This verifies the workbook layout only, not a native Google Sheet.

### Astrology Event Database & Interface
- Decision: Feasible and profitable.
- Assessment: Yes for a handoff-ready package, provided acceptance testing can run against an actual PHP and MySQL stack. The brief defines the schema, pages, exports, and acceptance checks well enough to start with sample data and rerun the import on the supplied CSV. The agent can produce the SQL, HTML and JavaScript pages, small PHP backend, ER diagram, seed script, CSV export, and migration notes. End-to-end QA should verify a fresh MySQL import, all 30 seed events, foreign-key enforcement, CRUD over HTTP, and combined filters with stable chronological ordering. Deployment to the client's host is not specified; if required, the client must perform it or provide an appropriate test environment. The token estimate includes separate implementation, data-validation, and integration rounds plus retries and final QA.
- Bid: 25000 INR (~$300.00)
- Execution: succeeded (1 attempt(s), 115.6s) 
- Outputs: `outputs/NOTES.md`, `outputs/db-config.example.php`, `outputs/erd.svg`, `outputs/events.pg.sql`, `outputs/events.sql`, `outputs/events.sqlite.sql`, `outputs/events_export.csv`, `outputs/migration_notes.md`, `outputs/public/api.php`, `outputs/public/atlas.js`, `outputs/public/index.html`, `outputs/public/search.html`, `outputs/public/style.css`, `outputs/seed.py`
- QA: fail (0.47) - Not accepted as delivered: 7 of 15 criteria are verified. The requested artifacts are present, and the data fidelity and SQLite checks passed. The required native MySQL import and connected interface behavior remain unverified.
- Fix rounds: 2 (QA scores 0.47 -> 0.47 -> 0.47)
- Automated checks (`checks.py`): 7 passed, 8 failed
  - [x] Normalized MySQL schema, keys, and indexes - The DDL contains all four required tables and columns, four primary keys, the three event foreign keys plus the ruling-planet foreign key, and indexes led by each required column.
  - [x] Entity-relationship diagram - The delivered SVG is parseable and shows all four entities, their keys, and the four relationships.
  - [x] CSV dump format and source fidelity - The export has 30 unique event IDs and matches all 270 source field values. Unknown times are represented as blanks and remain distinct from midnight.
  - [x] Reproducible seed script - Running seed.py regenerated a matching MySQL snapshot and a source-equivalent CSV.
  - [x] PostgreSQL and SQLite migration instructions - The notes provide import commands, reference both delivered SQL snapshots, and explain how to preserve IDs, handle NULLs, and check integrity.
  - [x] SQLite migration snapshot preserves source events - The SQLite snapshot was executed and matched all 30 source events and all 270 field values.
  - [x] Plain HTML pages and shared-host-compatible assets - Both requested HTML pages are present with the specified form fields and filters, local CSS, vanilla JavaScript, and a configurable PHP/PDO MySQL helper. This verifies the delivery format, not live operation.
  - [ ] events.sql imports cleanly into a fresh MySQL database - The requested file is present with MySQL DDL and seed statements, but a fresh native import was not verified because mysqld was unavailable.
  - [ ] All 30 seed events are queryable in MySQL with correct values - The CSV and SQLite checks confirm data fidelity, but no native MySQL query results were obtained.
  - [ ] All 22 required event categories are available from the MySQL lookup - The seed SQL lists all 22 categories, but the live MySQL lookup was not verified.
  - [ ] MySQL enforces the foreign-key constraints - The constraints are declared in the InnoDB DDL. SQLite enforcement evidence does not establish MySQL enforcement.
  - [ ] Search returns without timeouts on a modest shared-host stack - The code uses indexes and caps each query at 51 rows, but no response-time measurement was obtained on a representative PHP/MySQL stack.
  - [ ] The HTML category dropdown returns correctly filtered rows in chronological order - The client and query code are present, but the connected HTML-to-MySQL search was not exercised.
  - [ ] The HTML date-range filter includes both endpoints and combines correctly with category - The query implements inclusive bounds and combines the filters, but no end-to-end results verified that behavior.
  - [ ] The connected HTML interface supports creating, reading, editing, and deleting events - The form and API handlers are present, but no live create, read, edit, or delete operation was verified against MySQL.

### Personal Expense Categorization & Budgeting
- Decision: Feasibility 0.58 is below threshold 0.60.; Blocker: The agent cannot access or edit the client's live Google Sheet.; Blocker: The agent cannot reliably perform the required daily categorization and upkeep. A client-imported workbook can demonstrate the reporting but does not fulfill the recurring service.
- Assessment: Not deliverable end-to-end as posted. The agent can start on realistic sample data and build an importable workbook with category rules, weekly and monthly summaries, budget comparisons, overspending flags, and a written formula guide. A client export is needed later to validate the layout and classification rules against real receipts, but it is not needed to start. Totals and alert thresholds are readily testable; ambiguous categories require review. The estimates cover initial setup and QA only, including an execution retry. A human operator would also need roughly 5–15 minutes per day at low transaction volume, with no defined end date.
- Bid: 250 INR/hour x ~5h (~$15.00)

### Excel Sheet Modification. Simple task for someone who knows excel
- Decision: Feasible and profitable.
- Assessment: The agent can deliver this end-to-end with Python's standard CSV tools. The source file is listed as attached, and the scope is one 13-row input and one output, handles_cleaned.csv. Read all fields as text, normalize the handle prefix to exactly one @, remove exact full-row duplicates, and stably sort whole rows by handle length. Re-read the output to verify the unchanged header and column order, the expected 11 data rows, prefix and sort rules, and exact preservation of all non-handle field values. The token estimate covers one execution round trip with file inspection, a complete script, and QA.
- Bid: 20 USD (~$20.00)
- Execution: succeeded (1 attempt(s), 13.1s) 
- Outputs: `outputs/NOTES.md`, `outputs/handles_cleaned.csv`
- QA: pass (1.00) - Accept as delivered. The cleaned CSV meets all six acceptance criteria.
- Automated checks (`checks.py`): 5 passed, 1 failed
  - [x] Deliver one cleaned CSV named handles_cleaned.csv - The requested CSV is present. NOTES.md is an allowed handover note, not an additional deliverable.
  - [x] Every handle starts with exactly one @ - All 11 handles have exactly one leading @.
  - [x] Remove duplicate rows after prefixing - Two duplicate rows were removed from 13 input rows, leaving 11 unique rows.
  - [x] Sort entire rows by handle length, shortest first - Handle lengths are nondecreasing: 3, 4, 4, 4, 9, 11, 12, 12, 14, 14, 20.
  - [x] Keep accompanying fields aligned and preserve special characters - All 11 complete records match the corresponding prefixed source records field-for-field, including punctuation and Unicode characters.
  - [x] Preserve the input header and column structure - The five-column header is unchanged, and every data row has five fields.
