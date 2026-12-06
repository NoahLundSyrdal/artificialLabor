import os
import pandas as pd
import docx
import pdfplumber
from openpyxl import load_workbook

# Define file paths
input_dir = './inputs/'
output_dir = './outputs/'
invoice_data_1 = os.path.join(input_dir, 'invoice_data_1.xlsx')
invoice_data_2 = os.path.join(input_dir, 'invoice_data_2.docx')
invoice_data_3 = os.path.join(input_dir, 'invoice_data_3.pdf')
invoice_data_template = os.path.join(input_dir, 'invoice_data_template.xlsx')
invoice_data_combined = os.path.join(output_dir, 'invoice_data_combined.xlsx')

# Read input files
def read_excel(file_path):
    try:
        return pd.read_excel(file_path)
    except Exception as e:
        print(f"FAIL: Read {file_path} - {str(e)}")
        return None

def read_docx(file_path):
    try:
        doc = docx.Document(file_path)
        tables = []
        for table in doc.tables:
            data = []
            for row in table.rows:
                data.append([cell.text for cell in row.cells])
            tables.append(pd.DataFrame(data[1:], columns=data[0]))
        return tables
    except Exception as e:
        print(f"FAIL: Read {file_path} - {str(e)}")
        return None

def read_pdf(file_path):
    try:
        with pdfplumber.open(file_path) as pdf:
            tables = []
            for page in pdf.pages:
                table = page.extract_table()
                if table:
                    tables.append(pd.DataFrame(table[1:], columns=table[0]))
            return tables
    except Exception as e:
        print(f"FAIL: Read {file_path} - {str(e)}")
        return None

# Read input files
input_data_1 = read_excel(invoice_data_1)
input_data_2 = read_docx(invoice_data_2)
input_data_3 = read_pdf(invoice_data_3)
input_template = read_excel(invoice_data_template)
output_data = read_excel(invoice_data_combined)

# Check if all input files were read successfully
if None in [input_data_1, input_data_2, input_data_3, input_template, output_data]:
    print("FAIL: Read all input files - Some files could not be read")
else:
    print("PASS: Read all input files - All files read successfully")

# Combine input data
combined_input_data = pd.concat([input_data_1] + input_data_2 + input_data_3, ignore_index=True)

# Check if the output file has the correct sheet name
try:
    wb = load_workbook(invoice_data_combined)
    sheet_names = wb.sheetnames
    if 'Invoice Data Template' in sheet_names:
        print("PASS: Correct sheet name - 'Invoice Data Template' found")
    else:
        print("FAIL: Correct sheet name - 'Invoice Data Template' not found")
except Exception as e:
    print(f"FAIL: Correct sheet name - {str(e)}")

# Check if the output file has the correct columns
try:
    output_columns = output_data.columns.tolist()
    expected_columns = ['Company', 'Date', 'Amount', 'Description']
    if output_columns == expected_columns:
        print("PASS: Correct columns - Columns match the expected order")
    else:
        print(f"FAIL: Correct columns - Columns do not match the expected order. Expected: {expected_columns}, Found: {output_columns}")
except Exception as e:
    print(f"FAIL: Correct columns - {str(e)}")

# Check if the output file has the correct number of rows
try:
    output_rows = len(output_data)
    expected_rows = len(combined_input_data)
    if output_rows == expected_rows:
        print(f"PASS: Correct number of rows - {output_rows} rows found")
    else:
        print(f"FAIL: Correct number of rows - Expected {expected_rows} rows, Found {output_rows} rows")
except Exception as e:
    print(f"FAIL: Correct number of rows - {str(e)}")

# Check if the output file has the correct data
try:
    output_data_sorted = output_data.sort_values(by=['Company', 'Date', 'Amount', 'Description']).reset_index(drop=True)
    combined_input_data_sorted = combined_input_data.sort_values(by=['Company', 'Date', 'Amount', 'Description']).reset_index(drop=True)
    if output_data_sorted.equals(combined_input_data_sorted):
        print("PASS: Correct data - Data matches the combined input data")
    else:
        print("FAIL: Correct data - Data does not match the combined input data")
except Exception as e:
    print(f"FAIL: Correct data - {str(e)}")

# Check if the output file has the correct date formats
try:
    date_formats = output_data['Date'].apply(lambda x: isinstance(x, str) and (x.count('-') == 2 or x.count('/') == 2))
    if date_formats.all():
        print("PASS: Correct date formats - All dates are in the correct format")
    else:
        print("FAIL: Correct date formats - Some dates are not in the correct format")
except Exception as e:
    print(f"FAIL: Correct date formats - {str(e)}")

# Check if the output file has the correct amount formats
try:
    amount_formats = output_data['Amount'].apply(lambda x: isinstance(x, (int, float)))
    if amount_formats.all():
        print("PASS: Correct amount formats - All amounts are in the correct format")
    else:
        print("FAIL: Correct amount formats - Some amounts are not in the correct format")
except Exception as e:
    print(f"FAIL: Correct amount formats - {str(e)}")

# Check if the output file has the correct description formats
try:
    description_formats = output_data['Description'].apply(lambda x: isinstance(x, str))
    if description_formats.all():
        print("PASS: Correct description formats - All descriptions are in the correct format")
    else:
        print("FAIL: Correct description formats - Some descriptions are not in the correct format")
except Exception as e:
    print(f"FAIL: Correct description formats - {str(e)}")
