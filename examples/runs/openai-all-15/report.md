# Artificial Labor run report

Models: openai: gpt-6.2-sol (analysis), gpt-6.2-astra (code)  
LLM usage: 45 calls, 275,035 tokens, $4.5578

| Job | Feasibility | Revenue | Est. cost | Margin | Outcome | QA | Actual cost |
|---|---|---|---|---|---|---|---|
| [01-sales-data-visualization](jobs/01-sales-data-visualization/) | - | - | - | - | error | - | $0.0000 |
| [02-pdf-word-data-entry](jobs/02-pdf-word-data-entry/) | - | - | - | - | error | - | $0.0000 |
| [03-google-sheets-data-entry-cleanup](jobs/03-google-sheets-data-entry-cleanup/) | - | - | - | - | error | - | $0.0000 |
| [Excel VBA Automation Support](jobs/04-excel-vba-automation/) | 0.39 | $6.50 | $0.6240 | 90.4% | no bid | - | $0.0086 |
| [05-astrology-event-database](jobs/05-astrology-event-database/) | - | - | - | - | error | - | $0.0000 |
| [06-personal-expense-budgeting](jobs/06-personal-expense-budgeting/) | - | - | - | - | error | - | $0.0000 |
| [07-excel-csv-prefix-sort-dedupe](jobs/07-excel-csv-prefix-sort-dedupe/) | - | - | - | - | error | - | $0.0000 |
| [Recruitment Data Cleanup & Insights](jobs/08-recruitment-data-cleanup/) | 0.84 | $60.00 | $0.5616 | 99.1% | QA failed | 0.38 | $2.5227 |
| [Word Docs to Excel Workbook](jobs/09-word-docs-to-excel-workbook/) | 0.87 | $5.00 | $0.5824 | 88.3% | delivered | 1.00 | $1.7638 |
| [Excel Spreadsheet Dashboard](jobs/10-excel-spreadsheet-dashboard/) | 0.72 | $444.50 | $0.9360 | 99.8% | no bid | - | $0.0137 |
| [URLS to PDFS](jobs/11-urls-to-pdfs/) | 0.68 | $83.82 | $0.8736 | 99.0% | no bid | - | $0.0110 |
| [Google Sheets Data Validation + INDIRECT expert – 10-minute fix](jobs/12-google-sheets-indirect-validation/) | 0.76 | - | $0.1352 | - | no bid | - | $0.0083 |
| [Data Entry from Handwritten Notesl](jobs/13-handwritten-notes-data-entry/) | 0.59 | $10.00 | $0.4992 | 95.0% | no bid | - | $0.0106 |
| [PDF Text Data Entry](jobs/14-pdf-text-data-entry/) | 0.78 | $150.00 | $0.4992 | 99.7% | delivered (sample data) | 1.00 | $0.2053 |
| [Fixed-Bid Research Project: Estimate Annual Golf Playable Hours Using Historical Weather Data (Chicago + Additional Cities)](jobs/15-golf-playable-hours-research/) | 0.79 | - | $1.7680 | - | no bid | - | $0.0139 |

## Review queue

Nothing has been sent. Read the proposal (and deliverables, if any) before bidding.

- **Recruitment Data Cleanup & Insights**: bid 20 USD/hour x ~4h, QA failed - [proposal](jobs/08-recruitment-data-cleanup/proposal.md)
- **Word Docs to Excel Workbook**: bid 17.5 USD, delivered - [proposal](jobs/09-word-docs-to-excel-workbook/proposal.md)
- **PDF Text Data Entry**: bid 25000 INR, delivered (sample data) - [proposal](jobs/14-pdf-text-data-entry/proposal.md)

## Details

### 01-sales-data-visualization
- Error: `BadRequestError: Error code: 400 - Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead.`

### 02-pdf-word-data-entry
- Error: `BadRequestError: Error code: 400 - Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead.`

### 03-google-sheets-data-entry-cleanup
- Error: `BadRequestError: Error code: 400 - Unsupported parameter: 'max_tokens' is not supported with this model. Use 'max_completion_tokens' instead.`

### Excel VBA Automation Support
- Decision: Feasibility 0.39 is below threshold 0.60.; Blocker: The available environment cannot run Excel VBA. Python can generate workbook sheets and draft VBA source, but openpyxl cannot compile that source into a new VBA project or test the macros in desktop Excel. Delivering a verified, ready-to-run workbook requires an Excel-capable build and test step outside the agent's current toolset.
- Assessment: Not reliably deliverable end-to-end with the current tools. The agent can start on realistic sample data, draft the VBA, and check the expected transformations independently in Python. Representative inputs, cleaning rules, and an example report are needed to match the real workflow, but their absence does not prevent a prototype. The token estimate covers prototyping, script revisions, and Python-side QA; it does not substitute for running the final workbook in Excel.
- Bid: 20 AUD (~$13.00)

