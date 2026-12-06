# Cleaned handles CSV

Processed 13 data rows; removed 2 duplicate rows; saved 11 rows to outputs/handles_cleaned.csv.

Each handle has exactly one leading `@`. Duplicates were matched on all columns after prefixing, retaining the first occurrence. Rows are sorted by handle length in Unicode code points, with input order retained for equal lengths. The original header and all non-handle field values are unchanged.

To use the result in Excel, import `handles_cleaned.csv` via Data → From Text/CSV. Select UTF-8 and a comma delimiter; import columns as text to avoid automatic value conversions.
