import unittest

from client_workflow.processor import process_record
from client_workflow.validator import round_amount, validate_record

GOOD = {"customer": "Ada Example", "email": "ada@example.com",
        "product": "Mug", "amount": "1,250.50"}


class RoundAmountTests(unittest.TestCase):
    def test_half_kobo_rounds_up_not_bankers(self):
        # round(2.675, 2) == 2.67 and round(1250.125, 2) == 1250.12
        # with float/banker's rounding; money should go half-up.
        self.assertEqual(round_amount(2.675), 2.68)
        self.assertEqual(round_amount(1250.125), 1250.13)
        self.assertEqual(round_amount(10.005), 10.01)

    def test_below_half_kobo_rounds_down(self):
        self.assertEqual(round_amount(10.004), 10.00)
        self.assertEqual(round_amount(0.004), 0.00)

    def test_ordinary_amounts_unchanged(self):
        self.assertEqual(round_amount(1250.50), 1250.50)
        self.assertEqual(round_amount(45000), 45000.00)

    def test_processed_record_uses_half_up(self):
        record = process_record({**GOOD, "amount": "₦2.675"})
        self.assertEqual(record.amount, 2.68)


class SubKoboValidationTests(unittest.TestCase):
    def test_amount_that_rounds_to_zero_is_rejected(self):
        # 0.004 is > 0, so it used to validate, then process to 0.00.
        result = validate_record({**GOOD, "amount": "0.004"})
        self.assertFalse(result.valid)
        self.assertIn("Amount must be at least ₦0.01 (one kobo).", result.errors)

    def test_half_kobo_rounds_up_to_one_kobo_and_validates(self):
        self.assertTrue(validate_record({**GOOD, "amount": "0.005"}).valid)


if __name__ == "__main__":
    unittest.main()
