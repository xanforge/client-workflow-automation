import asyncio
import logging
from pathlib import Path

from .workflow import run_workflow


logger = logging.getLogger("xanflow.scheduler")


async def run_scheduled(
    input_path: str | Path,
    interval_seconds: int,
) -> None:
    if interval_seconds <= 0:
        raise ValueError(
            "Interval must be greater than zero."
        )

    input_path = Path(input_path)

    logger.info(
        "Scheduler started. Interval: %d seconds.",
        interval_seconds,
    )

    while True:
        try:
            await run_workflow(input_path)

        except Exception:
            logger.exception(
                "Scheduled workflow failed."
            )

        logger.info(
            "Waiting %d seconds before next run.",
            interval_seconds,
        )

        await asyncio.sleep(interval_seconds)


def start_scheduler(
    input_path: str | Path,
    interval_seconds: int,
) -> None:
    asyncio.run(
        run_scheduled(
            input_path,
            interval_seconds,
        )
    )
