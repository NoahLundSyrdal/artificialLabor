# PDF transcriptions

Delivered 3 UTF-8 plain-text files covering 4 pages.
Each name matches its PDF except for the extension. Pages are in source order, separated by a blank line; no headers or labels were added.

The inputs are assumed to be text-based PDFs in ordinary reading order. Source spelling, punctuation, repeated lines and unfilled entries are intentional parts of the transcription, not items to correct.

Quality check: two PDF readers were compared word by word on every page, ignoring whitespace only. Each saved text was read back and checked. These are automated checks of the text layer, not a visual proofread.

## Files

- Exchange Notice (desk copy).txt — 1 page(s), 135 words
- MBR Handover 02.txt — 2 page(s), 186 words
- Reading room - planning note.txt — 1 page(s), 123 words

## Use

Open the TXT files in any UTF-8 text editor. To repeat the conversion, place the source PDFs directly in ./inputs/ and run this script with Python 3, pdfplumber and pypdf installed. Use an empty ./outputs/ for a new batch; unrelated files are not deleted.
