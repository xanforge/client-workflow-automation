import argparse
import asyncio
import logging

from .logging_config import setup_logging
from .scheduler import start_scheduler
from .workflow import run_workflow


logger = logging.getLogger("xanflow.cli")


def main() -> None:
    setup_logging()

    parser = argparse.ArgumentParser(
        description="Run the XanFlow client workflow."
    )

    parser.add_argument(
        "input",
        help="Path to a CSV or XLSX input file.",
    )

    parser.add_argument(
        "--schedule",
        type=int,
        metavar="SECONDS",
        help=(
            "Run the workflow repeatedly at the "
            "specified interval in seconds."
        ),
    )

    args = parser.parse_args()

    try:
        if args.schedule is not None:
            start_scheduler(
                args.input,
                args.schedule,
            )
            return

        report = asyncio.run(
            run_workflow(args.input)
        )

        print("XanFlow workflow completed.")
        print(f"Report: {report}")

    except KeyboardInterrupt:
        logger.info(
            "XanFlow stopped by user."
        )

    except Exception:
        logger.exception(
            "XanFlow failed unexpectedly."
        )
        raise


if __name__ == "__main__":
    main()
