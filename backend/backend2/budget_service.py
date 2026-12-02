#Encapsulates budget creation, lookup, listing, updating,
# and deletion using only BudgetDAO:

from uuid import UUID

from backend.backend2.budget_dao import BudgetDAO
from backend.backend2.models import Budget, BudgetItem, DateRange


class BudgetService:
    """Service layer for Budget operations."""

    def __init__(self, budgetDAO: BudgetDAO):
        self.budgetDAO = budgetDAO

    def createBudget(
        self,
        name: str,
        period: str = "Monthly",
        items: list[BudgetItem] | None = None,
        date_range: DateRange | None = None,
    ) -> Budget:
        budget = Budget(name=name, period=period, date_range=date_range)
        seen_categories: set[str] = set()

        for item in items or []:
            key = item.category.name.lower()
            if key in seen_categories:
                raise ValueError(f"Duplicate category in budget: '{item.category.name}'")
            seen_categories.add(key)
            budget.addItem(item)

        self.budgetDAO.save(budget)
        return budget

    def removeBudgetItemByCategory(self, budget_id: UUID, category_name: str) -> Budget:
        budget = self.budgetDAO.findById(budget_id)
        if budget is None:
            raise ValueError(f"Budget not found: {budget_id}")

        removed = budget.removeItemByCategory(category_name)
        if not removed:
            raise ValueError(
                f"Category '{category_name}' was not found in budget '{budget.name}'."
            )

        self.budgetDAO.save(budget)
        return budget

    def getBudget(self, id: UUID) -> Budget | None:
        return self.budgetDAO.findById(id)

    def listBudgets(self) -> list[Budget]:
        return self.budgetDAO.listAll()

    def updateBudget(self, budget: Budget) -> Budget:
        self.budgetDAO.save(budget)
        return budget

    def deleteBudget(self, id: UUID) -> None:
        self.budgetDAO.delete(id)