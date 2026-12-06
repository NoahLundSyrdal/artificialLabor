import os
import random
from datetime import datetime, timedelta
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# Seed the random number generator for reproducibility
random.seed(42)

# Create the inputs directory if it doesn't exist
os.makedirs('./inputs/', exist_ok=True)

# Generate synthetic PDF files
def generate_pdf(file_path, content):
    c = canvas.Canvas(file_path, pagesize=letter)
    width, height = letter

    # Split content into lines and write to PDF
    lines = content.split('\n')
    y = height - 40
    for line in lines:
        c.drawString(40, y, line)
        y -= 15
        if y < 40:
            c.showPage()
            y = height - 40
    c.save()

# Generate a synthetic PDF file with plausible content
def generate_synthetic_pdf(file_name):
    # Generate synthetic data
    date = (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d')
    invoice_number = f"INV-{random.randint(1000, 9999)}"
    customer = f"Customer {random.randint(1, 100)}"
    address = f"{random.randint(100, 999)} Main St, Anytown, USA"
    items = []
    for _ in range(random.randint(3, 7)):
        description = f"Item {random.randint(1, 20)}"
        quantity = random.randint(1, 10)
        unit_price = round(random.uniform(10.0, 100.0), 2)
        amount = quantity * unit_price
        items.append((description, quantity, unit_price, amount))

    # Create content for the PDF
    content = []
    content.append("Invoice")
    content.append(f"Date: {date}")
    content.append(f"Invoice Number: {invoice_number}")
    content.append(f"Customer: {customer}")
    content.append(f"Address: {address}")
    content.append("\n")
    content.append("Description\t\tQuantity\tUnit Price\tAmount")
    for item in items:
        content.append(f"{item[0]}\t\t{item[1]}\t\t${item[2]}\t\t${item[3]}")
    content.append("\n")
    total_amount = sum(item[3] for item in items)
    content.append(f"Total Amount: ${total_amount}")
    content.append("\n")
    content.append("Thank you for your business!")

    # Generate the PDF
    generate_pdf(file_name, '\n'.join(content))

# Generate 3 synthetic PDF files
for i in range(1, 4):
    file_name = f"./inputs/invoice_{i}.pdf"
    generate_synthetic_pdf(file_name)
    print(f"Generated: {file_name}")

print("Synthetic PDF files created successfully.")
