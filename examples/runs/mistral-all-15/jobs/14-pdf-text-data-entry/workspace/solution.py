import os
import pdfplumber
from pathlib import Path

def pdf_to_txt(pdf_path, txt_path):
    with pdfplumber.open(pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text()

    with open(txt_path, 'w', encoding='utf-8') as txt_file:
        txt_file.write(text)

def main():
    input_dir = Path('./inputs')
    output_dir = Path('./outputs')
    output_dir.mkdir(exist_ok=True)

    pdf_files = list(input_dir.glob('*.pdf'))
    if not pdf_files:
        print("No PDF files found in the input directory.")
        exit(1)

    for pdf_file in pdf_files:
        txt_file = output_dir / f"{pdf_file.stem}.txt"
        pdf_to_txt(pdf_file, txt_file)
        print(f"Converted {pdf_file.name} to {txt_file.name}")

    # Create NOTES.md
    notes_content = """# PDF Text Data Entry

## Deliverables
- One plain-text (.txt) file for every PDF provided, matching the source content word-for-word.

## Assumptions
- The PDF files contain only text content and no tables, charts, or special formatting.
- The text extraction from PDFs is accurate and does not require manual correction.

## How to Use
- The converted text files are located in the `./outputs` directory.
- Each text file is named the same as the original PDF file but with a `.txt` extension.
"""
    with open(output_dir / 'NOTES.md', 'w', encoding='utf-8') as notes_file:
        notes_file.write(notes_content)

    # Assertions
    assert len(list(output_dir.glob('*.txt'))) == len(pdf_files), "Number of output text files does not match number of input PDF files"
    for pdf_file in pdf_files:
        assert (output_dir / f"{pdf_file.stem}.txt").exists(), f"Output text file for {pdf_file.name} does not exist"

    print(f"Successfully converted {len(pdf_files)} PDF files to text files.")

if __name__ == "__main__":
    main()
