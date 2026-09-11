import argparse
import asyncio
import logging
from pathlib import Path

from .api_client import send_record
from .database import initialize_database, save_result
from .input import read_input
from .logging_config import setup_logging
from .notifier import send_workflow_summary
from .processor import process_record
from .reporter import generate_report
from .validator import validate_records


logger = logging.getLogger("xanflow.workflow")


async def run_workflow(input_path: str | Path) -> Path:
    input_path = Path(input_path)

    logger.info(
        "Starting workflow with input: %s",
        input_path,
    )

    initialize_database()

    records = read_input(input_path)

    logger.info(
        "Loaded %d input records.",
        len(records),
    )

    validation_results = validate_records(records)

    valid_records = [
        result.record
        for result in validation_results
        if result.valid
    ]

    invalid_count = len(records) - len(valid_records)

    logger.info(
        "Validation complete: %d valid, %d invalid.",
        len(valid_records),
        invalid_count,
    )

    processed_records = [
        process_record(record)
        for record in valid_records
    ]

    successful = 0
    failed = 0

    for record in processed_records:
        logger.info(
            "Sending record %s to external API.",
            record.record_id,
        )

        api_result = await send_record(
            record_id=record.record_id,
            customer=record.customer,
            email=record.email,
            product=record.product,
            amount=record.amount,
        )

        save_result(record, api_result)

        if api_result.success:
            successful += 1
            logger.info(
                "API submission succeeded for %s.",
                record.record_id,
            )
        else:
            failed += 1
            logger.error(
                "API submission failed for %s: %s",
                record.record_id,
                api_result.error,
            )

    report_path = generate_report()

    logger.info(
        "Report generated: %s",
        report_path,
    )

    await send_workflow_summary()

    logger.info(
        "Telegram notification sent successfully."
    )

    logger.info(
        "Workflow completed: %d successful, %d failed.",
        successful,
        failed,
    )

    return report_path


def main() -> None:
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Run the XanFlow client workflow."
    )

    parser.add_argument(
        "input",
        help="Path to a CSV or XLSX input file.",
    )

    args = parser.parse_args()

    try:
        report = asyncio.run(
            run_workflow(args.input)
        )

        print("XanFlow workflow completed.")
        print(f"Report: {report}")

    except Exception:
        logger.exception(
            "Workflow failed unexpectedly."
        )
        raise


if __name__ == "__main__":
    main()
