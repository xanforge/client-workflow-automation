import tempfile
import unittest
from pathlib import Path

from client_workflow.input import read_csv


class HeaderAliasTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, text):
        path = self.dir / "orders.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_human_headers_map_to_canonical_columns(self):
        path = self.write(
            "Customer Name,Email Address,Product Name,Amount (₦)\n"
            "Ada,ada@example.com,Mug,1250\n"
        )
        rows = read_csv(path)
        self.assertEqual(rows[0]["customer"], "Ada")
        self.assertEqual(rows[0]["email"], "ada@example.com")
        self.assertEqual(rows[0]["product"], "Mug")
        self.assertEqual(rows[0]["amount"], "1250")

    def test_alternate_spellings(self):
        path = self.write(
            "Client,E-mail,Item,Total\nAda,ada@example.com,Mug,1250\n"
        )
        rows = read_csv(path)
        self.assertEqual(rows[0]["customer"], "Ada")
        self.assertEqual(rows[0]["amount"], "1250")

    def test_unknown_columns_are_kept(self):
        path = self.write(
            "Buyer Name,Mail,Goods,Amount (NGN),Order Date\n"
            "Ada,ada@example.com,Mug,1250,2026-12-17\n"
        )
        rows = read_csv(path)
        self.assertEqual(rows[0]["order date"], "2026-12-17")

    def test_duplicate_alias_columns_fail_loudly(self):
        path = self.write(
            "customer,email,product,Amount,Total\n"
            "Ada,ada@example.com,Mug,1250,1250\n"
        )
        with self.assertRaisesRegex(ValueError, "Duplicate columns for 'amount'"):
            read_csv(path)


if __name__ == "__main__":
    unittest.main()
