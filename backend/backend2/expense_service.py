# Service layer for Expense & Income transaction creation, lookup, editing, and deletion.

from datetime import date
from decimal import Decimal
from uuid import UUID

from backend.backend2.expense_dao import ExpenseDAO
from backend.backend2.models import DEFAULT_USER_ID, Expense, Money


class ExpenseService:
    """Business logic layer for Expense/Income operations."""

    def __init__(self, expenseDAO: ExpenseDAO):
        self.expenseDAO = expenseDAO

    def _resolve_user_id(self, user_id: str | None) -> str:
        resolved = (user_id or DEFAULT_USER_ID).strip()
        if not resolved:
            raise ValueError("user_id cannot be empty.")
        return resolved

    def _parse_posted_on(self, posted_on: date | str) -> date:
        if isinstance(posted_on, date):
            return posted_on
        if isinstance(posted_on, str):
            return date.fromisoformat(posted_on.strip())
        raise ValueError("posted_on must be a date or ISO YYYY-MM-DD string.")

    def _resolve_amount_cents(
        self,
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
    ) -> int:
        if amount_cents is not None:
            if isinstance(amount_cents, bool) or not isinstance(amount_cents, int) or amount_cents <= 0:
                raise ValueError("amount_cents must be a positive integer.")
            return amount_cents

        if amount_dollars is not None:
            return Money.from_dollars(amount_dollars).cents

        raise ValueError("Provide either amount_cents or amount_dollars.")

    def createExpense(
        self,
        account_id: int,
        category_id: int,
        posted_on: date | str,
        description: str = "",
        transaction_type: str = "expense",
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
        user_id: str | None = None,
    ) -> Expense:
        expense = Expense(
            user_id=self._resolve_user_id(user_id),
            account_id=account_id,
            category_id=category_id,
            transaction_type=transaction_type,
            amount_cents=self._resolve_amount_cents(amount_cents, amount_dollars),
            posted_on=self._parse_posted_on(posted_on),
            description=description,
        )
        self.expenseDAO.save(expense)
        return expense

    def getExpense(self, expense_id: UUID) -> Expense | None:
        return self.expenseDAO.findById(expense_id)

    def listExpenses(self, user_id: str | None = None) -> list[Expense]:
        scoped_user = user_id.strip() if user_id else None
        return self.expenseDAO.listAll(user_id=scoped_user)

    def editExpense(
        self,
        expense_id: UUID,
        account_id: int | None = None,
        category_id: int | None = None,
        transaction_type: str | None = None,
        posted_on: date | str | None = None,
        description: str | None = None,
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
    ) -> Expense:
        existing = self.expenseDAO.findById(expense_id)
        if existing is None:
            raise ValueError(f"Expense not found: {expense_id}")

        updated_cents = (
            existing.amount_cents
            if amount_cents is None and amount_dollars is None
            else self._resolve_amount_cents(amount_cents, amount_dollars)
        )
        updated = Expense(
            expense_id=existing.expense_id,
            user_id=existing.user_id,
            account_id=account_id if account_id is not None else existing.account_id,
            category_id=category_id if category_id is not None else existing.category_id,
            transaction_type=(
                transaction_type if transaction_type is not None else existing.transaction_type
            ),
            amount_cents=updated_cents,
            posted_on=(
                existing.posted_on if posted_on is None else self._parse_posted_on(posted_on)
            ),
            description=existing.description if description is None else description,
        )
        self.expenseDAO.save(updated)
        return updated

    def deleteExpense(self, expense_id: UUID) -> None:
        self.expenseDAO.delete(expense_id)