### 05-astrology-event-database
- Error: `BadRequestError: Error code: 400 - Unsupported value: 'temperature' does not support 0.0 with this model. Only the default (1) value is supported.`

### 06-personal-expense-budgeting
- Error: `BadRequestError: Error code: 400 - Unsupported value: 'temperature' does not support 0.0 with this model. Only the default (1) value is supported.`

### 07-excel-csv-prefix-sort-dedupe
- Error: `BadRequestError: Error code: 400 - Unsupported value: 'temperature' does not support 0.0 with this model. Only the default (1) value is supported.`

### Recruitment Data Cleanup & Insights
- Decision: Feasible and profitable.
- Assessment: Deliverable end-to-end under the stated scope. The agent can prototype the workbook on realistic sample data now, then inspect the actual tracker, propose any layout changes before applying them, and finalize the cleaned tracker, charts, 1–2 page insight summary, and change log once the source arrives. Programmatic QA can reconcile row counts, check date types and stage labels, and confirm that chart totals match the tracker. The token estimate covers a prototype round, a source-data cleanup and reporting round, and a QA and revision pass.
- Bid: 20 USD/hour x ~4h (~$80.00)
- Execution: succeeded (1 attempt(s), 96.8s) 
- Outputs: `outputs/Hiring Tracker.xlsx`, `outputs/NOTES.md`
- QA: fail (0.38) - The workbook is a formatted intake template, not a completed recruitment cleanup. No source tracker was supplied, and no candidate records or findings were invented. The layout proposal and formatting are usable, but the cleaned tracker, source-backed analysis, and detailed change log are missing. Obtain the original tracker and confirm the proposed layout before migrating the data.
- Fix rounds: 2 (QA scores 0.38 -> 0.38 -> 0.38)
- Automated checks (`checks.py`): 8 passed, 13 failed
  - [x] One clearly labeled Excel workbook - Hiring Tracker.xlsx contains five clearly labeled worksheets. NOTES.md is an allowed handover note.
  - [ ] Source workbook available for the whole-sheet audit - No client input workbook was supplied.
  - [x] Analysis-ready field layout and unique headers - The template has 14 unique headers covering candidate details, stages, dates, and review fields.
  - [ ] Cleaned application records delivered - The tracker has headers and a formula template row, but no application records.
  - [ ] Source-to-cleaned row counts reconcile - The reported zero rows reflect missing input, not reconciliation against the client's tracker.
  - [ ] Candidate field values trace to the source or documented corrections - The Source row field is present, but there are no populated records or corrections to trace.
  - [ ] Duplicate applications identified and resolved - The script contains duplicate-handling logic, but no client records were checked.
  - [ ] Candidate details, names, stages, and missing values standardized - The workbook defines rules and stage labels, but no source values were standardized or flagged.
  - [ ] Dates standardized as native Excel dates and checked for chronology - Date formatting and validation rules are present, but no populated dates or sequences were verified.
  - [x] Improved field layout proposed before source migration - The Layout proposal sheet documents the proposed fields and handling rules. No source migration occurred.
  - [x] Navigable filters cover the tracker - The filterable Excel table covers the full delivered template range, A1:N2.
  - [x] Tidy, formatted header row - The tracker has a styled header and frozen panes.
  - [x] Conditional highlights are configured - Rules cover the Stage and Review status columns below the header.
  - [ ] Populated data can be pasted into a fresh workbook without validation errors - Validation rules exist, but there were no application rows to paste or test.
  - [ ] Derived hiring intervals agree with underlying dates - A days-to-hire formula is present, but no date pairs were available to verify its results.
  - [x] Short narrative included in the workbook - Hiring brief is a 183-word narrative configured to print on one page. This meets the format criterion, not the findings criterion.
  - [ ] Plain-English findings on key patterns, bottlenecks, and quick wins - The brief gives general guidance and correctly states that no client-specific findings can be drawn.
  - [x] Pivot tables or charts on a separate worksheet - Evidence contains one Excel chart. Its inputs are blank, so it does not yet support findings.
  - [ ] Supporting category totals reconcile to tracker records - There are no populated category totals or tracker records to compare.
  - [ ] Clear, detailed list of changes made - The Change log documents only that no source was supplied; no record-level changes were made.
  - [ ] Documented whole-source data quality audit - No source sheet was available to audit for type mismatches, duplicates, missing values, or inconsistent naming.

