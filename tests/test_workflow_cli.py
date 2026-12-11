import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from client_workflow.api_client import APIResult
from client_workflow.cli import main
from client_workflow.config import Config, load_dotenv
from client_workflow.notifier import (format_summary_message,
                                      send_workflow_summary_sync)
from client_workflow.scheduler import run_scheduled
from client_workflow.workflow import run_workflow

CSV = ("customer,email,product,amount\n"
       "Ada Example,ada@example.com,Mug,10\n"
       "Bad Row,not-an-email,Cup,5\n"
       "Tunde Example,tunde@example.com,Lamp,20\n")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.csv = self.dir / "orders.csv"
        self.csv.write_text(CSV, encoding="utf-8")
        self.db = self.dir / "workflow.db"
        self.reports = self.dir / "reports"

    def tearDown(self):
        self.tmp.cleanup()

    def run_demo(self, **kwargs):
        return run_workflow(self.csv, demo=True, config=Config(),
                            database_path=self.db, reports_dir=self.reports,
                            **kwargs)

    def test_demo_offline_no_telegram_no_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = self.run_demo()
        self.assertEqual((result.total_input, result.valid_records,
                          result.invalid_records), (3, 2, 1))
        self.assertEqual((result.successful, result.failed), (2, 0))
        self.assertTrue(result.demo)
        self.assertFalse(result.notified)
        self.assertTrue(result.report_path.is_file())
        self.assertIn("DEMO", result.report_path.read_text(encoding="utf-8"))

    def test_live_with_injected_sender(self):
        seen = []
        def sender(record):
            seen.append(record.email)
            return APIResult(True, 200, "ext-1", None)
        result = run_workflow(self.csv, config=Config(api_url="https://x.example"),
                              database_path=self.db, reports_dir=self.reports,
                              api_sender=sender)
        self.assertEqual(result.successful, 2)
        self.assertEqual(seen, ["ada@example.com", "tunde@example.com"])

    def test_api_failures_are_stored_not_raised(self):
        result = run_workflow(
            self.csv, config=Config(api_url="https://x.example"),
            database_path=self.db, reports_dir=self.reports,
            api_sender=lambda r: APIResult(False, 500, None, "boom"))
        self.assertEqual((result.successful, result.failed), (0, 2))

    def test_notify_failure_does_not_fail_workflow(self):
        def bad_notifier(summary, demo=False):
            raise RuntimeError("telegram down")
        result = run_workflow(
            self.csv, notify=True, config=Config(api_url="https://x.example"),
            database_path=self.db, reports_dir=self.reports,
            api_sender=lambda r: APIResult(True, 200, "1", None),
            notifier=bad_notifier)
        self.assertEqual(result.successful, 2)
        self.assertFalse(result.notified)

    def test_scheduler_max_runs(self):
        results = run_scheduled(self.csv, 0.01, max_runs=2, sleep=lambda s: None,
                                demo=True, config=Config(),
                                database_path=self.db, reports_dir=self.reports)
        self.assertEqual(len(results), 2)

    def test_scheduler_rejects_bad_interval(self):
        with self.assertRaises(ValueError):
            run_scheduled(self.csv, 0)


class CliConfigNotifierTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_cli_demo_bundled_sample(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch("pathlib.Path.cwd", return_value=self.dir), \
                redirect_stdout(out):
            # .env lookup happens in cwd; clear env keeps this offline/deterministic
            code = main(["--demo", "--output-dir", str(self.dir / "out")])
        self.assertEqual(code, 0)
        self.assertIn("DEMO (offline simulation)", out.getvalue())
        self.assertIn("invalid (skipped): 2", out.getvalue())

    def test_cli_requires_input_or_demo(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([]), 2)

    def test_cli_live_without_api_url_explains_demo(self):
        csv = self.dir / "o.csv"
        csv.write_text(CSV, encoding="utf-8")
        err = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True), redirect_stderr(err):
            code = main([str(csv)])
        self.assertEqual(code, 2)
        self.assertIn("--demo", err.getvalue())

    def test_cli_missing_file_returns_1(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.dir / "no.csv"), "--demo"]), 1)

    def test_config_from_env_and_dotenv(self):
        env_file = self.dir / ".env"
        env_file.write_text("# comment\nAPI_URL=https://from-dotenv.example\n"
                            "NOTIFY_TELEGRAM=yes\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {}, clear=True):
            loaded = load_dotenv(env_file)
            self.assertEqual(loaded["API_URL"], "https://from-dotenv.example")
            config = Config.from_env(dotenv=None)
        self.assertEqual(config.api_url, "https://from-dotenv.example")
        self.assertTrue(config.notify_telegram)
        self.assertFalse(config.telegram_configured)

    def test_real_env_wins_over_dotenv(self):
        env_file = self.dir / ".env"
        env_file.write_text("API_URL=https://dotenv.example\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {"API_URL": "https://real.example"}):
            load_dotenv(env_file)
            self.assertEqual(os.environ["API_URL"], "https://real.example")

    def test_telegram_optional_when_unconfigured(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(send_workflow_summary_sync(
                {"total_records": 1, "successful_records": 1,
                 "failed_records": 0, "success_rate": 100.0,
                 "total_amount": 10.0}))

    def test_telegram_message_format(self):
        text = format_summary_message(
            {"total_records": 2, "successful_records": 2, "failed_records": 0,
             "success_rate": 100.0, "total_amount": 30.0}, demo=True)
        self.assertIn("DEMO", text)
        self.assertIn("Amount processed: 30.00", text)


if __name__ == "__main__":
    unittest.main()
