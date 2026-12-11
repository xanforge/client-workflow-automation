"""Simple interval scheduler (for demos/small jobs; use cron/systemd in prod)."""
from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path

from .workflow import WorkflowResult, run_workflow

logger = logging.getLogger("xanflow.scheduler")


def run_scheduled(input_path: str | Path, interval_seconds: float, *,
                  max_runs: int | None = None, sleep=time.sleep,
                  **workflow_kwargs) -> list[WorkflowResult]:
    if interval_seconds <= 0:
        raise ValueError("Interval must be greater than zero.")
    results: list[WorkflowResult] = []
    run = 0
    while max_runs is None or run < max_runs:
        run += 1
        try:
            results.append(run_workflow(input_path, **workflow_kwargs))
        except Exception:
            logger.exception("Scheduled workflow run %d failed.", run)
        if max_runs is not None and run >= max_runs:
            break
        logger.info("Waiting %s seconds before next run.", interval_seconds)
        sleep(interval_seconds)
    return results


def start_scheduler(input_path: str | Path, interval_seconds: float, **kwargs):
    return run_scheduled(input_path, interval_seconds, **kwargs)
