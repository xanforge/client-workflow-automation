"""CSV/XLSX input reading. CSV is stdlib; XLSX needs the optional extra."""
from __future__ import annotations

import csv
import re
from pathlib import Path

REQUIRED_COLUMNS = {"customer", "email", "product", "amount"}

# Real order sheets rarely use the exact internal column names. A shop
# exporting from WhatsApp notes or a spreadsheet writes "Customer Name",
# "Email Address", "Item" and "Amount (₦)" — rejecting that file for
# "missing columns" helps nobody, so common header spellings map onto
# the canonical names. Unknown columns are kept as-is (lowercased).
_HEADER_ALIASES: dict[str, str] = {}
for _canonical, _spellings in {
    "customer": [
        "customer", "customer name", "client", "client name",
        "buyer", "buyer name", "full name", "name",
    ],
    "email": ["email", "email address", "e mail", "mail"],
    "product": ["product", "product name", "item", "item name", "goods"],
    "amount": ["amount", "amount ngn", "total", "total amount", "price"],
}.items():
    for _spelling in _spellings:
        _HEADER_ALIASES[_spelling] = _canonical


def _canonical_header(raw) -> str:
    """Map one sheet header to its canonical column name.

    Punctuation and currency marks are ignored, so ``Amount (₦)``,
    ``Amount (NGN)`` and ``amount`` all land on ``amount``, and
    ``E-mail`` lands on ``email``. Unknown headers keep their
    trimmed, lowercased spelling.
    """
    text = str(raw).strip().lower().replace("₦", " ngn ")
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    text = re.sub(r"\s+", " ", text)
    return _HEADER_ALIASES.get(text, str(raw).strip().lower())


def _canonical_headers(raw_headers: list) -> list[str]:
    """Canonicalise a header row, refusing silent column collisions.

    If a sheet has both ``Amount`` and ``Total``, one of them would
    quietly overwrite the other in every record. Fail loudly and name
    both headers so the sheet can be fixed instead.
    """
    headers: list[str] = []
    seen: dict[str, str] = {}
    for raw in raw_headers:
        if raw is None or not str(raw).strip():
            headers.append("")
            continue
        canonical = _canonical_header(raw)
        if canonical in seen:
            raise ValueError(
                f"Duplicate columns for '{canonical}': "
                f"'{seen[canonical]}' and '{str(raw).strip()}' — keep only one."
            )
        seen[canonical] = str(raw).strip()
        headers.append(canonical)
    return headers


def _check_columns(headers: list[str]) -> None:
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")


def _normalise_row(row: dict, header_map: dict) -> dict:
    return {
        header_map[key]: ("" if value is None else str(value).strip())
        for key, value in row.items()
        if key is not None and header_map.get(key)
    }


def read_csv(path: str | Path) -> list[dict]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row.")
        headers = _canonical_headers(reader.fieldnames)
        _check_columns([h for h in headers if h])
        header_map = dict(zip(reader.fieldnames, headers))
        rows = [_normalise_row(row, header_map) for row in reader]
    return [r for r in rows if any(r.values())]


def read_excel(path: str | Path) -> list[dict]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError(
            "XLSX support needs the optional dependency: "
            "pip install 'client-workflow-automation[xlsx]' (or pip install openpyxl). "
            "CSV input and demo mode work without it."
        ) from exc
    workbook = load_workbook(Path(path), read_only=True, data_only=True)
    try:
        rows = list(workbook.active.iter_rows(values_only=True))
    finally:
        workbook.close()
    if not rows:
        raise ValueError("Excel file is empty.")
    headers = _canonical_headers(list(rows[0]))
    _check_columns([h for h in headers if h])
    records = []
    for row in rows[1:]:
        record = {
            header: ("" if i >= len(row) or row[i] is None else str(row[i]).strip())
            for i, header in enumerate(headers) if header
        }
        if any(record.values()):
            records.append(record)
    return records


def read_input(path: str | Path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return read_csv(path)
    if suffix == ".xlsx":
        return read_excel(path)
    raise ValueError("Unsupported file type. Use .csv or .xlsx.")
