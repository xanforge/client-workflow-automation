import re
from dataclasses import dataclass


EMAIL_PATTERN = re.compile(
    r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
)


@dataclass(frozen=True)
class ValidationResult:
    record: dict
    valid: bool
    errors: list[str]


def validate_record(record: dict) -> ValidationResult:
    errors = []

    customer = record.get("customer", "").strip()
    email = record.get("email", "").strip()
    product = record.get("product", "").strip()
    amount = record.get("amount", "").strip()

    if not customer:
        errors.append("Customer name is required.")

    if not email:
        errors.append("Email is required.")
    elif not EMAIL_PATTERN.match(email):
        errors.append("Invalid email address.")

    if not product:
        errors.append("Product is required.")

    if not amount:
        errors.append("Amount is required.")
    else:
        try:
            numeric_amount = float(amount)

            if numeric_amount <= 0:
                errors.append("Amount must be greater than zero.")

        except ValueError:
            errors.append("Amount must be numeric.")

    return ValidationResult(
        record=record,
        valid=not errors,
        errors=errors,
    )


def validate_records(records: list[dict]) -> list[ValidationResult]:
    return [
        validate_record(record)
        for record in records
    ]
