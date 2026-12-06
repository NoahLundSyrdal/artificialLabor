import csv
from pathlib import Path


def main():
    source = Path("inputs/handles.csv")
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)
    cleaned_file = output_dir / "handles_cleaned.csv"
    notes_file = output_dir / "NOTES.md"

    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if not header or header[0] != "handle":
            raise ValueError("Expected 'handle' as the first column header.")

        unique_rows = {}
        input_count = 0
        duplicates = 0
        for row in reader:
            if len(row) != len(header):
                raise ValueError(f"Unexpected column count at line {reader.line_num}.")
            input_count += 1
            row[0] = "@" + row[0].lstrip("@")
            record = tuple(row)
            if record in unique_rows:
                duplicates += 1
            else:
                unique_rows[record] = None

    # Dictionary insertion order and a stable sort preserve input order for ties.
    ordered_rows = sorted(unique_rows, key=lambda record: len(record[0]))

    with cleaned_file.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(ordered_rows)

    # Check the serialized CSV, including field boundaries and Unicode values.
    with cleaned_file.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        assert next(reader) == header, "Header changed."
        actual = [tuple(row) for row in reader]

    assert len(actual) == input_count - duplicates, "Incorrect row count."
    assert len(set(actual)) == len(actual), "Duplicate rows remain."
    assert actual == ordered_rows, "Saved records differ from sorted source records."
    assert all(row[0].startswith("@") and not row[0].startswith("@@") for row in actual)
    lengths = [len(row[0]) for row in actual]
    assert lengths == sorted(lengths), "Handle lengths are not in ascending order."

    summary = (
        f"Processed {input_count} data rows; removed {duplicates} duplicate rows; "
        f"saved {len(actual)} rows to {cleaned_file}."
    )
    notes_file.write_text(
        "# Cleaned handles CSV\n\n"
        f"{summary}\n\n"
        "Each handle has exactly one leading `@`. Duplicates were matched on all "
        "columns after prefixing, retaining the first occurrence. Rows are sorted "
        "by handle length in Unicode code points, with input order retained for "
        "equal lengths. The original header and all non-handle field values are "
        "unchanged.\n\n"
        "To use the result in Excel, import `handles_cleaned.csv` via Data → "
        "From Text/CSV. Select UTF-8 and a comma delimiter; import columns as "
        "text to avoid automatic value conversions.\n",
        encoding="utf-8",
    )
    assert cleaned_file.is_file() and notes_file.is_file()
    print(summary)


if __name__ == "__main__":
    main()
