# Contains the ExpenseDAO interface, ExpenseDAOImpl (Neon PostgreSQL),
# and InMemoryExpenseDAO (offline/dummy fallback):

from abc import ABC, abstractmethod
from copy import deepcopy
from datetime import date
from uuid import UUID

from backend.backend2.db import DatabaseConnection
from backend.backend2.models import DEFAULT_USER_ID, Expense


class ExpenseDAO(ABC):
    """Interface for Expense/Transaction persistence."""

    @abstractmethod
    def findById(self, expense_id: UUID) -> Expense | None:
        raise NotImplementedError

    @abstractmethod
    def listAll(self, user_id: str | None = None) -> list[Expense]:
        raise NotImplementedError

    @abstractmethod
    def save(self, expense: Expense) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, expense_id: UUID) -> None:
        raise NotImplementedError

    @abstractmethod
    def sumSpentCents(
        self,
        user_id: str,
        category_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        """Sums matching expense transactions across all accounts for [start_date, end_date]."""
        raise NotImplementedError


class ExpenseDAOImpl(ExpenseDAO):
    """Neon PostgreSQL implementation of ExpenseDAO."""

    def __init__(self, connection: DatabaseConnection, readOnly: bool = False):
        self.connection = connection
        self.readOnly = readOnly
        if not self.readOnly:
            self._ensure_schema()

    def _ensure_schema(self) -> None:
        def _create() -> None:
            self.connection.executeUpdate(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    category_id SERIAL PRIMARY KEY,
                    name VARCHAR(50) NOT NULL
                );
                """
            )
            self.connection.executeUpdate(
                f"""
                CREATE TABLE IF NOT EXISTS expenses (
                    expense_id UUID PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL DEFAULT '{DEFAULT_USER_ID}',
                    account_id INTEGER NOT NULL CHECK (account_id > 0),
                    category_id INTEGER NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
                    transaction_type VARCHAR(16) NOT NULL DEFAULT 'expense',
                    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                    posted_on DATE NOT NULL,
                    description VARCHAR(255) NOT NULL DEFAULT '',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            self.connection.executeUpdate(
                """
                ALTER TABLE expenses
                ADD COLUMN IF NOT EXISTS transaction_type VARCHAR(16) NOT NULL DEFAULT 'expense';
                """
            )
            self.connection.executeUpdate(
                """
                CREATE INDEX IF NOT EXISTS idx_expenses_user_category_date
                ON expenses (user_id, category_id, posted_on);
                """
            )

        self.connection.inTransaction(_create)

    def _hydrate_expense(self, row: dict) -> Expense:
        exp_id = (
            row["expense_id"]
            if isinstance(row["expense_id"], UUID)
            else UUID(str(row["expense_id"]))
        )
        return Expense(
            expense_id=exp_id,
            user_id=row.get("user_id") or DEFAULT_USER_ID,
            account_id=int(row["account_id"]),
            category_id=int(row["category_id"]),
            transaction_type=row.get("transaction_type") or "expense",
            amount_cents=int(row["amount_cents"]),
            posted_on=row["posted_on"],
            description=row["description"] or "",
        )

    def findById(self, expense_id: UUID) -> Expense | None:
        rows = self.connection.query(
            """
            SELECT expense_id, user_id, account_id, category_id, transaction_type,
                   amount_cents, posted_on, description
            FROM expenses
            WHERE expense_id = %s;
            """,
            (expense_id,),
        )
        if not rows:
            return None
        return self._hydrate_expense(rows[0])

    def listAll(self, user_id: str | None = None) -> list[Expense]:
        if user_id:
            rows = self.connection.query(
                """
                SELECT expense_id, user_id, account_id, category_id, transaction_type,
                       amount_cents, posted_on, description
                FROM expenses
                WHERE user_id = %s
                ORDER BY posted_on DESC, created_at DESC;
                """,
                (user_id,),
            )
        else:
            rows = self.connection.query(
                """
                SELECT expense_id, user_id, account_id, category_id, transaction_type,
                       amount_cents, posted_on, description
                FROM expenses
                ORDER BY posted_on DESC, created_at DESC;
                """
            )
        return [self._hydrate_expense(row) for row in rows]

    def save(self, expense: Expense) -> None:
        if self.readOnly:
            raise PermissionError("ExpenseDAOImpl is in read-only mode.")

        self.connection.executeUpdate(
            """
            INSERT INTO expenses (
                expense_id, user_id, account_id, category_id, transaction_type,
                amount_cents, posted_on, description
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (expense_id) DO UPDATE
            SET user_id = EXCLUDED.user_id,
                account_id = EXCLUDED.account_id,
                category_id = EXCLUDED.category_id,
                transaction_type = EXCLUDED.transaction_type,
                amount_cents = EXCLUDED.amount_cents,
                posted_on = EXCLUDED.posted_on,
                description = EXCLUDED.description;
            """,
            (
                expense.expense_id,
                expense.user_id,
                expense.account_id,
                expense.category_id,
                expense.transaction_type,
                expense.amount_cents,
                expense.posted_on,
                expense.description,
            ),
        )

    def delete(self, expense_id: UUID) -> None:
        if self.readOnly:
            raise PermissionError("ExpenseDAOImpl is in read-only mode.")
        self.connection.executeUpdate(
            "DELETE FROM expenses WHERE expense_id = %s;",
            (expense_id,),
        )

    def sumSpentCents(
        self,
        user_id: str,
        category_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        rows = self.connection.query(
            """
            SELECT COALESCE(SUM(amount_cents), 0) AS total_cents
            FROM expenses
            WHERE user_id = %s
              AND category_id = %s
              AND transaction_type = 'expense'
              AND posted_on >= %s
              AND posted_on <= %s;
            """,
            (user_id, category_id, start_date, end_date),
        )
        return int(rows[0]["total_cents"]) if rows else 0


class InMemoryExpenseDAO(ExpenseDAO):
    """In-memory ExpenseDAO for quick offline testing."""

    def __init__(self) -> None:
        self._store: dict[UUID, Expense] = {}

    def findById(self, expense_id: UUID) -> Expense | None:
        item = self._store.get(expense_id)
        return deepcopy(item) if item is not None else None

    def listAll(self, user_id: str | None = None) -> list[Expense]:
        expenses = [deepcopy(e) for e in self._store.values()]
        if user_id is not None:
            expenses = [e for e in expenses if e.user_id == user_id]
        return sorted(expenses, key=lambda e: e.posted_on, reverse=True)

    def save(self, expense: Expense) -> None:
        self._store[expense.expense_id] = deepcopy(expense)

    def delete(self, expense_id: UUID) -> None:
        self._store.pop(expense_id, None)

    def sumSpentCents(
        self,
        user_id: str,
        category_id: int,
        start_date: date,
        end_date: date,
    ) -> int:
        return sum(
            e.amount_cents
            for e in self._store.values()
            if e.user_id == user_id
            and e.category_id == category_id
            and e.transaction_type == "expense"
            and start_date <= e.posted_on <= end_date
        )