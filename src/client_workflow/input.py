import csv
from pathlib import Path

from openpyxl import load_workbook


REQUIRED_COLUMNS = {
    "customer",
    "email",
    "product",
    "amount",
}


def read_csv(path: str | Path) -> list[dict]:
    path = Path(path)

    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError("CSV file has no header row.")

        columns = {column.strip() for column in reader.fieldnames}

        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(sorted(missing))}"
            )

        return [
            {
                key.strip(): value.strip() if value else ""
                for key, value in row.items()
                if key is not None
            }
            for row in reader
        ]


def read_excel(path: str | Path) -> list[dict]:
    path = Path(path)

    workbook = load_workbook(path, read_only=True, data_only=True)
    worksheet = workbook.active

    rows = list(worksheet.iter_rows(values_only=True))

    if not rows:
        raise ValueError("Excel file is empty.")

    headers = [
        str(value).strip()
        for value in rows[0]
        if value is not None
    ]

    missing = REQUIRED_COLUMNS - set(headers)

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(sorted(missing))}"
        )

    records = []

    for row in rows[1:]:
        record = {}

        for index, header in enumerate(headers):
            value = row[index] if index < len(row) else ""

            if value is None:
                value = ""

            record[header] = str(value).strip()

        records.append(record)

    workbook.close()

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

    raise ValueError(
        "Unsupported file type. Use .csv or .xlsx."
    )
