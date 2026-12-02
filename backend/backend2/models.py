#Models the budget domain (Money, DateRange, Category, BudgetItem, Budget)
# and exposes a .to_dict() helper matching the fields
# used in frontend/static/js/api/budgetApi.js
# (budget_id, category_id, category_name, limit_cents, period, spent_cents, remaining_cents):

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID, uuid4

ALLOWED_PERIODS = ("Weekly", "Monthly", "Yearly")


@dataclass(frozen=True)
class Money:
    cents: int
    currency: str = "USD"

    def __post_init__(self) -> None:
        if isinstance(self.cents, bool) or not isinstance(self.cents, int):
            raise ValueError("Money cents must be an integer.")
        if self.cents < 0:
            raise ValueError("Money cents cannot be negative.")

    @classmethod
    def from_dollars(cls, value: float | int | str, currency: str = "USD") -> "Money":
        if isinstance(value, bool):
            raise ValueError("Dollar amount cannot be a boolean.")
        try:
            dec = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Invalid dollar amount: {value}") from exc
        if not dec.is_finite():
            raise ValueError("Dollar amount must be finite.")
        cents = int((dec * Decimal("100")).quantize(Decimal("1")))
        if cents <= 0:
            raise ValueError("Amount must be greater than $0.00.")
        return cls(cents=cents, currency=currency)

    def to_dollars(self) -> Decimal:
        return Decimal(self.cents) / Decimal("100")


@dataclass(frozen=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("End date cannot be earlier than start date.")


@dataclass(frozen=True)
class Category:
    name: str
    category_id: int | None = None

    def __post_init__(self) -> None:
        cleaned = self.name.strip()
        if not cleaned or len(cleaned) > 50:
            raise ValueError("Category name must be between 1 and 50 characters.")
        object.__setattr__(self, "name", cleaned)


@dataclass
class BudgetItem:
    amount: Money
    description: str
    category: Category

    def __post_init__(self) -> None:
        if self.amount.cents <= 0:
            raise ValueError("BudgetItem amount must be greater than 0 cents.")
        self.description = self.description.strip()

    def calculateBalanceImpact(self) -> int:
        return -self.amount.cents


@dataclass
class Budget:
    name: str
    period: str = "Monthly"
    date_range: DateRange | None = None
    id: UUID = field(default_factory=uuid4)
    spent_cents: int = 0
    items: list[BudgetItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        cleaned = self.name.strip()
        if not cleaned or len(cleaned) > 100:
            raise ValueError("Budget name must be between 1 and 100 characters.")
        if self.period not in ALLOWED_PERIODS:
            raise ValueError(f"Period must be one of {ALLOWED_PERIODS}.")
        if isinstance(self.spent_cents, bool) or self.spent_cents < 0:
            raise ValueError("spent_cents must be a non-negative integer.")
        self.name = cleaned

    def addItem(self, item: BudgetItem) -> None:
        if not isinstance(item, BudgetItem):
            raise TypeError("Expected a BudgetItem instance.")
        self.items.append(item)

    def removeItemByCategory(self, category_name: str) -> bool:
        target = category_name.strip().lower()
        original_len = len(self.items)
        self.items = [
            item for item in self.items if item.category.name.lower() != target
        ]
        return len(self.items) < original_len

    def total(self) -> Money:
        total_cents = sum(item.amount.cents for item in self.items)
        return Money(cents=total_cents)

    def to_dict(self) -> dict[str, Any]:
        limit_cents = self.total().cents
        primary_category = self.items[0].category if self.items else None
        return {
            "budget_id": str(self.id),
            "name": self.name,
            "category_id": primary_category.category_id if primary_category else None,
            "category_name": primary_category.name if primary_category else self.name,
            "limit_cents": limit_cents,
            "period": self.period,
            "spent_cents": self.spent_cents,
            "remaining_cents": limit_cents - self.spent_cents,
        }