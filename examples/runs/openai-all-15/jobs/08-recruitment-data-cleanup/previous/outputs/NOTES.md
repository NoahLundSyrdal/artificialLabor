# Hiring tracker | handoff

Source: No source workbook supplied.

Processed 0 nonblank rows; retained 0; omitted 0 exact repeats. 0 rows carry review flags.

## Workbook guide
- **Hiring brief** is the printable one-page narrative. **Evidence** supports it with a stage chart and a role-level timing summary. Both are build-time snapshots.
- **Layout proposal** describes the proposed order, meanings and rules. Confirm this layout before adopting the Tracker copy; no original workbook is overwritten.
- **Tracker** has filters, controlled stage and date entry, and a calculated days-to-hire field. Amber review labels indicate a decision for the hiring team; green indicates Hired.
- **Change log** records mappings, corrections, exclusions and unresolved values. It can contain personal data: restrict access to the hiring team.

## Intake and limits
Place one Excel .xlsx/.xlsm file with one populated sheet in `./inputs/` and rerun. The first populated row must contain headers. One record is assumed to mean one application, not one unique person. Case-equivalent role/source values are consolidated; similar names alone never justify deletion. Missing values are not guessed. Ambiguous numeric date strings are held for confirmation. Optional blanks are left blank. Excel serial dates use the source workbook epoch. Use Change log to reconcile held-out values before operational use.

No client data was supplied. The workbook shows the proposed structure only; its blank table row is for entry, not an application. No client-specific findings or row-level paste-test results can be claimed until the source arrives.
