import os
import random
from datetime import datetime, timedelta
from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

# Seed the random number generator for reproducibility
random.seed(42)

# Create the inputs directory if it doesn't exist
os.makedirs('./inputs/', exist_ok=True)

# Sample data for synthetic files
companies = ['ABC Corp', 'XYZ Ltd', '123 Industries', 'Tech Solutions', 'Global Enterprises']
dates = [(datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d') for _ in range(10)]
amounts = [round(random.uniform(1000, 10000), 2) for _ in range(10)]
descriptions = ['Consulting services', 'Software development', 'Maintenance', 'Training', 'Support']

# Function to create a Word document
def create_word_doc(file_path, data):
    doc = Document()
    doc.add_heading('Invoice Data', level=1)

    table = doc.add_table(rows=1, cols=4)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Company'
    hdr_cells[1].text = 'Date'
    hdr_cells[2].text = 'Amount'
    hdr_cells[3].text = 'Description'

    for company, date, amount, desc in data:
        row_cells = table.add_row().cells
        row_cells[0].text = company
        row_cells[1].text = date
        row_cells[2].text = str(amount)
        row_cells[3].text = desc

    doc.save(file_path)

# Function to create an Excel file
def create_excel_file(file_path, data):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Invoice Data'

    ws.append(['Company', 'Date', 'Amount', 'Description'])

    for company, date, amount, desc in data:
        ws.append([company, date, amount, desc])

    wb.save(file_path)

# Function to create a PDF file
def create_pdf_file(file_path, data):
    c = canvas.Canvas(file_path, pagesize=letter)
    c.setFont("Helvetica", 12)

    c.drawString(100, 750, 'Invoice Data')

    y = 700
    c.drawString(100, y, 'Company')
    c.drawString(200, y, 'Date')
    c.drawString(300, y, 'Amount')
    c.drawString(400, y, 'Description')

    y -= 20
    for company, date, amount, desc in data:
        c.drawString(100, y, company)
        c.drawString(200, y, date)
        c.drawString(300, y, str(amount))
        c.drawString(400, y, desc)
        y -= 20

    c.save()

# Generate synthetic data
def generate_data(num_rows):
    data = []
    for _ in range(num_rows):
        company = random.choice(companies)
        date = random.choice(dates)
        amount = random.choice(amounts)
        desc = random.choice(descriptions)

        # Introduce some messiness
        if random.random() < 0.1:
            company = company.upper()
        if random.random() < 0.1:
            date = date.replace('-', '/')
        if random.random() < 0.1:
            amount = int(amount)
        if random.random() < 0.1:
            desc = desc + ' ' + desc

        data.append((company, date, amount, desc))
    return data

# Create synthetic files
def create_synthetic_files():
    num_files = random.randint(1, 3)
    file_types = ['docx', 'xlsx', 'pdf']
    selected_types = random.sample(file_types, num_files)

    for i, file_type in enumerate(selected_types):
        num_rows = random.randint(50, 200)
        data = generate_data(num_rows)

        file_path = f'./inputs/invoice_data_{i+1}.{file_type}'
        if file_type == 'docx':
            create_word_doc(file_path, data)
        elif file_type == 'xlsx':
            create_excel_file(file_path, data)
        elif file_type == 'pdf':
            create_pdf_file(file_path, data)

        print(f'Created {file_path}')

# Create the template Excel file
def create_template_excel():
    wb = Workbook()
    ws = wb.active
    ws.title = 'Invoice Data Template'

    ws.append(['Company', 'Date', 'Amount', 'Description'])

    wb.save('./inputs/invoice_data_template.xlsx')
    print('Created ./inputs/invoice_data_template.xlsx')

# Main function
def main():
    try:
        create_synthetic_files()
        create_template_excel()
    except Exception as e:
        print(f'Error: {e}')
        exit(1)

if __name__ == '__main__':
    main()
