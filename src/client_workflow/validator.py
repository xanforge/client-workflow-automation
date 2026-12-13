"""Record validation with human-readable, per-field errors."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_CURRENCY_PATTERN = re.compile(r"^(?:₦|NGN)\s*|\s*(?:₦|NGN)$", re.IGNORECASE)


@dataclass(frozen=True)
class ValidationResult:
    record: dict
    valid: bool
    errors: list[str] = field(default_factory=list)


def _text(record: dict, key: str) -> str:
    value = record.get(key, "")
    return "" if value is None else str(value).strip()


def parse_amount(raw) -> float:
    """Parse an amount as people actually type it in order sheets.

    Accepts plain numbers plus the formats Nigerian small businesses
    commonly paste from WhatsApp orders and spreadsheets::

        1250.50   1,250.50   ₦1,250.50   NGN 1 250.50   1250 NGN

    Accounting-style parentheses mean a negative amount, so
    ``(1,250)`` parses to ``-1250.0`` and validation can then reject
    it with a clear "greater than zero" error instead of "numeric".
    Anything else raises ``ValueError``, like ``float()`` does.
    """
    if isinstance(raw, bool):
        raise ValueError(f"Amount must be numeric, got {raw!r}")
    if isinstance(raw, (int, float)):
        return float(raw)
    text = str(raw).strip()
    if not text:
        raise ValueError("Amount is empty")
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1].strip()
    text = _CURRENCY_PATTERN.sub("", text).strip()
    # Thousands separators: commas, and spaces (incl. non-breaking).
    text = text.replace(",", "").replace("\u00a0", "").replace(" ", "")
    if not text:
        raise ValueError(f"Amount must be numeric, got {raw!r}")
    value = float(text)
    return -value if negative else value


def format_naira(value: float) -> str:
    """Format an amount for a customer-facing report: ``₦1,250.50``."""
    sign = "-" if value < 0 else ""
    return f"{sign}₦{abs(value):,.2f}"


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
