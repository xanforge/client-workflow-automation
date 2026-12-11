import tempfile
import unittest
from pathlib import Path
from unittest import mock

from client_workflow.input import read_csv, read_excel, read_input


class InputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_read_csv_trims_and_lowercases_headers(self):
        path = self.write("a.csv", " Customer ,EMAIL,product,amount\n Ada ,ada@example.com,Mug,10\n")
        rows = read_csv(path)
        self.assertEqual(rows[0]["customer"], "Ada")
        self.assertEqual(rows[0]["email"], "ada@example.com")

    def test_read_csv_skips_blank_rows(self):
        path = self.write("a.csv", "customer,email,product,amount\nAda,ada@example.com,Mug,10\n,,,\n")
        self.assertEqual(len(read_csv(path)), 1)

    def test_missing_columns_rejected(self):
        path = self.write("a.csv", "customer,email\nAda,ada@example.com\n")
        with self.assertRaisesRegex(ValueError, "Missing required columns"):
            read_csv(path)

    def test_empty_csv_rejected(self):
        with self.assertRaises(ValueError):
            read_csv(self.write("a.csv", ""))

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_input(self.dir / "nope.csv")

    def test_unsupported_extension(self):
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            read_input(self.write("a.txt", "hello"))

    def test_xlsx_without_openpyxl_gives_clear_error(self):
        path = self.write("a.xlsx", "not really excel")
        with mock.patch.dict("sys.modules", {"openpyxl": None}):
            with self.assertRaisesRegex(RuntimeError, "openpyxl"):
                read_excel(path)

    def test_bundled_sample_shape(self):
        from client_workflow.cli import bundled_sample_path
        rows = read_input(bundled_sample_path())
        self.assertEqual(len(rows), 7)


if __name__ == "__main__":
    unittest.main()
