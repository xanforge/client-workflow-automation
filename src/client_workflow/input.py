"""CSV/XLSX input reading. CSV is stdlib; XLSX needs the optional extra."""
from __future__ import annotations

import csv
from pathlib import Path

REQUIRED_COLUMNS = {"customer", "email", "product", "amount"}


def _check_columns(headers: list[str]) -> None:
    missing = REQUIRED_COLUMNS - set(headers)
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(sorted(missing))}")


def _normalise_row(row: dict) -> dict:
    return {
        str(key).strip().lower(): ("" if value is None else str(value).strip())
        for key, value in row.items() if key is not None
    }


def read_csv(path: str | Path) -> list[dict]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row.")
        headers = [h.strip().lower() for h in reader.fieldnames if h]
        _check_columns(headers)
        rows = [_normalise_row(row) for row in reader]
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
    headers = [str(v).strip().lower() if v is not None else "" for v in rows[0]]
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
