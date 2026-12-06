# Service layer for Budget creation, item management, and live period spending calculation.

from calendar import monthrange
from datetime import date, timedelta
from uuid import UUID

from backend.backend2.budget_dao import BudgetDAO
from backend.backend2.expense_dao import ExpenseDAO
from backend.backend2.models import (
    DEFAULT_USER_ID,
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
        resolved_user = (user_id or DEFAULT_USER_ID).strip()
        if not resolved_user:
            raise ValueError("user_id cannot be empty.")

        budget = Budget(
            name=name,
            period=period,
            date_range=date_range,
            user_id=resolved_user,
        )
        seen_categories: set[str] = set()

        for item in items or []:
            key = item.category.name.lower()
            if key in seen_categories:
                raise ValueError(f"Duplicate category in budget: '{item.category.name}'")
            seen_categories.add(key)
            budget.addItem(item)

        self.budgetDAO.save(budget)
        return self._populate_spending(budget, reference_date=reference_date)

    def removeBudgetItemByCategory(
        self,
        budget_id: UUID,
        category_name: str,
        reference_date: date | None = None,
    ) -> Budget:
        budget = self.budgetDAO.findById(budget_id)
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
    ) -> Budget | None:
        budget = self.budgetDAO.findById(id)
        if budget is None:
            return None
        return self._populate_spending(budget, reference_date=reference_date)

    def listBudgets(
        self,
        user_id: str | None = None,
        reference_date: date | None = None,
    ) -> list[Budget]:
        scoped_user = user_id.strip() if user_id else None
        budgets = self.budgetDAO.listAll(user_id=scoped_user)
        return [
            self._populate_spending(budget, reference_date=reference_date)
            for budget in budgets
        ]

    def updateBudget(
        self,
        budget: Budget,
        reference_date: date | None = None,
    ) -> Budget:
        self.budgetDAO.save(budget)
        return self._populate_spending(budget, reference_date=reference_date)

    def deleteBudget(self, id: UUID) -> None:
        self.budgetDAO.delete(id)