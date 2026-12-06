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
    chart_file = './outputs/time_to_hire_chart.png'

    try:
        input_df = pd.read_excel(input_file, sheet_name='Sheet1')
    except Exception as e:
        print(f"FAIL: Load input file - {e}")
        return

    try:
        output_wb = load_workbook(output_file)
        output_sheets = output_wb.sheetnames
        cleaned_data_df = pd.read_excel(output_file, sheet_name='Cleaned Data')
    except Exception as e:
        print(f"FAIL: Load output file - {e}")
        return

    # Check deliverable 1: Cleaned and restructured Excel file
    try:
        if 'Cleaned Data' not in output_sheets:
            print("FAIL: Cleaned and restructured Excel file - Missing 'Cleaned Data' sheet")
        else:
            print("PASS: Cleaned and restructured Excel file - 'Cleaned Data' sheet exists")
    except Exception as e:
        print(f"FAIL: Cleaned and restructured Excel file - {e}")

    # Check deliverable 2: Intuitive formatting
    try:
        # Check for filters
        filters = output_wb['Cleaned Data'].auto_filter.ref
        if filters is None:
            print("FAIL: Intuitive formatting - Missing filters")
        else:
            print("PASS: Intuitive formatting - Filters exist")

        # Check for conditional formatting
        conditional_formats = output_wb['Cleaned Data'].conditional_formatting
        if not conditional_formats:
            print("FAIL: Intuitive formatting - Missing conditional formatting")
        else:
            print("PASS: Intuitive formatting - Conditional formatting exists")

        # Check for tidy header row
        headers = [cell.value for cell in output_wb['Cleaned Data'][1]]
        expected_headers = ['Candidate Name', 'Role', 'Stage', 'Source', 'Application Date', 'Last Updated']
        if headers != expected_headers:
            print("FAIL: Intuitive formatting - Incorrect header row")
        else:
            print("PASS: Intuitive formatting - Correct header row")
    except Exception as e:
        print(f"FAIL: Intuitive formatting - {e}")

    # Check deliverable 3: Short narrative summary
    try:
        if 'Insights' not in output_sheets:
            print("FAIL: Short narrative summary - Missing 'Insights' sheet")
        else:
            print("PASS: Short narrative summary - 'Insights' sheet exists")
    except Exception as e:
        print(f"FAIL: Short narrative summary - {e}")

    # Check deliverable 4: Supporting pivot tables or charts
    try:
        if not os.path.exists(chart_file):
            print("FAIL: Supporting pivot tables or charts - Missing chart file")
        else:
            print("PASS: Supporting pivot tables or charts - Chart file exists")
    except Exception as e:
        print(f"FAIL: Supporting pivot tables or charts - {e}")

    # Check deliverable 5: Clear and detailed list explaining all changes made
    try:
        if 'Changes' not in output_sheets:
            print("FAIL: Clear and detailed list explaining all changes made - Missing 'Changes' sheet")
        else:
            print("PASS: Clear and detailed list explaining all changes made - 'Changes' sheet exists")
    except Exception as e:
        print(f"FAIL: Clear and detailed list explaining all changes made - {e}")

    # Check deliverable 6: Final file and insight report delivered in the same workbook, clearly labeled
    try:
        if len(output_sheets) != 3:
            print("FAIL: Final file and insight report delivered in the same workbook, clearly labeled - Incorrect number of sheets")
        else:
            print("PASS: Final file and insight report delivered in the same workbook, clearly labeled - Correct number of sheets")
    except Exception as e:
        print(f"FAIL: Final file and insight report delivered in the same workbook, clearly labeled - {e}")

    # Check data cleaning and restructuring
    try:
        # Check for duplicates
        duplicates = cleaned_data_df.duplicated().sum()
        if duplicates > 0:
            print(f"FAIL: Data cleaning and restructuring - Found {duplicates} duplicates")
        else:
            print("PASS: Data cleaning and restructuring - No duplicates found")

        # Check for data-type mismatches
        expected_dtypes = {
            'Candidate Name': 'object',
            'Role': 'object',
            'Stage': 'object',
            'Source': 'object',
            'Application Date': 'datetime64[ns]',
            'Last Updated': 'datetime64[ns]'
        }
        actual_dtypes = cleaned_data_df.dtypes.to_dict()
        mismatches = {col: actual_dtypes[col] for col in expected_dtypes if expected_dtypes[col] != actual_dtypes[col]}
        if mismatches:
            print(f"FAIL: Data cleaning and restructuring - Data-type mismatches: {mismatches}")
        else:
            print("PASS: Data cleaning and restructuring - No data-type mismatches")

        # Check for standardized formats
        standardized_formats = True
        for col in ['Candidate Name', 'Role', 'Stage', 'Source']:
            if not cleaned_data_df[col].str.isalpha().all():
                standardized_formats = False
                break
        if not standardized_formats:
            print("FAIL: Data cleaning and restructuring - Non-standardized formats")
        else:
            print("PASS: Data cleaning and restructuring - Standardized formats")

        # Check for standardized dates
        standardized_dates = True
        for col in ['Application Date', 'Last Updated']:
            if not cleaned_data_df[col].dt.strftime('%Y-%m-%d %H:%M:%S').str.match(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}').all():
                standardized_dates = False
                break
        if not standardized_dates:
            print("FAIL: Data cleaning and restructuring - Non-standardized dates")
        else:
            print("PASS: Data cleaning and restructuring - Standardized dates")
    except Exception as e:
        print(f"FAIL: Data cleaning and restructuring - {e}")

    # Check narrative summary content
    try:
        insights_sheet = output_wb['Insights']
        insights_text = ' '.join([cell.value for cell in insights_sheet['A'] if cell.value is not None])
        if len(insights_text.split()) < 100:
            print("FAIL: Narrative summary content - Summary is too short")
        else:
            print("PASS: Narrative summary content - Summary is of appropriate length")
    except Exception as e:
        print(f"FAIL: Narrative summary content - {e}")

    # Check chart content
    try:
        if not os.path.exists(chart_file):
            print("FAIL: Chart content - Chart file does not exist")
        else:
            print("PASS: Chart content - Chart file exists")
    except Exception as e:
        print(f"FAIL: Chart content - {e}")

    # Check changes list content
    try:
        changes_sheet = output_wb['Changes']
        changes_text = ' '.join([cell.value for cell in changes_sheet['A'] if cell.value is not None])
        if len(changes_text.split()) < 50:
            print("FAIL: Changes list content - Changes list is too short")
        else:
            print("PASS: Changes list content - Changes list is of appropriate length")
    except Exception as e:
        print(f"FAIL: Changes list content - {e}")

if __name__ == "__main__":
    check_deliverables()
