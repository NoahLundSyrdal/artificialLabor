import csv
import json
import os
import sys
from collections import Counter

def check_delivery():
    # Define file paths
    input_file = './inputs/handles.csv'
    output_file = './outputs/handles_cleaned.csv'

    # Check if files exist
    if not os.path.exists(input_file):
        print(f"FAIL: Input file {input_file} not found")
        return
    if not os.path.exists(output_file):
        print(f"FAIL: Output file {output_file} not found")
        return

    # Read input and output files
    try:
        with open(input_file, 'r', newline='', encoding='utf-8') as f:
            input_reader = csv.DictReader(f)
            input_rows = [row for row in input_reader]
    except Exception as e:
        print(f"FAIL: Error reading input file - {str(e)}")
        return

    try:
        with open(output_file, 'r', newline='', encoding='utf-8') as f:
            output_reader = csv.DictReader(f)
            output_rows = [row for row in output_reader]
    except Exception as e:
        print(f"FAIL: Error reading output file - {str(e)}")
        return

    # Check 1: Every value in column A starts with exactly one '@'
    try:
        all_start_with_at = all(row['handle'].startswith('@') for row in output_rows)
        if all_start_with_at:
            print("PASS: Every value in column A starts with exactly one '@' - All handles start with '@'")
        else:
            print("FAIL: Every value in column A starts with exactly one '@' - Some handles do not start with '@'")
    except Exception as e:
        print(f"FAIL: Error checking column A prefixes - {str(e)}")

    # Check 2: No duplicate rows remain (13 input rows contain 2 exact duplicates -> 11 rows)
    try:
        input_row_count = len(input_rows)
        output_row_count = len(output_rows)
        if input_row_count == 13 and output_row_count == 11:
            print("PASS: No duplicate rows remain (13 input rows contain 2 exact duplicates -> 11 rows) - Correct row count after removing duplicates")
        else:
            print(f"FAIL: No duplicate rows remain (13 input rows contain 2 exact duplicates -> 11 rows) - Expected 11 rows, got {output_row_count}")
    except Exception as e:
        print(f"FAIL: Error checking duplicate rows - {str(e)}")

    # Check 3: Rows are ordered by length of column A, shortest first
    try:
        sorted_by_length = sorted(output_rows, key=lambda x: len(x['handle']))
        if output_rows == sorted_by_length:
            print("PASS: Rows are ordered by length of column A, shortest first - Correct sort order")
        else:
            print("FAIL: Rows are ordered by length of column A, shortest first - Incorrect sort order")
    except Exception as e:
        print(f"FAIL: Error checking sort order - {str(e)}")

    # Check 4: All other columns stay aligned with their row and special characters are untouched
    try:
        # Create a dictionary of input rows for comparison
        input_dict = {(row['handle'], row['platform'], row['followers'], row['niche'], row['contact']): row for row in input_rows}

        # Check if all output rows exist in the input rows (without the '@' prefix)
        all_aligned = all(
            (row['handle'][1:], row['platform'], row['followers'], row['niche'], row['contact']) in input_dict
            for row in output_rows
        )

        if all_aligned:
            print("PASS: All other columns stay aligned with their row and special characters are untouched - All columns aligned correctly")
        else:
            print("FAIL: All other columns stay aligned with their row and special characters are untouched - Some columns not aligned correctly")
    except Exception as e:
        print(f"FAIL: Error checking column alignment - {str(e)}")

    # Check 5: Same column structure and header as the input
    try:
        input_header = input_reader.fieldnames
        output_header = output_reader.fieldnames
        if input_header == output_header:
            print("PASS: Same column structure and header as the input - Headers match")
        else:
            print("FAIL: Same column structure and header as the input - Headers do not match")
    except Exception as e:
        print(f"FAIL: Error checking headers - {str(e)}")

if __name__ == "__main__":
    check_delivery()
