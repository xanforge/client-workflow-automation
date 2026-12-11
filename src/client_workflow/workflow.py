"""End-to-end workflow: read -> validate -> process -> API -> DB -> report.

Demo mode is fully offline: the API step is simulated, no API key and no
Telegram configuration are needed, and the report is labelled as a demo.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from .api_client import APIResult, demo_result, send_record_sync
from .config import Config
from .database import initialize_database, save_result
from .input import read_input
from .notifier import send_workflow_summary_sync
from .processor import process_record
from .reporter import generate_report, generate_summary
from .validator import validate_records

logger = logging.getLogger("xanflow.workflow")


@dataclass(frozen=True)
class WorkflowResult:
    report_path: Path
    total_input: int
    valid_records: int
    invalid_records: int
    successful: int
    failed: int
    demo: bool = False
    notified: bool = False
    invalid_details: list = field(default_factory=list)


def run_workflow(
    input_path: str | Path,
    *,
    demo: bool = False,
    notify: bool | None = None,
    config: Config | None = None,
    database_path: str | Path | None = None,
    reports_dir: str | Path | None = None,
    api_sender=None,
    notifier=None,
) -> WorkflowResult:
    cfg = config or Config.from_env()
    db_path = Path(database_path) if database_path is not None else cfg.database_path
    out_dir = Path(reports_dir) if reports_dir is not None else cfg.reports_dir
    input_path = Path(input_path)
    logger.info("Starting workflow with input: %s (demo=%s)", input_path, demo)

    initialize_database(db_path)
    records = read_input(input_path)
    validation = validate_records(records)
    valid = [r.record for r in validation if r.valid]
    invalid = [r for r in validation if not r.valid]
    logger.info("Loaded %d records: %d valid, %d invalid.",
                len(records), len(valid), len(invalid))

    successful = failed = 0
    for record in valid:
        processed = process_record(record)
        if demo:
            api_result = demo_result(processed.record_id)
        elif api_sender is not None:
            api_result = api_sender(processed)
        else:
            api_result = send_record_sync(
                processed.record_id, processed.customer, processed.email,
                processed.product, processed.amount,
                api_url=cfg.api_url, api_key=cfg.api_key, timeout=cfg.api_timeout,
            )
        save_result(processed, api_result, db_path)
        if api_result.success:
            successful += 1
        else:
            failed += 1
            logger.error("API submission failed for %s: %s",
                         processed.record_id, api_result.error)

    report_path = generate_report(db_path, out_dir,
                                  invalid_records=invalid, demo=demo)
    logger.info("Report generated: %s", report_path)

    should_notify = cfg.notify_telegram if notify is None else notify
    notified = False
    if should_notify and not demo:
        send = notifier or send_workflow_summary_sync
        try:
            notified = bool(send(generate_summary(db_path), demo=demo))
        except Exception:  # notification must never fail the workflow
            logger.exception("Telegram notification failed; workflow unaffected.")
    elif should_notify and demo:
        logger.info("Demo mode: Telegram notification skipped.")

    return WorkflowResult(
        report_path=report_path,
        total_input=len(records),
        valid_records=len(valid),
        invalid_records=len(invalid),
        successful=successful,
        failed=failed,
        demo=demo,
        notified=notified,
        invalid_details=invalid,
    )


def main() -> int:
    """Backwards-compatible entry point; prefer ``xanflow`` / ``python -m client_workflow``."""
    from .cli import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
