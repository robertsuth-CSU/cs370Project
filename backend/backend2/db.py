# Implements DatabaseConnection for Neon PostgreSQL with
# automatic reconnects and transaction support.

from typing import Any, Callable, Sequence, TypeVar

import psycopg
from psycopg.rows import dict_row

from backend.backend2.config import get_database_url

T = TypeVar("T")


class DatabaseConnection:
    """Shared Neon PostgreSQL connection wrapper."""

    def __init__(self, url: str | None = None):
        self.url: str = get_database_url(url)
        self._conn: psycopg.Connection | None = None
        self.opened: bool = False
        self._in_transaction: bool = False

    def open(self) -> None:
        if self._conn is None or self._conn.closed:
            self._conn = psycopg.connect(
                self.url,
                row_factory=dict_row,
                autocommit=True,
            )
            self.opened = True

    def close(self) -> None:
        if self._conn is not None and not self._conn.closed:
            self._conn.close()
        self.opened = False

    def _ensure_open(self) -> psycopg.Connection:
        if self._conn is None or self._conn.closed:
            self.open()
        assert self._conn is not None
        return self._conn

    def _reconnect(self) -> psycopg.Connection:
        try:
            self.close()
        except psycopg.Error:
            pass
        self.open()
        assert self._conn is not None
        return self._conn

    def query(self, sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
        conn = self._ensure_open()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall()) if cur.description else []
        except psycopg.OperationalError:
            if self._in_transaction:
                raise
            conn = self._reconnect()
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return list(cur.fetchall()) if cur.description else []

    def executeUpdate(self, sql: str, params: Sequence[Any] | None = None) -> int:
        conn = self._ensure_open()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.rowcount
        except psycopg.OperationalError:
            if self._in_transaction:
                raise
            conn = self._reconnect()
            with conn.cursor() as cur:
                cur.execute(sql, params)
                return cur.rowcount

    def execute(self, query: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
        return self.query(query, params)

    def inTransaction(self, work: Callable[[], T]) -> T:
        if self._in_transaction:
            return work()

        for attempt in range(2):
            conn = self._ensure_open()
            self._in_transaction = True
            try:
                with conn.transaction():
                    return work()
            except psycopg.OperationalError:
                if attempt == 1:
                    raise
                self._reconnect()
            finally:
                self._in_transaction = False
        raise RuntimeError("Transaction retry loop exited unexpectedly.")

    def __enter__(self) -> "DatabaseConnection":
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()