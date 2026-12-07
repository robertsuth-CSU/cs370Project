# Service layer for Budget creation, item management, and live period spending calculation.

from calendar import monthrange
from datetime import date, timedelta
from uuid import UUID

from backend.backend2.budget_dao import BudgetDAO
from backend.backend2.expense_dao import ExpenseDAO
from backend.backend2.models import (
    ALLOWED_PERIODS,
    owner_id,
    Budget,
    BudgetItem,
    DateRange,
)


def get_period_date_range(period: str, reference_date: date | None = None) -> DateRange:
    """Returns [start, end] for Weekly (Mon-Sun), Monthly (calendar month), or Yearly."""
    ref = reference_date or date.today()
    normalized = period.strip().capitalize()

    if normalized == "Weekly":
        start = ref - timedelta(days=ref.weekday())  # Monday = 0
        end = start + timedelta(days=6)              # Sunday
        return DateRange(start=start, end=end)

    if normalized == "Monthly":
        _, last_day = monthrange(ref.year, ref.month)
        return DateRange(
            start=date(ref.year, ref.month, 1),
            end=date(ref.year, ref.month, last_day),
        )

    if normalized == "Yearly":
        return DateRange(
            start=date(ref.year, 1, 1),
            end=date(ref.year, 12, 31),
        )

    raise ValueError(f"Unsupported budget period: '{period}'")


class DuplicateBudgetError(ValueError):
    """A recurring rule already exists for the owner's category and period."""


class BudgetService:
    """Service layer for Budget operations and live expense aggregation."""

    def __init__(
        self,
        budgetDAO: BudgetDAO,
        expenseDAO: ExpenseDAO | None = None,
    ):
        self.budgetDAO = budgetDAO
        self.expenseDAO = expenseDAO

    def _populate_spending(
        self,
        budget: Budget,
        reference_date: date | None = None,
    ) -> Budget:
        if self.expenseDAO is None:
            budget.spent_cents = 0
            return budget

        window = budget.date_range or get_period_date_range(budget.period, reference_date)
        category_ids = {
            item.category.category_id
            for item in budget.items
            if item.category.category_id is not None
        }

        if not category_ids:
            budget.spent_cents = 0
            return budget

        total_spent = 0
        for cat_id in category_ids:
            total_spent += self.expenseDAO.sumSpentCents(
                user_id=budget.user_id,
                category_id=cat_id,
                start_date=window.start,
                end_date=window.end,
            )

        budget.spent_cents = total_spent
        return budget

    def createBudget(
        self,
        name: str,
        period: str = "Monthly",
        items: list[BudgetItem] | None = None,
        date_range: DateRange | None = None,
        user_id: str | None = None,
        reference_date: date | None = None,
    ) -> Budget:
        budget = Budget(
            name=name,
            period=period,
            date_range=date_range,
            user_id=owner_id(user_id),
            items=list(items or []),
        )
        self._check_recurring_rule(budget)
        self.budgetDAO.save(budget)
        return self._populate_spending(budget, reference_date=reference_date)

    def _check_recurring_rule(self, budget: Budget) -> None:
        if budget.date_range is not None or not budget.items:
            return
        ids = {item.category.category_id for item in budget.items if item.category.category_id is not None}
        names = {item.category.name.casefold() for item in budget.items}
        for other in self.budgetDAO.listAll(user_id=budget.user_id):
            if other.id == budget.id or other.period != budget.period or other.date_range is not None:
                continue
            if any(item.category.category_id in ids or item.category.name.casefold() in names
                   for item in other.items):
                raise DuplicateBudgetError("This category already has a budget for that period.")

    def removeBudgetItemByCategory(
        self,
        budget_id: UUID,
        category_name: str,
        reference_date: date | None = None,
        *,
        user_id: str | None = None,
    ) -> Budget:
        budget = self.getBudget(budget_id, reference_date, user_id=user_id)
        if budget is None:
            raise ValueError(f"Budget not found: {budget_id}")

        removed = budget.removeItemByCategory(category_name)
        if not removed:
            raise ValueError(
                f"Category '{category_name}' was not found in budget '{budget.name}'."
            )

        self.budgetDAO.save(budget)
        return self._populate_spending(budget, reference_date=reference_date)

    def getBudget(
        self,
        id: UUID,
        reference_date: date | None = None,
        *,
        user_id: str | None = None,
    ) -> Budget | None:
        budget = self.budgetDAO.findById(id)
        if budget is None or (user_id is not None and budget.user_id != owner_id(user_id)):
            return None
        return self._populate_spending(budget, reference_date=reference_date)

    def listBudgets(
        self,
        user_id: str | None = None,
        reference_date: date | None = None,
    ) -> list[Budget]:
        scoped_user = owner_id(user_id) if user_id is not None else None
        budgets = self.budgetDAO.listAll(user_id=scoped_user)
        return [
            self._populate_spending(budget, reference_date=reference_date)
            for budget in budgets
        ]

    def getOverview(self, user_id: str, reference_date: date, period: str = "Monthly") -> dict:
        """Build the cards and the selected-period summary from the same service data."""
        if period not in ALLOWED_PERIODS:
            raise ValueError(f"Period must be one of {ALLOWED_PERIODS}.")
        cards = []
        summary = dict(limit_cents=0, spent_cents=0, remaining_cents=0)
        for budget in self.listBudgets(user_id, reference_date):
            window = budget.date_range or get_period_date_range(budget.period, reference_date)
            card = budget.to_dict()
            card.update(period_start=window.start.isoformat(), period_end=window.end.isoformat())
            cards.append(card)
            if budget.period == period:
                for key in summary:
                    summary[key] += card[key]
        return {"budgets": cards, "summary": summary}

    def updateBudget(
        self,
        budget: Budget,
        reference_date: date | None = None,
        *,
        user_id: str | None = None,
    ) -> Budget:
        budget.validate()
        previous = self.budgetDAO.findById(budget.id)
        if (previous is None or previous.user_id != budget.user_id
                or (user_id is not None and previous.user_id != owner_id(user_id))):
            raise ValueError("Budget not found.")
        self._check_recurring_rule(budget)
        # Spending is derived from expenses, not a client-supplied value or persisted snapshot.
        budget.spent_cents = 0
        self.budgetDAO.save(budget)
        return self._populate_spending(budget, reference_date=reference_date)

    def deleteBudget(self, id: UUID, *, user_id: str | None = None) -> None:
        if self.getBudget(id, user_id=user_id) is None:
            raise ValueError("Budget not found.")
        self.budgetDAO.delete(id)
