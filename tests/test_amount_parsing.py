import unittest

from client_workflow.validator import format_naira, parse_amount, validate_record

GOOD = {"customer": "Ada Example", "email": "ada@example.com",
        "product": "Mug", "amount": "1,250.50"}


class ParseAmountTests(unittest.TestCase):
    def test_plain_and_thousands_separator(self):
        self.assertEqual(parse_amount("1250.50"), 1250.50)
        self.assertEqual(parse_amount("1,250.50"), 1250.50)
        self.assertEqual(parse_amount(42), 42.0)

    def test_naira_symbol_and_code(self):
        self.assertEqual(parse_amount("₦1,250.50"), 1250.50)
        self.assertEqual(parse_amount("NGN 1250.50"), 1250.50)
        self.assertEqual(parse_amount("1250.50 NGN"), 1250.50)
        self.assertEqual(parse_amount("ngn1250"), 1250.0)

    def test_space_thousands_separator(self):
        self.assertEqual(parse_amount("1 250.50"), 1250.50)
        self.assertEqual(parse_amount("NGN 1\u00a0250.50"), 1250.50)

    def test_accounting_parentheses_are_negative(self):
        self.assertEqual(parse_amount("(1,250)"), -1250.0)

    def test_rejects_garbage(self):
        for value in ("", "abc", "₦", "1.2.3", True, None):
            with self.assertRaises(ValueError, msg=repr(value)):
                parse_amount(value)

    def test_record_with_naira_amount_validates(self):
        self.assertTrue(validate_record({**GOOD, "amount": "₦2,500"}).valid)
        result = validate_record({**GOOD, "amount": "(2,500)"})
        self.assertIn("Amount must be greater than zero.", result.errors)


class FormatNairaTests(unittest.TestCase):
    def test_formats_with_symbol_and_separators(self):
        self.assertEqual(format_naira(1250.5), "₦1,250.50")
        self.assertEqual(format_naira(0), "₦0.00")
        self.assertEqual(format_naira(-1250.5), "-₦1,250.50")


if __name__ == "__main__":
    unittest.main()
