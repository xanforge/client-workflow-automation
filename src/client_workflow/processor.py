"""Normalisation of validated records into processed records."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from .validator import parse_amount, round_amount


@dataclass(frozen=True)
class ProcessedRecord:
    record_id: str
    customer: str
    email: str
    product: str
    amount: float
    processed_at: str


def process_record(record: dict, *, record_id: str | None = None,
                   processed_at: str | None = None) -> ProcessedRecord:
    return ProcessedRecord(
        record_id=record_id or str(uuid4()),
        customer=str(record["customer"]).strip(),
        email=str(record["email"]).strip().lower(),
        product=str(record["product"]).strip(),
        # Half-up to the kobo via Decimal, not float/banker's round().
        amount=round_amount(parse_amount(record["amount"])),
        processed_at=processed_at or datetime.now(timezone.utc).isoformat(),
    )


def process_records(records: list[dict]) -> list[ProcessedRecord]:
    return [process_record(record) for record in records]
