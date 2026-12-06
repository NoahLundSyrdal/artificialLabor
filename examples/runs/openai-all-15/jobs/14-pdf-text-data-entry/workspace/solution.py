#!/usr/bin/env python3
"""Convert text-based PDFs in ./inputs to verified UTF-8 files in ./outputs."""

import re
import sys
import tempfile
from pathlib import Path

import pdfplumber
from pypdf import PdfReader


INPUTS = Path("./inputs")
OUTPUTS = Path("./outputs")


def words(text):
    """Ignore whitespace differences between extractors, but not spelling or order."""
    return re.findall(r"\S+", text)


def transcribe(source):
    pages = []
    expected_words = []

    with source.open("rb") as stream, pdfplumber.open(source) as visual:
        reader = PdfReader(stream)
        if len(reader.pages) != len(visual.pages) or not visual.pages:
            raise ValueError(f"{source.name}: could not confirm the page count.")

        for number, (page, reference_page) in enumerate(
            zip(visual.pages, reader.pages), start=1
        ):
            # Use positioned text for line order, not spelling correction or reflow.
            raw = page.extract_text(layout=False) or ""
            text = "\n".join(line.rstrip(" \t") for line in raw.splitlines()).strip("\n")
            actual = words(text)
            reference = words(reference_page.extract_text() or "")

            if actual != reference:
                index = next(
                    (i for i, (a, b) in enumerate(zip(actual, reference)) if a != b),
                    min(len(actual), len(reference)),
                )
                raise ValueError(
                    f"{source.name}, page {number}: independent extractions disagree "
                    f"at word {index + 1} ({actual[index:index + 1]!r} versus "
                    f"{reference[index:index + 1]!r}). Review the PDF before delivery."
                )
            if "\ufffd" in text or re.search(r"\(cid:\d+\)", text):
                raise ValueError(f"{source.name}, page {number}: unresolved character.")
            if not actual and (page.images or page.chars or page.curves):
                raise ValueError(
                    f"{source.name}, page {number}: visible content may lack "
                    "extractable text. Manual review required."
                )

            pages.append(text)
            expected_words.extend(reference)

    if not expected_words:
        raise ValueError(f"{source.name}: no extractable words; review the source.")

    result = "\n\n".join(pages) + "\n"
    assert words(result) == expected_words, f"{source.name}: assembly mismatch"
    return result, len(pages), expected_words


def main():
    sources = sorted(
        (p for p in INPUTS.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"),
        key=lambda p: (p.name.casefold(), p.name),
    )
    if not sources:
        raise ValueError("No PDF files found in ./inputs/.")

    names = [p.with_suffix(".txt").name for p in sources]
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError("Two PDF names map to the same output filename.")

    OUTPUTS.mkdir(parents=True, exist_ok=True)
    counts = []
    # Validate the entire batch before replacing any existing transcriptions.
    with tempfile.TemporaryDirectory(dir=OUTPUTS) as temp:
        stage = Path(temp)
        for source, name in zip(sources, names):
            text, page_count, reference = transcribe(source)
            path = stage / name
            path.write_bytes(text.encode("utf-8"))
            saved = path.read_bytes().decode("utf-8")
            assert saved == text and words(saved) == reference, name
            counts.append((name, page_count, len(reference)))

        assert {p.name for p in stage.iterdir()} == set(names)
        total_pages = sum(p for _, p, _ in counts)
        notes = [
            "# PDF transcriptions",
            "",
            f"Delivered {len(names)} UTF-8 plain-text files covering {total_pages} pages.",
            "Each name matches its PDF except for the extension. Pages are in source "
            "order, separated by a blank line; no headers or labels were added.",
            "",
            "The inputs are assumed to be text-based PDFs in ordinary reading order. "
            "Source spelling, punctuation, repeated lines and unfilled entries are "
            "intentional parts of the transcription, not items to correct.",
            "",
            "Quality check: two PDF readers were compared word by word on every page, "
            "ignoring whitespace only. Each saved text was read back and checked. "
            "These are automated checks of the text layer, not a visual proofread.",
            "",
            "## Files",
            "",
        ]
        notes.extend(f"- {name} — {pc} page(s), {wc} words" for name, pc, wc in counts)
        notes.extend([
            "",
            "## Use",
            "",
            "Open the TXT files in any UTF-8 text editor. To repeat the conversion, "
            "place the source PDFs directly in ./inputs/ and run this script with "
            "Python 3, pdfplumber and pypdf installed. Use an empty ./outputs/ for "
            "a new batch; unrelated files are not deleted.",
        ])
        (stage / "NOTES.md").write_bytes(("\n".join(notes) + "\n").encode("utf-8"))
        for name in [*names, "NOTES.md"]:
            (stage / name).replace(OUTPUTS / name)
        assert all((OUTPUTS / name).is_file() for name in [*names, "NOTES.md"])

    print(f"Delivered {len(names)} verified TXT files ({total_pages} pages) and NOTES.md in ./outputs/.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Conversion failed: {exc}")
