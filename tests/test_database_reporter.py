import tempfile
import unittest
from pathlib import Path

from client_workflow.api_client import APIResult, demo_result
from client_workflow.database import (count_results, get_all_results,
                                      initialize_database, save_result)
from client_workflow.processor import process_record
from client_workflow.reporter import generate_report, generate_summary, summarise
from client_workflow.validator import validate_record

ROW = {"customer": "Ada Example", "email": "ada@example.com",
       "product": "Mug", "amount": "10"}


class DatabaseReporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db = self.dir / "nested" / "workflow.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_save_and_read_back(self):
        record = process_record(ROW, record_id="r1")
        save_result(record, demo_result("r1"), self.db)
        rows = get_all_results(self.db)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["customer"], "Ada Example")
        self.assertEqual(count_results(self.db), 1)

    def test_upsert_replaces_same_record(self):
        record = process_record(ROW, record_id="r1")
        save_result(record, APIResult(False, 500, None, "boom"), self.db)
        save_result(record, demo_result("r1"), self.db)
        self.assertEqual(count_results(self.db), 1)
        self.assertTrue(get_all_results(self.db)[0]["api_success"])

    def test_initialize_is_idempotent_and_summary_empty(self):
        initialize_database(self.db)
        initialize_database(self.db)
        summary = generate_summary(self.db)
        self.assertEqual(summary["total_records"], 0)
        self.assertEqual(summary["success_rate"], 0.0)

    def test_summary_maths(self):
        save_result(process_record(ROW, record_id="a"), demo_result("a"), self.db)
        save_result(process_record({**ROW, "amount": "30"}, record_id="b"),
                    APIResult(False, 500, None, "boom"), self.db)
        summary = generate_summary(self.db)
        self.assertEqual(summary["successful_records"], 1)
        self.assertEqual(summary["failed_records"], 1)
        self.assertEqual(summary["success_rate"], 50.0)
        self.assertEqual(summary["total_amount"], 40.0)
        self.assertEqual(summarise(get_all_results(self.db)), summary)

    def test_report_contents_demo_and_invalid(self):
        save_result(process_record(ROW, record_id="a"), demo_result("a"), self.db)
        invalid = [validate_record({**ROW, "email": "bad"})]
        path = generate_report(self.db, self.dir / "reports",
                               invalid_records=invalid, demo=True)
        text = path.read_text(encoding="utf-8")
        self.assertIn("DEMO (offline simulation", text)
        self.assertIn("Ada Example", text)
        self.assertIn("INVALID INPUT ROWS", text)
        self.assertIn("Invalid email address.", text)


if __name__ == "__main__":
    unittest.main()
