import csv
import json
from collections import Counter
from pathlib import Path

SOURCE = Path("inputs/handles.csv")
DELIVERY = Path("outputs/handles_cleaned.csv")
HEADER = ("handle", "platform", "followers", "niche", "contact")


def check(criterion, test):
    try:
        passed, evidence = test()
    except Exception as exc:
        passed, evidence = False, f"{type(exc).__name__}: {exc}"
    # Keep diagnostics on one line even if a CSV field contains a newline.
    evidence = " ".join(str(evidence).splitlines())
    print(f"{'PASS' if passed else 'FAIL'}: {criterion} - {evidence}")


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        records = csv.reader(stream, strict=True)
        header = next(records, None)
        if header is None:
            raise ValueError(f"{path} has no header")
        return tuple(header), [tuple(row) for row in records]


def expected_rows():
    _, rows = read_csv(SOURCE)
    normalized = [("@" + row[0].lstrip("@"), *row[1:]) for row in rows]
    return normalized, set(normalized)


def deliverable():
    files = sorted(str(p.relative_to(DELIVERY.parent))
                   for p in DELIVERY.parent.rglob("*") if p.is_file())
    return files == [DELIVERY.name], f"output files={json.dumps(files)}"


def structure():
    source_header, _ = read_csv(SOURCE)
    header, rows = read_csv(DELIVERY)
    bad = [(n, len(row)) for n, row in enumerate(rows, 1)
           if len(row) != len(source_header)]
    return (header == source_header == HEADER and not bad,
            f"source header={source_header!r}; output header={header!r}; "
            f"wrong-width records (record, width)={bad[:5]}")


def prefix():
    _, rows = read_csv(DELIVERY)
    bad = [n for n, row in enumerate(rows, 1)
           if not row or not row[0].startswith("@") or row[0].startswith("@@")]
    return (bool(rows) and not bad,
            f"{len(rows) - len(bad)}/{len(rows)} handles have exactly one leading @; "
            f"first offending records={bad[:5]}")


def deduplication():
    before, unique = expected_rows()
    _, after = read_csv(DELIVERY)
    repeats = len(after) - len(set(after))
    return (len(before) == 13 and len(unique) == len(after) == 11 and repeats == 0,
            f"{len(before)} source records, {len(before) - len(unique)} repeated "
            f"after prefixing; {len(after)} output records, {repeats} repeated")


def ordering():
    _, rows = read_csv(DELIVERY)
    lengths = [len(row[0]) for row in rows]
    for i in range(1, len(lengths)):
        if lengths[i] < lengths[i - 1]:
            return False, (f"length decreases from {lengths[i - 1]} to {lengths[i]} "
                           f"at data records {i} and {i + 1}")
    return bool(rows), f"Column A character lengths={lengths}"


def row_fidelity():
    _, unique = expected_rows()
    _, rows = read_csv(DELIVERY)
    wanted, got = Counter(iter(unique)), Counter(rows)
    missing, extra = wanted - got, got - wanted
    if missing or extra:
        return False, (f"missing={sum(missing.values())}, extra={sum(extra.values())}; "
                       f"first missing={next(iter(missing), None)!r}; "
                       f"first extra={next(iter(extra), None)!r}")
    return True, (f"all {len(rows)} complete CSV records match distinct prefixed "
                  "source records field-for-field, including punctuation and Unicode")


if __name__ == "__main__":
    check("One cleaned CSV named handles_cleaned.csv", deliverable)
    check("CSV header and column structure preserved", structure)
    check("Exactly one leading @ on every handle", prefix)
    check("Two duplicate rows removed and 11 unique rows retained", deduplication)
    check("Rows sorted shortest to longest by handle", ordering)
    check("Prefixed values and aligned accompanying fields match the source", row_fidelity)
