import csv
import os
from pathlib import Path

def process_csv(input_file, output_file):
    # Read the input CSV file
    with open(input_file, mode='r', encoding='utf-8') as infile:
        reader = csv.reader(infile)
        header = next(reader)  # Read the header row
        rows = list(reader)  # Read all rows

    # Process Column A: add '@' prefix and remove duplicates
    unique_rows = []
    seen = set()
    for row in rows:
        if len(row) > 0:  # Ensure the row is not empty
            handle = row[0]
            new_handle = f'@{handle}'
            row[0] = new_handle
            row_tuple = tuple(row)
            if row_tuple not in seen:
                seen.add(row_tuple)
                unique_rows.append(row)

    # Sort rows by the length of Column A (shortest to longest)
    unique_rows.sort(key=lambda x: len(x[0]))

    # Write the processed data to the output CSV file
    with open(output_file, mode='w', encoding='utf-8', newline='') as outfile:
        writer = csv.writer(outfile)
        writer.writerow(header)  # Write the header row
        writer.writerows(unique_rows)  # Write the processed rows

    # Verify the output
    with open(output_file, mode='r', encoding='utf-8') as outfile:
        reader = csv.reader(outfile)
        output_rows = list(reader)

    # Assertions to verify the output
    assert len(output_rows) == len(unique_rows) + 1, "Output rows count does not match expected count"
    assert output_rows[0] == header, "Header row does not match input header"
    for row in output_rows[1:]:
        assert row[0].startswith('@'), "Column A does not start with '@'"
    assert len(output_rows) == len(set(tuple(row) for row in output_rows[1:])) + 1, "Duplicate rows found in output"

    print(f"Processed {len(rows)} rows, removed {len(rows) - len(unique_rows)} duplicates, and sorted by length of Column A.")
    print(f"Output written to {output_file}")

def main():
    # Define input and output paths
    input_dir = Path('./inputs')
    output_dir = Path('./outputs')
    input_file = input_dir / 'handles.csv'
    output_file = output_dir / 'handles_cleaned.csv'

    # Create the output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    # Process the CSV file
    process_csv(input_file, output_file)

    # Write NOTES.md
    notes_content = """# Deliverables
- A single, cleaned CSV file with '@' added to Column A, duplicates eliminated, and rows ordered from shortest to longest based on Column A.

## Assumptions
- The input CSV file has a header row.
- Column A is the first column in the CSV file.
- Special characters in other columns should remain untouched.
- Duplicate rows are removed based on the entire row content, not just Column A.

## How to Use
- The output file `handles_cleaned.csv` is located in the `./outputs` directory.
- Open the CSV file with any spreadsheet software to view the results.
"""
    with open(output_dir / 'NOTES.md', mode='w', encoding='utf-8') as notes_file:
        notes_file.write(notes_content)

    print("Processing complete. Output file and NOTES.md have been generated.")

if __name__ == "__main__":
    main()
