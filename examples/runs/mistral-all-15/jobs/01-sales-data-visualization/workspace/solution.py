import os
import csv
import pandas as pd
import matplotlib.pyplot as plt

# Create outputs directory if it doesn't exist
os.makedirs('./outputs', exist_ok=True)

# Read the sales data from the CSV file
input_file = './inputs/sales_data.csv'
output_pie_chart = './outputs/revenue_by_product_pie.png'
output_bar_chart = './outputs/revenue_by_product_bar.png'
notes_file = './outputs/NOTES.md'

# Load the data into a pandas DataFrame
df = pd.read_csv(input_file)

# Group data by product_name and sum the revenue
product_revenue = df.groupby('product_name')['revenue'].sum().reset_index()

# Create a pie chart to visualize revenue by product
plt.figure(figsize=(10, 8))
plt.pie(product_revenue['revenue'], labels=product_revenue['product_name'], autopct='%1.1f%%', startangle=140)
plt.title('Revenue Distribution by Product')
plt.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
plt.savefig(output_pie_chart)
plt.close()

# Create a bar chart to visualize revenue by product
plt.figure(figsize=(12, 8))
plt.bar(product_revenue['product_name'], product_revenue['revenue'], color='skyblue')
plt.xlabel('Product Name')
plt.ylabel('Revenue')
plt.title('Revenue Grouped by Individual Products')
plt.xticks(rotation=45, ha='right')
plt.tight_layout()
plt.savefig(output_bar_chart)
plt.close()

# Write NOTES.md
with open(notes_file, 'w') as f:
    f.write("# Deliverables\n")
    f.write("1. Pie chart: Revenue distribution by product\n")
    f.write("2. Bar chart: Revenue grouped by individual products\n\n")
    f.write("# Assumptions\n")
    f.write("- The revenue data is aggregated by product_name.\n")
    f.write("- The pie chart and bar chart are created using the aggregated revenue data.\n\n")
    f.write("# How to Use\n")
    f.write("- The pie chart and bar chart are saved in the outputs directory.\n")
    f.write("- Open the images to view the visualizations.\n")

# Verify the deliverables
assert os.path.exists(output_pie_chart), "Pie chart not created"
assert os.path.exists(output_bar_chart), "Bar chart not created"
assert os.path.exists(notes_file), "NOTES.md not created"

# Print summary
print("Deliverables created successfully:")
print(f"- Pie chart: {output_pie_chart}")
print(f"- Bar chart: {output_bar_chart}")
print(f"- Notes: {notes_file}")
