from datetime import date
from decimal import Decimal
from uuid import UUID

from backend.backend2.goal_dao import GoalDAO
from backend.backend2.models import DEFAULT_USER_ID, FinancialGoal, Money


class GoalService:
    """Service layer for FinancialGoal creation, progress tracking, and deletion."""

    def __init__(self, goalDAO: GoalDAO):
        self.goalDAO = goalDAO

    def createGoal(
        self,
        name: str,
        target_amount_dollars: float | int | str | Decimal,
        target_date: date | str,
        current_amount_dollars: float | int | str | Decimal = "0",
        user_id: str = DEFAULT_USER_ID,
    ) -> FinancialGoal:
        target_cents = Money.from_dollars(target_amount_dollars).cents
        current_cents = Money.from_dollars(current_amount_dollars, allow_zero=True).cents
        parsed_date = (
            target_date if isinstance(target_date, date) else date.fromisoformat(str(target_date).strip())
        )
        goal = FinancialGoal(
            name=name,
            target_amount_cents=target_cents,
            current_amount_cents=current_cents,
            target_date=parsed_date,
            user_id=user_id,
        )
        self.goalDAO.save(goal)
        return goal

    def listGoals(self, user_id: str) -> list[FinancialGoal]:
        return self.goalDAO.listAll(user_id=user_id)

    def updateGoal(
        self,
        goal_id: UUID,
        user_id: str,
        name: str | None = None,
        target_amount_dollars: float | int | str | Decimal | None = None,
        current_amount_dollars: float | int | str | Decimal | None = None,
        target_date: date | str | None = None,
    ) -> FinancialGoal:
        existing = self.goalDAO.findById(goal_id)
        if existing is None or existing.user_id != user_id:
            raise ValueError("Goal not found.")

        new_target = (
            Money.from_dollars(target_amount_dollars).cents
            if target_amount_dollars is not None
            else existing.target_amount_cents
        )
        new_current = (
            Money.from_dollars(current_amount_dollars, allow_zero=True).cents
            if current_amount_dollars is not None
            else existing.current_amount_cents
        )
        new_date = (
            existing.target_date
            if target_date is None
            else (target_date if isinstance(target_date, date) else date.fromisoformat(str(target_date).strip()))
        )
        updated = FinancialGoal(
            goal_id=existing.goal_id,
            user_id=existing.user_id,
            name=name if name is not None else existing.name,
            target_amount_cents=new_target,
            current_amount_cents=new_current,
            target_date=new_date,
        )
        self.goalDAO.save(updated)
        return updated

    def deleteGoal(self, goal_id: UUID, user_id: str) -> None:
        existing = self.goalDAO.findById(goal_id)
        if existing is None or existing.user_id != user_id:
            raise ValueError("Goal not found.")
        self.goalDAO.delete(goal_id)