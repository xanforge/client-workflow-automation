import unittest

from client_workflow.processor import process_record, process_records
from client_workflow.validator import parse_amount, validate_record, validate_records

GOOD = {"customer": "Ada Example", "email": "ada@example.com",
        "product": "Mug", "amount": "1,250.50"}


class ValidatorTests(unittest.TestCase):
    def test_valid_record(self):
        self.assertTrue(validate_record(GOOD).valid)

    def test_missing_customer(self):
        result = validate_record({**GOOD, "customer": "  "})
        self.assertFalse(result.valid)
        self.assertIn("Customer name is required.", result.errors)

    def test_invalid_email(self):
        self.assertIn("Invalid email address.",
                      validate_record({**GOOD, "email": "nope"}).errors)

    def test_missing_email_and_product(self):
        errors = validate_record({**GOOD, "email": "", "product": ""}).errors
        self.assertIn("Email is required.", errors)
        self.assertIn("Product is required.", errors)

    def test_non_numeric_amount(self):
        self.assertIn("Amount must be numeric.",
                      validate_record({**GOOD, "amount": "abc"}).errors)

    def test_zero_and_negative_amount(self):
        for value in ("0", "-5"):
            self.assertIn("Amount must be greater than zero.",
                          validate_record({**GOOD, "amount": value}).errors)

    def test_missing_amount_and_non_string_values(self):
        self.assertFalse(validate_record({"customer": None}).valid)
        self.assertTrue(validate_record({**GOOD, "amount": 42}).valid)

    def test_validate_records_batch(self):
        results = validate_records([GOOD, {**GOOD, "email": "bad"}])
        self.assertEqual([r.valid for r in results], [True, False])

    def test_parse_amount_thousands_separator(self):
        self.assertEqual(parse_amount("1,250.50"), 1250.50)


class ProcessorTests(unittest.TestCase):
    def test_normalises_and_rounds(self):
        record = process_record(
            {"customer": " Ada ", "email": "ADA@Example.COM",
             "product": " Mug ", "amount": "10.005"},
            record_id="fixed-id", processed_at="2026-01-01T00:00:00+00:00")
        self.assertEqual(record.customer, "Ada")
        self.assertEqual(record.email, "ada@example.com")
        self.assertEqual(record.record_id, "fixed-id")
        # Half-up to the kobo: 10.005 is deterministically 10.01.
        self.assertEqual(record.amount, 10.01)

    def test_generates_unique_ids(self):
        records = process_records([GOOD, GOOD])
        self.assertNotEqual(records[0].record_id, records[1].record_id)


if __name__ == "__main__":
    unittest.main()
