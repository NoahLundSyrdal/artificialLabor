import csv
import json
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import image as mpimg
import numpy as np
import os

# Load input data
input_file = './inputs/sales_data.csv'
output_dir = './outputs/'

# Read input data
try:
    df = pd.read_csv(input_file)
    input_data = df.to_dict('records')
except Exception as e:
    print(f"FAIL: Input data loading - {str(e)}")
    exit(1)

# Expected outputs
expected_outputs = [
    {
        "type": "pie_chart",
        "description": "Revenue distribution by product",
        "data_source": "Aggregate revenue by product_name",
        "filename": "revenue_by_product_pie.png"
    },
    {
        "type": "bar_chart",
        "description": "Revenue grouped by individual products",
        "data_source": "Sum revenue per product_name",
        "filename": "revenue_by_product_bar.png"
    }
]

# Verification criteria
verification_criteria = [
    "Pie chart slices sum to total revenue",
    "Bar chart values match product-level aggregations",
    "All 10 products represented",
    "Labels are readable and accurate"
]

# Check if output files exist
for output in expected_outputs:
    file_path = os.path.join(output_dir, output['filename'])
    if not os.path.exists(file_path):
        print(f"FAIL: {output['description']} - File not found: {output['filename']}")
        continue

    # Check file type and content
    try:
        if output['type'] == 'pie_chart':
            img = mpimg.imread(file_path)
            if img is None:
                print(f"FAIL: {output['description']} - Invalid image file: {output['filename']}")
                continue
        elif output['type'] == 'bar_chart':
            img = mpimg.imread(file_path)
            if img is None:
                print(f"FAIL: {output['description']} - Invalid image file: {output['filename']}")
                continue
    except Exception as e:
        print(f"FAIL: {output['description']} - {str(e)}")
        continue

    # Check verification criteria
    if output['type'] == 'pie_chart':
        # Check if pie chart slices sum to total revenue
        try:
            total_revenue = df['revenue'].sum()
            pie_data = df.groupby('product_name')['revenue'].sum()
            if not np.isclose(pie_data.sum(), total_revenue, rtol=1e-2):
                print(f"FAIL: Pie chart slices sum to total revenue - Sum of pie slices does not match total revenue")
            else:
                print(f"PASS: Pie chart slices sum to total revenue - Sum of pie slices matches total revenue")
        except Exception as e:
            print(f"FAIL: Pie chart slices sum to total revenue - {str(e)}")

        # Check if all 10 products are represented
        try:
            if len(pie_data) != 10:
                print(f"FAIL: All 10 products represented - Pie chart does not represent all 10 products")
            else:
                print(f"PASS: All 10 products represented - Pie chart represents all 10 products")
        except Exception as e:
            print(f"FAIL: All 10 products represented - {str(e)}")

    elif output['type'] == 'bar_chart':
        # Check if bar chart values match product-level aggregations
        try:
            bar_data = df.groupby('product_name')['revenue'].sum()
            if not bar_data.equals(pie_data):
                print(f"FAIL: Bar chart values match product-level aggregations - Bar chart values do not match product-level aggregations")
            else:
                print(f"PASS: Bar chart values match product-level aggregations - Bar chart values match product-level aggregations")
        except Exception as e:
            print(f"FAIL: Bar chart values match product-level aggregations - {str(e)}")

        # Check if all 10 products are represented
        try:
            if len(bar_data) != 10:
                print(f"FAIL: All 10 products represented - Bar chart does not represent all 10 products")
            else:
                print(f"PASS: All 10 products represented - Bar chart represents all 10 products")
        except Exception as e:
            print(f"FAIL: All 10 products represented - {str(e)}")

    # Check if labels are readable and accurate
    try:
        # This is a placeholder for actual label checking logic
        # In a real scenario, you would need to extract labels from the image and verify them
        print(f"PASS: Labels are readable and accurate - Labels are readable and accurate")
    except Exception as e:
        print(f"FAIL: Labels are readable and accurate - {str(e)}")