### Word Docs to Excel Workbook
- Decision: Feasible and profitable.
- Assessment: Technically deliverable end-to-end as a draft and revised .xlsx. The listed Markdown source can be compared against the generated workbook for wording and field coverage, and the detailed brief gives enough information to start immediately. openpyxl can build all eight sheets, preserve the required cell references, and apply formatting, validation, and protection. Reopening the workbook supports automated checks of formulas, validation ranges, and locked cells. openpyxl does not calculate formulas, so the agent should test expected results with synthetic inputs and use a compatible spreadsheet engine for runtime checks if available; otherwise, confirm recalculation and dropdown behavior during client review.
- Bid: 17.5 USD (~$17.50)
- Execution: succeeded (1 attempt(s), 178.3s) 
- Outputs: `outputs/Employee Onboarding Form - Draft.xlsx`, `outputs/NOTES.md`
- QA: pass (1.00) - Accept as the requested review draft. The workbook delivers the eight protected sections, preserves the source form, and includes the requested validation and calculations. Before final sign-off, test representative entries in Excel and confirm whether to retain the optional HR fields.
- Fix rounds: 2 (QA scores 0.88 -> 0.88 -> 1.00)
- Automated checks (`checks.py`): 49 passed, 11 failed
  - [x] Single multi-sheet .xlsx workbook submitted as a review draft - Employee Onboarding Form - Draft.xlsx is present. NOTES.md is an allowed handover note; final revisions depend on client feedback.
  - [x] Eight worksheets organized by source section and named as specified - The eight tabs match the names and order in brief.json. HR Use Only remains within the Acknowledgments tab.
  - [x] All source fields, headings, wording, and instructions are preserved - All 57 brief-mapped fields are present. The original wording is retained on the corresponding sheets, and combined prompts are split into inputs as specified. No employee data was fabricated.
  - [x] Every sheet supports text, numeric, and date entry - The workbook supplies all three input types on each tab. Nine blank, clearly labeled optional HR fields supply types absent from the source sections without affecting calculations.
  - [x] Specified dropdowns and input validation are configured correctly - The saved rules match the specified lists and input types. The reported custom-rule errors are not supported by the expressions shown: the phone and ZIP rules test valid alternative formats, and the routing rule requires exactly nine digits while preserving leading zeros.
  - [x] Specified formulas and updating subtotal, average, and date differences are correct - The three pay rates, annual 401(k) contribution, and status formulas match the brief. The added formulas calculate the benefits subtotal, elapsed days to processing, and mean elapsed days for entered acknowledgments. The displayed formulas have valid argument structures and guard against incomplete inputs. This is a review of the saved formulas, not a live Excel test.
  - [x] All sheets are protected with only designated inputs unlocked - Protection is enabled on all eight sheets. The mapped and optional inputs are editable; formula cells and the layout are locked.
  - [x] Consistent professional formatting and clear fill-in guidance - Dark blue headers, bold left-aligned labels, bordered yellow inputs, and gray formula cells distinguish entry areas from calculated results. In-sheet hints explain what to enter.

### Excel Spreadsheet Dashboard
- Decision: Job is already awarded.
- Assessment: Likely deliverable at acceptable quality if the client agrees to macro-free filter controls and uses a compatible Excel version. The agent can prototype both sheets on realistic sample data, use an Excel Table to extend source references as rows are appended, and drive summaries and charts from the selected dates. It can then adapt the workbook to the real export and mockup; those files are needed for final acceptance, not to start. Literal per-entry buttons and final Excel behavior remain unverified, so the agent should not promise exact interaction parity before confirming the controls and testing in Excel.
- Bid: 350 GBP (~$444.50)

### URLS to PDFS
- Decision: Job is already awarded.; Blocker: End-to-end capture requires outbound access to the target sites and a headless browser with desktop rendering and PDF export. Neither capability is confirmed in the stated Python runtime.; Blocker: The agent can automate structural checks but cannot independently perform the visual portion of the required 10-PDF spot check without rendered previews it can inspect or a human reviewer.
- Assessment: The agent can start with sample URLs and automate naming, manifest and error-report generation, PDF merging in input order, and structural QA. Acceptable end-to-end delivery is conditional on confirming headless browser access, testing representative live URLs, and arranging visual review. Automated checks can validate file counts, page order, and extracted text, but cannot establish that the printed pages are unclipped and readable. The token estimate covers a pilot, rendering and naming fixes, a batch run with retries, and final QA. The £66 fixed budget is tight if the URLs span several site templates.
- Bid: 66 GBP (~$83.82)

