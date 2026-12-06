# Employee onboarding · review draft

`Employee Onboarding Form - Draft.xlsx` contains 8 protected section tabs, 57 original/brief-mapped response cells and 9 optional HR review cells. Each tab includes its original template wording. Combined prompts (deposit amount, retirement election and dated acknowledgments) are split into the response cells specified by the brief.

## Scope decision for review

The draft treats “text, numeric, and date inputs on every sheet” literally. Where a section lacks a number or date input, the separate **Optional HR Review** block supplies only the missing type. These blank cells are not employee requirements and do not affect calculations. Please confirm before approval whether to keep them or use only the source fields.

- 1-Personal Info: Items to follow up.
- 2-Address: Items to follow up, Section review date.
- 3-Employment: no additions needed.
- 4-Tax Info: Section review date.
- 5-Direct Deposit: Section review date.
- 6-Benefits: Section review date.
- 7-Equipment: Items to follow up, Section review date.
- 8-Acknowledgments: Items to follow up.

## Fill-in instructions

Save a separate copy per employee. Type in yellow cells, use Tab to advance and use dropdown arrows for listed choices. Leave inapplicable entries blank. Identifiers are text so initial zeros are retained. State and ZIP lists/checks use US formats; leave them blank if not applicable. For a contribution of 5%, type `5`. HR completes the processing fields.

## Calculations

Pay equivalents use 52 weekly, 26 bi-weekly or 12 monthly periods per year. The benefits subtotal covers employee 401(k) and HSA contributions per paycheck; enter zero for no HSA. Status checks the four acknowledgment choices, not completion of the entire workbook. Day differences are calendar days from the employment start date; a negative value means before start. The mean includes only entered acknowledgment dates.

## QA and approval

The reported unbalanced-expression findings do not match the Excel expressions: each function or grouping has a matching close delimiter. The salary-rate, annual 401(k) and status formulas therefore retain the brief's logic. The routing rule explicitly checks length and an exact nine-digit text round trip; it accepts leading zeros. The script checks Excel token nesting and compares saved formula text and custom rules with the intended expressions. It also checks field placement, transcription, editable scope, dropdown contents and per-tab input types. These are structural checks, not execution by Excel. Open in Excel with automatic calculation enabled and review with non-sensitive test entries before approval.

Sheet protection prevents accidental edits; it is password-free and does not encrypt employee information. Keep completed copies in approved restricted HR storage.
