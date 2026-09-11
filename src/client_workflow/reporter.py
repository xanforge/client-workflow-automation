from datetime import datetime, timezone
from pathlib import Path

from .database import get_all_results


REPORTS_DIR = Path("reports")


def generate_summary() -> dict:
    results = get_all_results()

    total = len(results)

    successful = sum(
        1 for result in results
        if result["api_success"]
    )

    failed = total - successful

    total_amount = sum(
        result["amount"]
        for result in results
    )

    success_rate = (
        (successful / total) * 100
        if total
        else 0
    )

    return {
        "total_records": total,
        "successful_records": successful,
        "failed_records": failed,
        "success_rate": success_rate,
        "total_amount": total_amount,
    }


def generate_report() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    results = get_all_results()
    summary = generate_summary()

    timestamp = datetime.now(timezone.utc)

    report_path = REPORTS_DIR / (
        f"workflow_report_"
        f"{timestamp.strftime('%Y%m%d_%H%M%S')}.txt"
    )

    lines = [
        "CLIENT WORKFLOW AUTOMATION REPORT",
        "=" * 40,
        f"Generated: {timestamp.isoformat()}",
        "",
        f"Total records: {summary['total_records']}",
        f"Successful API submissions: "
        f"{summary['successful_records']}",
        f"Failed API submissions: "
        f"{summary['failed_records']}",
        f"Success rate: {summary['success_rate']:.2f}%",
        f"Total processed amount: "
        f"{summary['total_amount']:.2f}",
        "",
        "FAILURES",
        "-" * 40,
    ]

    failures = [
        result
        for result in results
        if not result["api_success"]
    ]

    if failures:
        for result in failures:
            lines.extend(
                [
                    f"Record: {result['record_id']}",
                    f"Customer: {result['customer']}",
                    f"Error: "
                    f"{result['api_error'] or 'Unknown error'}",
                    "",
                ]
            )
    else:
        lines.append("No failures.")

    report_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    return report_path
