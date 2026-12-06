**Proposal**

**Understanding**
PDF-to-text conversion with 100% accuracy. Prioritize speed and precision, handling potential OCR needs for scanned/non-selectable text.

**Approach**
- Use `pdfplumber` for selectable text, `pytesseract` + `opencv` for scanned images
- Manual review for complex layouts (tables, multi-columns)
- Validate output against source for word-for-word accuracy
- Flag unreadable content for client clarification

**Deliverables**
- One `.txt` file per PDF, unformatted, matching source content

**Timeline**
10 hours (flexible based on PDF complexity/volume)

**Price**
25,000 INR (fixed)

**Questions**
- Are PDFs primarily text-based or scanned?
- Any known layout complexities (e.g., tables, multi-columns)?
- Acceptable error threshold (e.g., 99.5% accuracy)?
