# Service layer for Expense creation, lookup, editing, and deletion.

from datetime import date
import re
from decimal import Decimal
from uuid import UUID

from backend.backend2.expense_dao import ExpenseDAO
from backend.backend2.models import Expense, Money, owner_id


class ExpenseService:
    """Business logic layer for Expense operations."""

    def __init__(self, expenseDAO: ExpenseDAO):
        self.expenseDAO = expenseDAO

    def _parse_posted_on(self, posted_on: date | str) -> date:
        if type(posted_on) is date:
            return posted_on
        if isinstance(posted_on, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", posted_on.strip()):
            try:
                return date.fromisoformat(posted_on.strip())
            except ValueError as exc:
                raise ValueError("posted_on must be a valid calendar date.") from exc
        raise ValueError("posted_on must be a date or ISO YYYY-MM-DD string.")

    def _resolve_amount_cents(
        self,
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
    ) -> int:
        if amount_cents is not None and amount_dollars is not None:
            raise ValueError("Provide one amount, not both cents and dollars.")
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
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
        user_id: str | None = None,
    ) -> Expense:
        expense = Expense(
            user_id=owner_id(user_id),
            account_id=account_id,
            category_id=category_id,
            amount_cents=self._resolve_amount_cents(amount_cents, amount_dollars),
            posted_on=self._parse_posted_on(posted_on),
            description=description,
        )
        self.expenseDAO.save(expense)
        return expense

    def getExpense(self, expense_id: UUID, *, user_id: str | None = None) -> Expense | None:
        item = self.expenseDAO.findById(expense_id)
        if item is not None and user_id is not None and item.user_id != owner_id(user_id):
            return None
        return item

    def listExpenses(self, user_id: str | None = None) -> list[Expense]:
        scoped_user = owner_id(user_id) if user_id is not None else None
        return self.expenseDAO.listAll(user_id=scoped_user)

    def editExpense(
        self,
        expense_id: UUID,
        account_id: int | None = None,
        category_id: int | None = None,
        posted_on: date | str | None = None,
        description: str | None = None,
        amount_cents: int | None = None,
        amount_dollars: float | int | str | Decimal | None = None,
        *,
        user_id: str | None = None,
    ) -> Expense:
        existing = self.getExpense(expense_id, user_id=user_id)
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
            amount_cents=updated_cents,
            posted_on=(
                existing.posted_on if posted_on is None else self._parse_posted_on(posted_on)
            ),
            description=existing.description if description is None else description,
        )
        self.expenseDAO.save(updated)
        return updated

    def deleteExpense(self, expense_id: UUID, *, user_id: str | None = None) -> None:
        if self.getExpense(expense_id, user_id=user_id) is None:
            raise ValueError("Expense not found.")
        self.expenseDAO.delete(expense_id)
