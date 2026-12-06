from collections import Counter
from functools import lru_cache
from pathlib import Path
import codecs
import unicodedata

INPUTS = Path("./inputs")
OUTPUTS = Path("./outputs")


def check(criterion, test):
    try:
        passed, evidence = test()
    except Exception as exc:
        passed, evidence = False, f"{type(exc).__name__}: {exc}"
    evidence = " ".join(str(evidence).splitlines())
    print(f"{'PASS' if passed else 'FAIL'}: {criterion} - {evidence}")


def sources():
    pdfs = sorted(p for p in INPUTS.iterdir()
                  if p.is_file() and p.suffix.lower() == ".pdf")
    if not pdfs:
        raise ValueError("no source PDFs found")
    return pdfs


def count_files():
    pdfs = sources()
    files = [p for p in OUTPUTS.iterdir() if p.is_file()]
    txt = [p for p in files if p.suffix.lower() == ".txt"]
    return (len(pdfs) == len(txt) == len(files),
            f"{len(pdfs)} source PDFs; {len(txt)} TXT files among "
            f"{len(files)} delivered files")


def match_names():
    expected = Counter(p.with_suffix(".txt").name for p in sources())
    actual = Counter(p.name for p in OUTPUTS.iterdir() if p.is_file())
    if actual == expected:
        return True, f"all {sum(expected.values())} filenames match exactly"
    return False, (f"missing={list((expected - actual).elements())!r}; "
                   f"unexpected={list((actual - expected).elements())!r}")


@lru_cache(None)
def read_text(path):
    data = path.read_bytes()
    for bom, encoding in (
        (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16"),
        (codecs.BOM_UTF8, "utf-8-sig"),
    ):
        if data.startswith(bom):
            text = data.decode(encoding)
            break
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("cp1252")
    bad = next((c for c in text if unicodedata.category(c) == "Cc"
                and c not in "\t\n\r\f"), None)
    if bad is not None:
        raise ValueError(f"non-text control U+{ord(bad):04X}")
    return text


def plain_text():
    files = sorted(p for p in OUTPUTS.iterdir()
                   if p.is_file() and p.suffix.lower() == ".txt")
    if not files:
        return False, "no TXT files to inspect"
    errors = []
    for path in files:
        try:
            read_text(path)
        except Exception as exc:
            errors.append(f"{path.name!r}: {exc}")
    return (not errors, "; ".join(errors) if errors else
            f"{len(files)} files decode as text without binary controls")


def compare_transcriptions():
    from pypdf import PdfReader

    errors = []
    pages = words = 0
    for pdf in sources():
        try:
            actual = read_text(OUTPUTS / pdf.with_suffix(".txt").name).split()
            expected = []
            reader = PdfReader(str(pdf))
            for page in reader.pages:
                # Page boundaries, wrapping and blank space are not wording.
                # Keep duplicates, spelling, punctuation and case unchanged.
                expected.extend((page.extract_text() or "").split())
                pages += 1
            if not expected:
                raise ValueError("no extractable source words to verify")
            words += len(expected)
            if expected != actual:
                i = next((j for j, (a, b) in enumerate(zip(expected, actual))
                          if a != b), min(len(expected), len(actual)))
                want = repr(expected[i]) if i < len(expected) else "<end>"
                got = repr(actual[i]) if i < len(actual) else "<end>"
                errors.append(f"{pdf.name!r}: word {i+1}: expected {want}, "
                              f"found {got}; {len(expected)} source words, "
                              f"{len(actual)} delivered")
        except Exception as exc:
            errors.append(f"{pdf.name!r}: {type(exc).__name__}: {exc}")
    return (not errors, "; ".join(errors) if errors else
            f"all {words} words across {pages} pages match in order, "
            "including repetitions; no added or omitted text")


if __name__ == "__main__":
    check("One TXT file per supplied PDF", count_files)
    check("Original filenames with only the extension changed to .txt", match_names)
    check("Plain-text files", plain_text)
    check("Verbatim transcription without introduced typos or missing lines",
          compare_transcriptions)
    # Promptness has no stated deadline or trusted handoff timestamps.
    # Proofreading is assessed by its result, not by inferring a work process.
