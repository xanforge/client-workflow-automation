"""Summary statistics and plain-text workflow reports."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from .database import get_all_results

DEFAULT_REPORTS_DIR = Path("reports")
REPORTS_DIR = DEFAULT_REPORTS_DIR


def summarise(results) -> dict:
    total = len(results)
    successful = sum(1 for r in results if r["api_success"])
    total_amount = round(sum(float(r["amount"]) for r in results), 2)
    return {
        "total_records": total,
        "successful_records": successful,
        "failed_records": total - successful,
        "success_rate": (successful / total * 100) if total else 0.0,
        "total_amount": total_amount,
    }


def generate_summary(db_path: str | Path | None = None) -> dict:
    return summarise(get_all_results(db_path))


def render_report(results, summary: dict, *, generated_at: datetime | None = None,
                  invalid_records: list | None = None, demo: bool = False) -> str:
    timestamp = generated_at or datetime.now(timezone.utc)
    lines = [
        "CLIENT WORKFLOW AUTOMATION REPORT",
        "=" * 40,
        f"Generated: {timestamp.isoformat()}",
    ]
    if demo:
        lines.append("Mode: DEMO (offline simulation - no external API was called)")
    lines += [
        "",
        f"Total records stored: {summary['total_records']}",
        f"Successful API submissions: {summary['successful_records']}",
        f"Failed API submissions: {summary['failed_records']}",
        f"Success rate: {summary['success_rate']:.2f}%",
        f"Total processed amount: {summary['total_amount']:.2f}",
        "",
        "RECORDS",
        "-" * 40,
    ]
    if results:
        for r in results:
            status = "OK" if r["api_success"] else "FAILED"
            lines.append(
                f"[{status}] {r['customer']} <{r['email']}> - {r['product']} "
                f"- {float(r['amount']):.2f} (external_id: {r['external_id'] or '-'})"
            )
    else:
        lines.append("No records stored.")
    lines += ["", "FAILURES", "-" * 40]
    failures = [r for r in results if not r["api_success"]]
    if failures:
        for r in failures:
            lines += [f"Record: {r['record_id']}", f"Customer: {r['customer']}",
                      f"Error: {r['api_error'] or 'Unknown error'}", ""]
    else:
        lines.append("No failures.")
    if invalid_records:
        lines += ["", "INVALID INPUT ROWS (skipped, not submitted)", "-" * 40]
        for item in invalid_records:
            record = item.record if hasattr(item, "record") else item.get("record", {})
            errors = item.errors if hasattr(item, "errors") else item.get("errors", [])
            lines.append(f"{record} -> {'; '.join(errors)}")
    return "\n".join(lines) + "\n"


def generate_report(db_path: str | Path | None = None,
                    reports_dir: str | Path | None = None,
                    *, invalid_records: list | None = None,
                    demo: bool = False) -> Path:
    directory = Path(reports_dir) if reports_dir is not None else Path(
        os.getenv("REPORTS_DIR", str(DEFAULT_REPORTS_DIR)))
    directory.mkdir(parents=True, exist_ok=True)
    results = get_all_results(db_path)
    timestamp = datetime.now(timezone.utc)
    report_path = directory / f"workflow_report_{timestamp.strftime('%Y%m%d_%H%M%S')}.txt"
    # Avoid clobbering a report generated in the same second.
    counter = 1
    while report_path.exists():
        report_path = directory / (
            f"workflow_report_{timestamp.strftime('%Y%m%d_%H%M%S')}_{counter}.txt")
        counter += 1
    report_path.write_text(
        render_report(results, summarise(results), generated_at=timestamp,
                      invalid_records=invalid_records, demo=demo),
        encoding="utf-8",
    )
    return report_path
