"""Environment-based configuration (standard library only).

A tiny ``.env`` reader is included so the core demo needs no third-party
packages. Real environment variables always win over ``.env`` values.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def load_dotenv(path: str | Path = ".env") -> dict[str, str]:
    """Load KEY=VALUE pairs from *path* into os.environ if not already set."""
    env_path = Path(path)
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value
            loaded[key] = value
    return loaded


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    api_url: str | None = None
    api_key: str | None = None
    api_timeout: float = 10.0
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    notify_telegram: bool = False
    database_path: Path = Path("data/workflow.db")
    reports_dir: Path = Path("reports")
    logs_dir: Path = Path("logs")

    @property
    def telegram_configured(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    @classmethod
    def from_env(cls, dotenv: str | Path | None = ".env") -> "Config":
        if dotenv is not None:
            load_dotenv(dotenv)
        try:
            timeout = float(os.getenv("API_TIMEOUT", "10"))
        except ValueError:
            timeout = 10.0
        return cls(
            api_url=os.getenv("API_URL") or None,
            api_key=os.getenv("API_KEY") or None,
            api_timeout=timeout,
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID") or None,
            notify_telegram=_as_bool(os.getenv("NOTIFY_TELEGRAM")),
            database_path=Path(os.getenv("DATABASE_PATH", "data/workflow.db")),
            reports_dir=Path(os.getenv("REPORTS_DIR", "reports")),
            logs_dir=Path(os.getenv("LOGS_DIR", "logs")),
        )
