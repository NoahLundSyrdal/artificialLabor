import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from openpyxl import load_workbook
import os
import re

def check_deliverables():
    # Load input and output files
    input_file = './inputs/hiring_tracker.xlsx'
    output_file = './outputs/hiring_tracker_cleaned.xlsx'

    try:
        input_df = pd.read_excel(input_file, sheet_name='Sheet1')
    except Exception as e:
        print(f"FAIL: Load input file - {e}")
        return

    try:
        output_df = pd.read_excel(output_file, sheet_name='Cleaned Data')
    except Exception as e:
        print(f"FAIL: Load output file - {e}")
        return

    # Check 1: Cleaned and restructured Excel file with standardized dates, names, and stage labels
    try:
        # Check for standardized dates
        date_cols = ['Application Date', 'Last Updated']
        for col in date_cols:
            if not pd.api.types.is_datetime64_any_dtype(output_df[col]):
                print(f"FAIL: Standardized dates - {col} is not in datetime format")
                break
        else:
            print("PASS: Standardized dates - All date columns are in datetime format")

        # Check for standardized names
        name_col = 'Candidate Name'
        if not output_df[name_col].str.isalpha().all():
            print(f"FAIL: Standardized names - {name_col} contains non-alphabetic characters")
        else:
            print("PASS: Standardized names - All names are in alphabetic format")

        # Check for standardized stage labels
        stage_col = 'Stage'
        if not output_df[stage_col].str.istitle().all():
            print(f"FAIL: Standardized stage labels - {stage_col} contains non-title case labels")
        else:
            print("PASS: Standardized stage labels - All stage labels are in title case")
    except Exception as e:
        print(f"FAIL: Standardized dates, names, and stage labels - {e}")

    # Check 2: Intuitive formatting (filters, conditional highlights, tidy header row)
    try:
        wb = load_workbook(output_file)
        ws = wb['Cleaned Data']

        # Check for filters
        if not ws.auto_filter:
            print("FAIL: Intuitive formatting - No filters found")
        else:
            print("PASS: Intuitive formatting - Filters are applied")

        # Check for conditional highlights
        conditional_formats = ws.conditional_formatting
        if not conditional_formats:
            print("FAIL: Intuitive formatting - No conditional highlights found")
        else:
            print("PASS: Intuitive formatting - Conditional highlights are applied")

        # Check for tidy header row
        header_row = [cell.value for cell in ws[1]]
        if not all(isinstance(cell, str) and cell.strip() for cell in header_row):
            print("FAIL: Intuitive formatting - Header row is not tidy")
        else:
            print("PASS: Intuitive formatting - Header row is tidy")
    except Exception as e:
        print(f"FAIL: Intuitive formatting - {e}")

    # Check 3: Short narrative summary (1–2 pages) outlining key patterns, bottlenecks, and quick wins
    try:
        # Check for the existence of the narrative summary
        if not os.path.exists('./outputs/narrative_summary.docx'):
            print("FAIL: Narrative summary - File not found")
        else:
            print("PASS: Narrative summary - File exists")
    except Exception as e:
        print(f"FAIL: Narrative summary - {e}")

    # Check 4: Supporting pivot tables or charts in a separate worksheet
    try:
        # Check for the existence of the pivot tables or charts
        if not os.path.exists('./outputs/time_to_hire_chart.png'):
            print("FAIL: Supporting pivot tables or charts - File not found")
        else:
            print("PASS: Supporting pivot tables or charts - File exists")
    except Exception as e:
        print(f"FAIL: Supporting pivot tables or charts - {e}")

    # Check 5: Clear and detailed list explaining all changes made
    try:
        # Check for the existence of the changes list
        if not os.path.exists('./outputs/changes_list.docx'):
            print("FAIL: Changes list - File not found")
        else:
            print("PASS: Changes list - File exists")
    except Exception as e:
        print(f"FAIL: Changes list - {e}")

    # Check 6: Final file and insight report delivered in the same workbook, clearly labeled
    try:
        # Check for the existence of the final file and insight report
        if not os.path.exists(output_file):
            print("FAIL: Final file and insight report - File not found")
        else:
            print("PASS: Final file and insight report - File exists")
    except Exception as e:
        print(f"FAIL: Final file and insight report - {e}")

if __name__ == "__main__":
    check_deliverables()
