import os

from dotenv import load_dotenv
from telegram import Bot

from .reporter import generate_summary


load_dotenv()


def get_telegram_config() -> tuple[str, int]:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN is not set.")

    if not chat_id:
        raise ValueError("TELEGRAM_CHAT_ID is not set.")

    try:
        parsed_chat_id = int(chat_id)
    except ValueError as exc:
        raise ValueError(
            "TELEGRAM_CHAT_ID must be numeric."
        ) from exc

    return token, parsed_chat_id


async def send_workflow_summary(
    summary: dict | None = None,
) -> None:
    token, chat_id = get_telegram_config()

    if summary is None:
        summary = generate_summary()

    message = (
        "🟢 XANFLOW WORKFLOW COMPLETED\n\n"
        f"Records: {summary['total_records']}\n"
        f"Successful: {summary['successful_records']}\n"
        f"Failed: {summary['failed_records']}\n"
        f"Success rate: {summary['success_rate']:.2f}%\n"
        f"Amount processed: "
        f"{summary['total_amount']:.2f}"
    )

    bot = Bot(token=token)

    async with bot:
        await bot.send_message(
            chat_id=chat_id,
            text=message,
        )
