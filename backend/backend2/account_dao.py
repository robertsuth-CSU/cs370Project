from abc import ABC, abstractmethod
from copy import deepcopy

from backend.backend2.db import DatabaseConnection
from backend.backend2.models import DEFAULT_USER_ID, FinancialAccount
from backend.backend2.security import decrypt_text, encrypt_text


class AccountDAO(ABC):
    """Interface for FinancialAccount persistence."""

    @abstractmethod
    def findById(self, account_id: int) -> FinancialAccount | None:
        raise NotImplementedError

    @abstractmethod
    def listAll(self, user_id: str) -> list[FinancialAccount]:
        raise NotImplementedError

    @abstractmethod
    def save(self, account: FinancialAccount) -> FinancialAccount:
        raise NotImplementedError

    @abstractmethod
    def delete(self, account_id: int) -> None:
        raise NotImplementedError


class AccountDAOImpl(AccountDAO):
    """Neon PostgreSQL implementation of AccountDAO with encrypted account numbers."""

    def __init__(self, connection: DatabaseConnection, readOnly: bool = False):
        self.connection = connection
        self.readOnly = readOnly
        if not self.readOnly:
            self._ensure_schema()

    def _ensure_schema(self) -> None:
        def _create() -> None:
            self.connection.executeUpdate(
                f"""
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id SERIAL PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL DEFAULT '{DEFAULT_USER_ID}',
                    name VARCHAR(100) NOT NULL,
                    account_type VARCHAR(30) NOT NULL DEFAULT 'Checking',
                    account_number_encrypted TEXT NOT NULL DEFAULT '',
                    balance_cents BIGINT NOT NULL DEFAULT 0,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            self.connection.executeUpdate(
                """
                ALTER TABLE accounts
                ADD COLUMN IF NOT EXISTS account_number_encrypted TEXT NOT NULL DEFAULT '';
                """
            )
            self.connection.executeUpdate(
                """
                CREATE INDEX IF NOT EXISTS idx_accounts_user_id
                ON accounts (user_id);
                """
            )

        self.connection.inTransaction(_create)

    def _hydrate(self, row: dict) -> FinancialAccount:
        decrypted_number = decrypt_text(row.get("account_number_encrypted") or "")
        return FinancialAccount(
            account_id=int(row["account_id"]),
            user_id=row.get("user_id") or DEFAULT_USER_ID,
            name=row["name"],
            account_type=row["account_type"],
            account_number=decrypted_number,
            balance_cents=int(row["balance_cents"]),
        )

    def findById(self, account_id: int) -> FinancialAccount | None:
        rows = self.connection.query(
            """
            SELECT account_id, user_id, name, account_type, account_number_encrypted, balance_cents
            FROM accounts
            WHERE account_id = %s;
            """,
            (account_id,),
        )
        return self._hydrate(rows[0]) if rows else None

    def listAll(self, user_id: str) -> list[FinancialAccount]:
        rows = self.connection.query(
            """
            SELECT account_id, user_id, name, account_type, account_number_encrypted, balance_cents
            FROM accounts
            WHERE user_id = %s
            ORDER BY account_id ASC;
            """,
            (user_id,),
        )
        return [self._hydrate(row) for row in rows]

    def save(self, account: FinancialAccount) -> FinancialAccount:
        if self.readOnly:
            raise PermissionError("AccountDAOImpl is in read-only mode.")

        encrypted_num = encrypt_text(account.account_number)
        if account.account_id is None:
            rows = self.connection.query(
                """
                INSERT INTO accounts (
                    user_id, name, account_type, account_number_encrypted, balance_cents
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING account_id;
                """,
                (
                    account.user_id,
                    account.name,
                    account.account_type,
                    encrypted_num,
                    account.balance_cents,
                ),
            )
            account.account_id = int(rows[0]["account_id"])
            return account

        self.connection.executeUpdate(
            """
            UPDATE accounts
            SET name = %s,
                account_type = %s,
                account_number_encrypted = %s,
                balance_cents = %s
            WHERE account_id = %s AND user_id = %s;
            """,
            (
                account.name,
                account.account_type,
                encrypted_num,
                account.balance_cents,
                account.account_id,
                account.user_id,
            ),
        )
        return account

    def delete(self, account_id: int) -> None:
        if self.readOnly:
            raise PermissionError("AccountDAOImpl is in read-only mode.")
        self.connection.executeUpdate(
            "DELETE FROM accounts WHERE account_id = %s;",
            (account_id,),
        )