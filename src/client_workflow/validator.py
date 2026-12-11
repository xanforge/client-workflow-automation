"""Record validation with human-readable, per-field errors."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class ValidationResult:
    record: dict
    valid: bool
    errors: list[str] = field(default_factory=list)


def _text(record: dict, key: str) -> str:
    value = record.get(key, "")
    return "" if value is None else str(value).strip()


def parse_amount(raw) -> float:
    """Parse an amount, tolerating thousands separators like 1,250.50."""
    return float(str(raw).strip().replace(",", ""))


def validate_record(record: dict) -> ValidationResult:
    errors: list[str] = []
    if not _text(record, "customer"):
        errors.append("Customer name is required.")
    email = _text(record, "email")
    if not email:
        errors.append("Email is required.")
    elif not EMAIL_PATTERN.match(email):
        errors.append("Invalid email address.")
    if not _text(record, "product"):
        errors.append("Product is required.")
    amount = _text(record, "amount")
    if not amount:
        errors.append("Amount is required.")
    else:
        try:
            value = parse_amount(amount)
            if not math.isfinite(value):
                errors.append("Amount must be a finite number.")
            elif value <= 0:
                errors.append("Amount must be greater than zero.")
        except ValueError:
            errors.append("Amount must be numeric.")
    return ValidationResult(record=record, valid=not errors, errors=errors)


def validate_records(records: list[dict]) -> list[ValidationResult]:
    return [validate_record(record) for record in records]
