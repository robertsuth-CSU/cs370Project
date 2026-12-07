# Contains the BudgetDAO interface, BudgetDAOImpl (Neon PostgreSQL),
# and InMemoryBudgetDAO (offline/dummy fallback):

from abc import ABC, abstractmethod
from copy import deepcopy
from uuid import UUID

from backend.backend2.db import DatabaseConnection
from backend.backend2.models import (
    DEFAULT_USER_ID,
    Budget,
    BudgetItem,
    Category,
    DateRange,
    Money,
)


class BudgetDAO(ABC):
    """Interface for Budget persistence."""

    @abstractmethod
    def findById(self, id: UUID) -> Budget | None:
        raise NotImplementedError

    @abstractmethod
    def listAll(self, user_id: str | None = None) -> list[Budget]:
        raise NotImplementedError

    @abstractmethod
    def save(self, budget: Budget) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, id: UUID) -> None:
        raise NotImplementedError


class BudgetDAOImpl(BudgetDAO):
    """Neon PostgreSQL implementation of BudgetDAO."""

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
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_categories_name_lower
                ON categories (LOWER(name));
                """
            )
            self.connection.executeUpdate(
                f"""
                CREATE TABLE IF NOT EXISTS budgets (
                    id UUID PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL DEFAULT '{DEFAULT_USER_ID}',
                    name VARCHAR(100) NOT NULL,
                    period VARCHAR(20) NOT NULL DEFAULT 'Monthly',
                    spent_cents INTEGER NOT NULL DEFAULT 0 CHECK (spent_cents >= 0),
                    period_start DATE,
                    period_end DATE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            self.connection.executeUpdate(
                f"""
                ALTER TABLE budgets
                ADD COLUMN IF NOT EXISTS user_id VARCHAR(64) NOT NULL DEFAULT '{DEFAULT_USER_ID}';
                """
            )
            self.connection.executeUpdate(
                """
                CREATE TABLE IF NOT EXISTS budget_items (
                    item_id SERIAL PRIMARY KEY,
                    budget_id UUID NOT NULL REFERENCES budgets(id) ON DELETE CASCADE,
                    category_id INTEGER NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT,
                    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
                    description VARCHAR(255) NOT NULL DEFAULT ''
                );
                """
            )

        self.connection.inTransaction(_create)

    def _get_or_create_category(self, category: Category) -> Category:
        if category.category_id is not None:
            rows = self.connection.query(
                "SELECT category_id, name FROM categories WHERE category_id = %s;",
                (category.category_id,),
            )
            if rows:
                return Category(name=rows[0]["name"], category_id=int(rows[0]["category_id"]))

        rows = self.connection.query(
            "SELECT category_id, name FROM categories WHERE LOWER(name) = LOWER(%s) LIMIT 1;",
            (category.name,),
        )
        if rows:
            return Category(name=rows[0]["name"], category_id=int(rows[0]["category_id"]))

        inserted = self.connection.query(
            "INSERT INTO categories (name) VALUES (%s) RETURNING category_id, name;",
            (category.name,),
        )
        return Category(name=inserted[0]["name"], category_id=int(inserted[0]["category_id"]))

    def _hydrate_budget(self, row: dict) -> Budget:
        budget_id = row["id"] if isinstance(row["id"], UUID) else UUID(str(row["id"]))
        period_range = (
            DateRange(start=row["period_start"], end=row["period_end"])
            if row["period_start"] and row["period_end"]
            else None
        )
        budget = Budget(
            id=budget_id,
            user_id=row.get("user_id") or DEFAULT_USER_ID,
            name=row["name"],
            period=row["period"],
            date_range=period_range,
            spent_cents=int(row["spent_cents"]),
        )
        item_rows = self.connection.query(
            """
            SELECT bi.amount_cents, bi.description, c.category_id, c.name AS category_name
            FROM budget_items bi
            JOIN categories c ON bi.category_id = c.category_id
            WHERE bi.budget_id = %s
            ORDER BY bi.item_id ASC;
            """,
            (budget.id,),
        )
        for item_row in item_rows:
            budget.addItem(
                BudgetItem(
                    amount=Money(cents=int(item_row["amount_cents"])),
                    description=item_row["description"],
                    category=Category(
                        name=item_row["category_name"],
                        category_id=int(item_row["category_id"]),
                    ),
                )
            )
        return budget

    def findById(self, id: UUID) -> Budget | None:
        rows = self.connection.query(
            """
            SELECT id, user_id, name, period, spent_cents, period_start, period_end
            FROM budgets
            WHERE id = %s;
            """,
            (id,),
        )
        if not rows:
            return None
        return self._hydrate_budget(rows[0])

    def listAll(self, user_id: str | None = None) -> list[Budget]:
        if user_id:
            rows = self.connection.query(
                """
                SELECT id, user_id, name, period, spent_cents, period_start, period_end
                FROM budgets
                WHERE user_id = %s
                ORDER BY created_at DESC;
                """,
                (user_id,),
            )
        else:
            rows = self.connection.query(
                """
                SELECT id, user_id, name, period, spent_cents, period_start, period_end
                FROM budgets
                ORDER BY created_at DESC;
                """
            )
        return [self._hydrate_budget(row) for row in rows]

    def save(self, budget: Budget) -> None:
        if self.readOnly:
            raise PermissionError("BudgetDAOImpl is in read-only mode.")

        def _persist() -> None:
            p_start = budget.date_range.start if budget.date_range else None
            p_end = budget.date_range.end if budget.date_range else None
            self.connection.executeUpdate(
                """
                INSERT INTO budgets (id, user_id, name, period, spent_cents, period_start, period_end)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE
                SET user_id = EXCLUDED.user_id,
                    name = EXCLUDED.name,
                    period = EXCLUDED.period,
                    spent_cents = EXCLUDED.spent_cents,
                    period_start = EXCLUDED.period_start,
                    period_end = EXCLUDED.period_end;
                """,
                (
                    budget.id,
                    budget.user_id,
                    budget.name,
                    budget.period,
                    budget.spent_cents,
                    p_start,
                    p_end,
                ),
            )
            self.connection.executeUpdate(
                "DELETE FROM budget_items WHERE budget_id = %s;",
                (budget.id,),
            )
            for item in budget.items:
                resolved_cat = self._get_or_create_category(item.category)
                item.category = resolved_cat
                self.connection.executeUpdate(
                    """
                    INSERT INTO budget_items (budget_id, category_id, amount_cents, description)
                    VALUES (%s, %s, %s, %s);
                    """,
                    (budget.id, resolved_cat.category_id, item.amount.cents, item.description),
                )

        self.connection.inTransaction(_persist)

    def delete(self, id: UUID) -> None:
        if self.readOnly:
            raise PermissionError("BudgetDAOImpl is in read-only mode.")
        self.connection.executeUpdate("DELETE FROM budgets WHERE id = %s;", (id,))


class InMemoryBudgetDAO(BudgetDAO):
    """In-memory BudgetDAO for quick offline testing."""

    def __init__(self) -> None:
        self._store: dict[UUID, Budget] = {}

    def findById(self, id: UUID) -> Budget | None:
        item = self._store.get(id)
        return deepcopy(item) if item is not None else None

    def listAll(self, user_id: str | None = None) -> list[Budget]:
        budgets = [deepcopy(b) for b in self._store.values()]
        if user_id is not None:
            budgets = [b for b in budgets if b.user_id == user_id]
        return budgets

    def save(self, budget: Budget) -> None:
        self._store[budget.id] = deepcopy(budget)

    def delete(self, id: UUID) -> None:
        self._store.pop(id, None)