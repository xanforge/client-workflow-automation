"""Optional Telegram notifications via the Bot API (stdlib only).

Telegram is never required: if it is not configured, notification is skipped
and the workflow still succeeds.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import urllib.error
import urllib.request

from .reporter import generate_summary

logger = logging.getLogger("xanflow.notifier")


def get_telegram_config() -> tuple[str, str] | None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return None
    return token, chat_id


def format_summary_message(summary: dict, *, demo: bool = False) -> str:
    heading = "XANFLOW DEMO COMPLETED (simulated)" if demo else "XANFLOW WORKFLOW COMPLETED"
    return (
        f"{heading}\n\n"
        f"Records: {summary['total_records']}\n"
        f"Successful: {summary['successful_records']}\n"
        f"Failed: {summary['failed_records']}\n"
        f"Success rate: {summary['success_rate']:.2f}%\n"
        f"Amount processed: {summary['total_amount']:.2f}"
    )


def send_workflow_summary_sync(summary: dict | None = None, *, demo: bool = False,
                               opener=None) -> bool:
    """Send the summary if Telegram is configured. Returns True if sent."""
    config = get_telegram_config()
    if config is None:
        logger.info("Telegram not configured; skipping notification.")
        return False
    token, chat_id = config
    if summary is None:
        summary = generate_summary()
    payload = json.dumps({
        "chat_id": chat_id,
        "text": format_summary_message(summary, demo=demo),
    }).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(request, timeout=10) as response:
            return 200 <= int(getattr(response, "status", 200)) < 300
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        # Never log the token-bearing URL.
        logger.warning("Telegram notification failed: %s", type(exc).__name__)
        return False


async def send_workflow_summary(summary: dict | None = None, **kwargs) -> bool:
    return await asyncio.to_thread(send_workflow_summary_sync, summary, **kwargs)
