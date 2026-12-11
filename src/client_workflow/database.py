"""SQLite persistence. Path is configurable; defaults to data/workflow.db."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from .api_client import APIResult
from .processor import ProcessedRecord

DEFAULT_DATABASE_PATH = Path("data/workflow.db")
# Backwards-compatible name from the original version.
DATABASE_PATH = DEFAULT_DATABASE_PATH


def _resolve(db_path: str | Path | None) -> Path:
    if db_path is not None:
        return Path(db_path)
    return Path(os.getenv("DATABASE_PATH", str(DEFAULT_DATABASE_PATH)))


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = _resolve(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str | Path | None = None) -> None:
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS processed_records (
                record_id TEXT PRIMARY KEY,
                customer TEXT NOT NULL,
                email TEXT NOT NULL,
                product TEXT NOT NULL,
                amount REAL NOT NULL,
                processed_at TEXT NOT NULL,
                api_success INTEGER NOT NULL,
                api_status_code INTEGER,
                external_id TEXT,
                api_error TEXT
            )
            """
        )
        connection.commit()


def save_result(record: ProcessedRecord, api_result: APIResult,
                db_path: str | Path | None = None) -> None:
    initialize_database(db_path)
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO processed_records (
                record_id, customer, email, product, amount, processed_at,
                api_success, api_status_code, external_id, api_error
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (record.record_id, record.customer, record.email, record.product,
             record.amount, record.processed_at, int(api_result.success),
             api_result.status_code, api_result.external_id, api_result.error),
        )
        connection.commit()


def get_all_results(db_path: str | Path | None = None) -> list[sqlite3.Row]:
    initialize_database(db_path)
    with get_connection(db_path) as connection:
        return connection.execute(
            "SELECT * FROM processed_records ORDER BY processed_at DESC, record_id"
        ).fetchall()


def count_results(db_path: str | Path | None = None) -> int:
    return len(get_all_results(db_path))
