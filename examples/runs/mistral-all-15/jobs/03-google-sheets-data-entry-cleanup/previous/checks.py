import csv
import json
import pandas as pd
from openpyxl import load_workbook
from datetime import datetime

def check_delivery():
    # Load input data
    input_data = []
    with open('./inputs/raw_data.csv', 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            input_data.append(row)

    # Load delivered data
    delivered_data = pd.read_excel('./outputs/cleaned_data.xlsx', sheet_name='Cleaned Data')

    # Check 1: All 25 records categorized
    try:
        if delivered_data['Category'].isnull().sum() == 0 and len(delivered_data) == 25:
            print(f"PASS: All 25 records categorized - {len(delivered_data)} records with categories")
        else:
            print(f"FAIL: All 25 records categorized - {delivered_data['Category'].isnull().sum()} records missing categories")
    except Exception as e:
        print(f"FAIL: All 25 records categorized - Error: {str(e)}")

    # Check 2: All dates normalized to YYYY-MM-DD
    try:
        date_format = "%Y-%m-%d"
        valid_dates = delivered_data['Date'].apply(lambda x: bool(datetime.strptime(x, date_format)))
        if valid_dates.all():
            print(f"PASS: All dates normalized to YYYY-MM-DD - All dates match the format")
        else:
            print(f"FAIL: All dates normalized to YYYY-MM-DD - {sum(~valid_dates)} dates do not match the format")
    except Exception as e:
        print(f"FAIL: All dates normalized to YYYY-MM-DD - Error: {str(e)}")

    # Check 3: SUM formula matches manual total: 7439.41
    try:
        manual_total = 7439.41
        calculated_total = delivered_data['Amount'].sum()
        if abs(calculated_total - manual_total) < 0.01:
            print(f"PASS: SUM formula matches manual total: 7439.41 - Calculated total: {calculated_total}")
        else:
            print(f"FAIL: SUM formula matches manual total: 7439.41 - Calculated total: {calculated_total}")
    except Exception as e:
        print(f"FAIL: SUM formula matches manual total: 7439.41 - Error: {str(e)}")

    # Check 4: COUNT shows 25 records
    try:
        if len(delivered_data) == 25:
            print(f"PASS: COUNT shows 25 records - {len(delivered_data)} records found")
        else:
            print(f"FAIL: COUNT shows 25 records - {len(delivered_data)} records found")
    except Exception as e:
        print(f"FAIL: COUNT shows 25 records - Error: {str(e)}")

    # Check 5: Required formulas are present and correct
    try:
        wb = load_workbook('./outputs/cleaned_data.xlsx')
        ws = wb['Cleaned Data']

        required_formulas = [
            {"cell": "H2", "formula": "=SUM(C2:C27)", "label": "Total Amount"},
            {"cell": "H3", "formula": "=COUNT(A2:A27)", "label": "Record Count"},
            {"cell": "H5", "formula": "=SUMIF(E2:E27, \"Office Supplies\", C2:C27)", "label": "Office Supplies Total"},
            {"cell": "H6", "formula": "=SUMIF(E2:E27, \"Travel & Transport\", C2:C27)", "label": "Travel Total"},
            {"cell": "H7", "formula": "=SUMIF(E2:E27, \"Technology\", C2:C27)", "label": "Technology Total"}
        ]

        all_formulas_correct = True
        for formula_info in required_formulas:
            cell = ws[formula_info["cell"]]
            if cell.value != formula_info["formula"]:
                all_formulas_correct = False
                break

        if all_formulas_correct:
            print(f"PASS: Required formulas are present and correct - All formulas match the required ones")
        else:
            print(f"FAIL: Required formulas are present and correct - Some formulas do not match the required ones")
    except Exception as e:
        print(f"FAIL: Required formulas are present and correct - Error: {str(e)}")

    # Check 6: Data quality issues fixed
    try:
        # Check for inconsistent date formats
        date_formats = set()
        for date_str in delivered_data['Date']:
            try:
                datetime.strptime(date_str, "%Y-%m-%d")
                date_formats.add("YYYY-MM-DD")
            except ValueError:
                pass

        if len(date_formats) == 1 and "YYYY-MM-DD" in date_formats:
            print(f"PASS: Inconsistent date formats fixed - All dates are in YYYY-MM-DD format")
        else:
            print(f"FAIL: Inconsistent date formats fixed - Dates are in multiple formats: {date_formats}")

        # Check for mixed currency formatting
        currency_formats = set()
        for amount in delivered_data['Amount']:
            if isinstance(amount, str):
                if '.' in amount:
                    currency_formats.add("Decimal")
                else:
                    currency_formats.add("No Decimal")

        if len(currency_formats) == 1:
            print(f"PASS: Mixed currency formatting fixed - All amounts are in the same format")
        else:
            print(f"FAIL: Mixed currency formatting fixed - Amounts are in multiple formats: {currency_formats}")

        # Check for categorization
        if delivered_data['Category'].isnull().sum() == 0:
            print(f"PASS: No categorization exists - All records are categorized")
        else:
            print(f"FAIL: No categorization exists - {delivered_data['Category'].isnull().sum()} records are not categorized")
    except Exception as e:
        print(f"FAIL: Data quality issues fixed - Error: {str(e)}")

if __name__ == "__main__":
    check_delivery()
