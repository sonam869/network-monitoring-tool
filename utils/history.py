"""SQLite persistence for diagnostic history and test reports."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable
import json

DATABASE_PATH = Path(__file__).resolve().parent.parent / "data" / "network_monitor.db"


def get_connection() -> sqlite3.Connection:
    """Create a database connection and ensure the parent folder exists."""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=5,
    )
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    """Create database tables if they do not already exist."""
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS diagnostic_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                diagnostic_type TEXT NOT NULL,
                target TEXT NOT NULL,
                status TEXT NOT NULL,
                latency_ms REAL,
                status_code INTEGER,
                details TEXT,
                error TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS test_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_name TEXT NOT NULL,
                test_type TEXT NOT NULL,
                status TEXT NOT NULL,
                error TEXT,
                details TEXT,
                created_at TEXT NOT NULL
            );
            """
        )


def add_diagnostic(
    diagnostic_type: str,
    target: str,
    status: str,
    latency_ms: float | None = None,
    status_code: int | None = None,
    details: dict | list | str | None = None,
    error: str | None = None,
    created_at: str | None = None,
) -> int:
    """Insert one diagnostic result and return its database ID."""
    from datetime import datetime

    if created_at is None:
        created_at = datetime.now().isoformat(timespec="seconds")

    details_text = None
    if details is not None:
        if isinstance(details, (dict, list)):
            details_text = json.dumps(details, ensure_ascii=False)
        else:
            details_text = str(details)

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO diagnostic_history (
                diagnostic_type,
                target,
                status,
                latency_ms,
                status_code,
                details,
                error,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                diagnostic_type,
                target[:500],
                status,
                latency_ms,
                status_code,
                details_text,
                error[:2000] if error else None,
                created_at,
            ),
        )

    return int(cursor.lastrowid)


def get_diagnostic_history(limit: int = 100) -> list[dict]:
    """Return recent diagnostics in newest-first order."""
    limit = max(1, min(limit, 1000))

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                diagnostic_type,
                target,
                status,
                latency_ms,
                status_code,
                details,
                error,
                created_at
            FROM diagnostic_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def add_test_report(
    test_name: str,
    test_type: str,
    status: str,
    error: str | None = None,
    details: dict | list | str | None = None,
    created_at: str | None = None,
) -> int:
    """Insert a test execution report."""
    from datetime import datetime

    if status not in {"Pass", "Fail"}:
        raise ValueError("Test status must be 'Pass' or 'Fail'.")

    if created_at is None:
        created_at = datetime.now().isoformat(timespec="seconds")

    details_text = None
    if details is not None:
        if isinstance(details, (dict, list)):
            details_text = json.dumps(details, ensure_ascii=False)
        else:
            details_text = str(details)

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO test_reports (
                test_name,
                test_type,
                status,
                error,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                test_name,
                test_type,
                status,
                error[:2000] if error else None,
                details_text,
                created_at,
            ),
        )

    return int(cursor.lastrowid)


def get_test_reports(limit: int = 100) -> list[dict]:
    """Return recent test reports in newest-first order."""
    limit = max(1, min(limit, 1000))

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                test_name,
                test_type,
                status,
                error,
                details,
                created_at
            FROM diagnostic_history
            WHERE 1 = 0
            """
        ).fetchall()

    # The preceding placeholder query is replaced below so test reports
    # can be queried from the correct table.
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                test_name,
                test_type,
                status,
                error,
                details,
                created_at
            FROM test_reports
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def clear_diagnostic_history() -> None:
    """Remove saved diagnostic history."""
    with get_connection() as connection:
        connection.execute("DELETE FROM diagnostic_history")


def clear_test_reports() -> None:
    """Remove saved test reports."""
    with get_connection() as connection:
        connection.execute("DELETE FROM test_reports")