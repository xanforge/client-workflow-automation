import sqlite3
from pathlib import Path

from .processor import ProcessedRecord
from .api_client import APIResult


DATABASE_PATH = Path("data/workflow.db")


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database() -> None:
    with get_connection() as connection:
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


def save_result(
    record: ProcessedRecord,
    api_result: APIResult,
) -> None:
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR REPLACE INTO processed_records (
                record_id,
                customer,
                email,
                product,
                amount,
                processed_at,
                api_success,
                api_status_code,
                external_id,
                api_error
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record.record_id,
                record.customer,
                record.email,
                record.product,
                record.amount,
                record.processed_at,
                int(api_result.success),
                api_result.status_code,
                api_result.external_id,
                api_result.error,
            ),
        )

        connection.commit()


def get_all_results() -> list[sqlite3.Row]:
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT *
            FROM processed_records
            ORDER BY processed_at DESC
            """
        ).fetchall()
