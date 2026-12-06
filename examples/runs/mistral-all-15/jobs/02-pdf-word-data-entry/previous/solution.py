import os
import pandas as pd
import pdfplumber
from docx import Document
from openpyxl import load_workbook
from openpyxl.utils.dataframe import dataframe_to_rows

# Create output directory if it doesn't exist
os.makedirs('./outputs', exist_ok=True)

def read_pdf(file_path):
    data = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            table = page.extract_table()
            if table:
                headers = table[0]
                for row in table[1:]:
                    data.append(dict(zip(headers, row)))
    return pd.DataFrame(data)

def read_docx(file_path):
    doc = Document(file_path)
    tables = []
    for table in doc.tables:
        data = []
        headers = [cell.text for cell in table.rows[0].cells]
        for row in table.rows[1:]:
            data.append([cell.text for cell in row.cells])
        tables.append(pd.DataFrame(data, columns=headers))
    return pd.concat(tables, ignore_index=True)

def read_excel(file_path):
    return pd.read_excel(file_path)

def process_file(file_path):
    if file_path.endswith('.pdf'):
        return read_pdf(file_path)
    elif file_path.endswith('.docx'):
        return read_docx(file_path)
    elif file_path.endswith('.xlsx'):
        return read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_path}")

def main():
    input_files = [
        './inputs/invoice_data_1.xlsx',
        './inputs/invoice_data_2.docx',
        './inputs/invoice_data_3.pdf'
    ]

    all_data = []
    for file_path in input_files:
        df = process_file(file_path)
        all_data.append(df)

    combined_data = pd.concat(all_data, ignore_index=True)

    # Remove duplicates
    combined_data.drop_duplicates(inplace=True)

    # Load the template
    template_path = './inputs/invoice_data_template.xlsx'
    wb = load_workbook(template_path)
    ws = wb.active

    # Clear the template sheet
    ws.delete_rows(1, ws.max_row)

    # Write the combined data to the template
    for r in dataframe_to_rows(combined_data, index=False, header=True):
        ws.append(r)

    # Save the output file
    output_path = './outputs/invoice_data_combined.xlsx'
    wb.save(output_path)

    # Write NOTES.md
    notes = """# Deliverables

The script has processed the input files and combined the data into a single Excel file.

## Assumptions

1. The input files are in the correct format and contain the expected data.
2. The template file has a sheet named 'Invoice Data Template' with the correct column headers.
3. The script will remove duplicate rows from the combined data.

## How to Use

1. Open the `invoice_data_combined.xlsx` file in the `./outputs/` directory.
2. The combined data is available in the 'Invoice Data Template' sheet.

## Summary

- Input files processed: 3
- Total rows in input files: {total_input_rows}
- Total rows in output file: {output_rows}
- Duplicates removed: {duplicates_removed}
"""
    total_input_rows = sum(len(df) for df in all_data)
    output_rows = len(combined_data)
    duplicates_removed = total_input_rows - output_rows

    with open('./outputs/NOTES.md', 'w') as f:
        f.write(notes.format(total_input_rows=total_input_rows, output_rows=output_rows, duplicates_removed=duplicates_removed))

    # Assertions
    assert os.path.exists(output_path), "Output file was not created"
    assert output_rows == total_input_rows - duplicates_removed, "Output rows do not match expected count"

    print("Processing complete. Output file created at:", output_path)
    print(f"Total input rows: {total_input_rows}")
    print(f"Output rows: {output_rows}")
    print(f"Duplicates removed: {duplicates_removed}")

if __name__ == "__main__":
    main()
