"""Command-line interface.

Examples:
    xanflow --demo                      # offline demo, bundled sample data
    xanflow data/sample_orders.csv --demo
    API_URL=https://api.example.com/orders xanflow orders.csv --notify
"""
from __future__ import annotations

import argparse
import logging
import sys
import tempfile
from pathlib import Path

from . import __version__
from .config import Config
from .logging_config import setup_logging
from .scheduler import run_scheduled
from .workflow import run_workflow

logger = logging.getLogger("xanflow.cli")


def bundled_sample_path() -> Path:
    """Path to the fictional sample CSV shipped inside the package."""
    return Path(__file__).with_name("sample_orders.csv")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="xanflow",
        description="XanFlow - validate spreadsheet orders, submit them to an "
                    "API, store results in SQLite, and generate a report.",
    )
    parser.add_argument("input", nargs="?",
                        help="CSV or XLSX input file (omit with --demo to use "
                             "the bundled fictional sample).")
    parser.add_argument("--demo", action="store_true",
                        help="Offline demo: simulate the API, no key/Telegram needed.")
    parser.add_argument("--notify", action="store_true",
                        help="Send a Telegram summary if configured (optional).")
    parser.add_argument("--api-url", help="Override the API_URL environment variable.")
    parser.add_argument("--db", help="SQLite database path (default: data/workflow.db).")
    parser.add_argument("--reports-dir", help="Report output directory (default: reports/).")
    parser.add_argument("--output-dir",
                        help="Put database, reports and logs under this directory.")
    parser.add_argument("--schedule", type=float, metavar="SECONDS",
                        help="Repeat the workflow every SECONDS seconds.")
    parser.add_argument("--max-runs", type=int,
                        help="With --schedule, stop after this many runs.")
    parser.add_argument("--version", action="version", version=f"xanflow {__version__}")
    return parser


def _resolve_paths(args, config: Config):
    db = Path(args.db) if args.db else config.database_path
    reports = Path(args.reports_dir) if args.reports_dir else config.reports_dir
    logs = config.logs_dir
    if args.output_dir:
        base = Path(args.output_dir)
        if not args.db:
            db = base / "workflow.db"
        if not args.reports_dir:
            reports = base / "reports"
        logs = base / "logs"
    return db, reports, logs


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = Config.from_env()
    if args.api_url:
        config = Config(**{**config.__dict__, "api_url": args.api_url})
    db_path, reports_dir, logs_dir = _resolve_paths(args, config)
    setup_logging(logs_dir)

    input_path = args.input
    temp_sample: Path | None = None
    if input_path is None:
        if not args.demo:
            print("error: provide an input file, or run with --demo for the "
                  "bundled fictional sample.", file=sys.stderr)
            return 2
        sample = bundled_sample_path()
        if sample.is_file():
            input_path = str(sample)
        else:
            # Running from a zipapp: extract the packaged sample to a temp file.
            from importlib import resources
            data = resources.files(__package__).joinpath("sample_orders.csv").read_bytes()
            handle = tempfile.NamedTemporaryFile(
                "wb", suffix=".csv", prefix="xanflow-sample-", delete=False)
            handle.write(data)
            handle.close()
            temp_sample = Path(handle.name)
            input_path = str(temp_sample)

    if not args.demo and not config.api_url:
        print("error: API_URL is not configured. Set API_URL (see .env.example) "
              "or run with --demo for an offline simulated run.", file=sys.stderr)
        return 2

    kwargs = dict(demo=args.demo, notify=args.notify or None, config=config,
                  database_path=db_path, reports_dir=reports_dir)
    try:
        if args.schedule is not None:
            results = run_scheduled(input_path, args.schedule,
                                    max_runs=args.max_runs, **kwargs)
            result = results[-1] if results else None
        else:
            result = run_workflow(input_path, **kwargs)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("XanFlow stopped by user.")
        return 130
    finally:
        if temp_sample is not None:
            temp_sample.unlink(missing_ok=True)

    if result is None:
        print("XanFlow scheduler finished with no completed runs.")
        return 1
    mode = "DEMO (offline simulation)" if result.demo else "live"
    print(f"XanFlow workflow completed [{mode}].")
    print(f"Input rows: {result.total_input} | valid: {result.valid_records} | "
          f"invalid (skipped): {result.invalid_records}")
    print(f"API submissions: {result.successful} successful, {result.failed} failed")
    print(f"Report: {result.report_path}")
    print(f"Database: {db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
