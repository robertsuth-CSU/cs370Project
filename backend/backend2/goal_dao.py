from abc import ABC, abstractmethod
from uuid import UUID

from backend.backend2.db import DatabaseConnection
from backend.backend2.models import DEFAULT_USER_ID, FinancialGoal


class GoalDAO(ABC):
    """Interface for FinancialGoal persistence."""

    @abstractmethod
    def findById(self, goal_id: UUID) -> FinancialGoal | None:
        raise NotImplementedError

    @abstractmethod
    def listAll(self, user_id: str) -> list[FinancialGoal]:
        raise NotImplementedError

    @abstractmethod
    def save(self, goal: FinancialGoal) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, goal_id: UUID) -> None:
        raise NotImplementedError


class GoalDAOImpl(GoalDAO):
    """Neon PostgreSQL implementation of GoalDAO."""

    def __init__(self, connection: DatabaseConnection, readOnly: bool = False):
        self.connection = connection
        self.readOnly = readOnly
        if not self.readOnly:
            self._ensure_schema()

    def _ensure_schema(self) -> None:
        def _create() -> None:
            self.connection.executeUpdate(
                f"""
                CREATE TABLE IF NOT EXISTS financial_goals (
                    goal_id UUID PRIMARY KEY,
                    user_id VARCHAR(64) NOT NULL DEFAULT '{DEFAULT_USER_ID}',
                    name VARCHAR(100) NOT NULL,
                    target_amount_cents BIGINT NOT NULL CHECK (target_amount_cents > 0),
                    current_amount_cents BIGINT NOT NULL DEFAULT 0 CHECK (current_amount_cents >= 0),
                    target_date DATE NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
                """
            )
            self.connection.executeUpdate(
                """
                CREATE INDEX IF NOT EXISTS idx_financial_goals_user_id
                ON financial_goals (user_id);
                """
            )

        self.connection.inTransaction(_create)

    def _hydrate(self, row: dict) -> FinancialGoal:
        gid = row["goal_id"] if isinstance(row["goal_id"], UUID) else UUID(str(row["goal_id"]))
        return FinancialGoal(
            goal_id=gid,
            user_id=row.get("user_id") or DEFAULT_USER_ID,
            name=row["name"],
            target_amount_cents=int(row["target_amount_cents"]),
            current_amount_cents=int(row["current_amount_cents"]),
            target_date=row["target_date"],
        )

    def findById(self, goal_id: UUID) -> FinancialGoal | None:
        rows = self.connection.query(
            """
            SELECT goal_id, user_id, name, target_amount_cents, current_amount_cents, target_date
            FROM financial_goals
            WHERE goal_id = %s;
            """,
            (goal_id,),
        )
        return self._hydrate(rows[0]) if rows else None

    def listAll(self, user_id: str) -> list[FinancialGoal]:
        rows = self.connection.query(
            """
            SELECT goal_id, user_id, name, target_amount_cents, current_amount_cents, target_date
            FROM financial_goals
            WHERE user_id = %s
            ORDER BY target_date ASC, created_at DESC;
            """,
            (user_id,),
        )
        return [self._hydrate(row) for row in rows]

    def save(self, goal: FinancialGoal) -> None:
        if self.readOnly:
            raise PermissionError("GoalDAOImpl is in read-only mode.")
        self.connection.executeUpdate(
            """
            INSERT INTO financial_goals (
                goal_id, user_id, name, target_amount_cents, current_amount_cents, target_date
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (goal_id) DO UPDATE
            SET name = EXCLUDED.name,
                target_amount_cents = EXCLUDED.target_amount_cents,
                current_amount_cents = EXCLUDED.current_amount_cents,
                target_date = EXCLUDED.target_date;
            """,
            (
                goal.goal_id,
                goal.user_id,
                goal.name,
                goal.target_amount_cents,
                goal.current_amount_cents,
                goal.target_date,
            ),
        )

    def delete(self, goal_id: UUID) -> None:
        if self.readOnly:
            raise PermissionError("GoalDAOImpl is in read-only mode.")
        self.connection.executeUpdate(
            "DELETE FROM financial_goals WHERE goal_id = %s;",
            (goal_id,),
        )