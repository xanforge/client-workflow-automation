from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True)
class ProcessedRecord:
    record_id: str
    customer: str
    email: str
    product: str
    amount: float
    processed_at: str


def process_record(record: dict) -> ProcessedRecord:
    return ProcessedRecord(
        record_id=str(uuid4()),
        customer=record["customer"].strip(),
        email=record["email"].strip().lower(),
        product=record["product"].strip(),
        amount=round(float(record["amount"]), 2),
        processed_at=datetime.now(timezone.utc).isoformat(),
    )


def process_records(records: list[dict]) -> list[ProcessedRecord]:
    return [
        process_record(record)
        for record in records
    ]