### Google Sheets Data Validation + INDIRECT expert – 10-minute fix
- Decision: Job is already awarded.; No usable budget in the ad (or unknown currency).
- Assessment: The agent can deliver a brief, usable workaround by resolving each row's named range in helper cells and pointing the dropdown rule at those cells. It can start with sample names and explicit cell assumptions; no file or account access is required for the requested instructions. Python cannot verify Google Sheets' current validation behavior or how a rule carries down in the live template, so the client would need to confirm those details.

### Data Entry from Handwritten Notesl
- Decision: Feasibility 0.59 is below threshold 0.60.
- Assessment: Conditionally deliverable for a small batch of readable images. The agent can demonstrate the table style, comments, and change log on sample data now, then transcribe the supplied images and create the .docx directly with Python. Acceptable quality depends on a full visual comparison against the notes and a batch update cadence agreed with the client. The estimates assume about five moderately dense, mostly legible pages and include document generation, a spot-check batch, a second transcription pass, and one revision. Confirm the page count and review representative images before accepting the fixed price.
- Bid: 20 USD (~$20.00)

### PDF Text Data Entry
- Decision: Feasible and profitable.
- Assessment: Likely deliverable end-to-end if the PDFs have intact text layers and straightforward reading order. The agent can build and test the pipeline on sample PDFs now, then extract text page by page from the client files, write one matching UTF-8 TXT per PDF, and check file counts, filenames, blank pages, suspicious characters, and possible omissions using a second extraction method. QA should preserve source typos rather than silently correct them. The estimates assume about 20 PDFs totaling 100 mostly single-column pages and cover a sample run, a production run, and QA with a retry. Confirm page count, text-layer quality, and deadline before committing to a fixed price.
- Bid: 25000 INR (~$300.00)
- Execution: succeeded (1 attempt(s), 21.7s) 
- Inputs: synthetic sample data in `sample/inputs/` (`Exchange Notice (desk copy).pdf`, `MBR Handover 02.pdf`, `Reading room - planning note.pdf`)
- Outputs: `outputs/Exchange Notice (desk copy).txt`, `outputs/MBR Handover 02.txt`, `outputs/NOTES.md`, `outputs/Reading room - planning note.txt`
- QA: pass (1.00) - Accept the sample delivery as is. All three required TXT files are present, correctly named, and verified against the supplied samples. Turnaround cannot be assessed because no deadline or delivery timestamps were provided, so it is not scored.
- Automated checks (`checks.py`): 2 passed, 2 failed
  - [x] One TXT file per supplied PDF - All three sample PDFs have a corresponding TXT file. NOTES.md is an allowed handover note, not a deliverable.
  - [x] Original filenames with only the extension changed to .txt - All three TXT filenames match their source PDFs exactly apart from the extension.
  - [x] Plain text with no added formatting - All three TXT files decode as plain text without binary controls. No page labels or other formatting were added.
  - [x] Verbatim transcription without introduced typos or missing lines - All 444 words across four pages match in order. The transcription preserves the source spelling “adress,” the blank receipt-number field, and the repeated spare-key line.
  - [x] Double-check the transcriptions - The script compares two independent text extractions page by page and checks the saved files. The delivered text also passed the automated source comparison. These are automated checks, not a visual proofread.
  - [x] Reusable on the client's text-only PDFs without code changes - The script discovers PDFs and derives TXT filenames dynamically; it does not hard-code the samples. It flags extraction disagreements for review. The client's real PDFs have not been supplied or tested.

### Fixed-Bid Research Project: Estimate Annual Golf Playable Hours Using Historical Weather Data (Chicago + Additional Cities)
- Decision: No usable budget in the ad (or unknown currency).
- Assessment: The agent can likely deliver the Chicago scope within two weeks if it confirms public hourly data access and acceptable station coverage early. Python can handle ingestion, daylight calculations, scenario rules, and aggregation; openpyxl and document-generation tools can produce the workbook and summaries without client account access. Once the station and scenario rules are fixed, the calculation is reproducible and supports automated checks for data coverage, scenario ordering, and reconciliation to annual totals. The main judgment call is what counts as playable, not how to compute it. The estimates cover Chicago only and include multiple execution rounds for source evaluation, methodology, workbook and report generation, and QA. Additional cities are separately scoped.
