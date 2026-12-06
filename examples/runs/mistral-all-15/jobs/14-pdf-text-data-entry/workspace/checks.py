import os
import pdfplumber
import re

def check_deliverables():
    input_dir = './inputs/'
    output_dir = './outputs/'

    # Check if the output directory exists
    if not os.path.exists(output_dir):
        print(f"FAIL: Output directory does not exist - {output_dir}")
        return

    # Get the list of input and output files
    input_files = [f for f in os.listdir(input_dir) if f.endswith('.pdf')]
    output_files = [f for f in os.listdir(output_dir) if f.endswith('.txt')]

    # Check if the number of output files matches the number of input files
    if len(output_files) != len(input_files):
        print(f"FAIL: Number of output files does not match the number of input files - {len(output_files)} != {len(input_files)}")
        return

    for input_file in input_files:
        # Check if the corresponding output file exists
        output_file = input_file.replace('.pdf', '.txt')
        if output_file not in output_files:
            print(f"FAIL: Output file does not exist for input file {input_file} - {output_file}")
            continue

        # Read the input PDF file
        try:
            with pdfplumber.open(os.path.join(input_dir, input_file)) as pdf:
                input_text = '\n'.join([page.extract_text() for page in pdf.pages])
        except Exception as e:
            print(f"FAIL: Error reading input file {input_file} - {str(e)}")
            continue

        # Read the output text file
        try:
            with open(os.path.join(output_dir, output_file), 'r') as f:
                output_text = f.read()
        except Exception as e:
            print(f"FAIL: Error reading output file {output_file} - {str(e)}")
            continue

        # Check if the output text matches the input text
        if input_text.strip() != output_text.strip():
            print(f"FAIL: Output text does not match input text for file {input_file} - {output_file}")
        else:
            print(f"PASS: Output text matches input text for file {input_file} - {output_file}")

        # Check if the output file is a plain text file
        if not output_file.endswith('.txt'):
            print(f"FAIL: Output file is not a plain text file - {output_file}")
        else:
            print(f"PASS: Output file is a plain text file - {output_file}")

if __name__ == '__main__':
    check_deliverables()
