# Models the budget and expense domain (Money, DateRange, Category, BudgetItem, Budget, Expense)
# and exposes .to_dict() helpers aligned with the frontend JSON structures.

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID, uuid4

ALLOWED_PERIODS = ("Weekly", "Monthly", "Yearly")
DEFAULT_USER_ID = "default_user"
MAX_STORED_CENTS = 2_147_483_647  # PostgreSQL INTEGER used for individual amounts


def owner_id(value: str | None = None) -> str:
    if value is None:
        return DEFAULT_USER_ID
    return clean_text(value, "user_id", 64)


def clean_text(value: str, field_name: str, max_length: int, *, required: bool = True) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text.")
    cleaned = value.strip()
    if (required and not cleaned) or len(cleaned) > max_length:
        message = f"{field_name} must be between 1 and {max_length} characters." if required else f"{field_name} must be at most {max_length} characters."
        raise ValueError(message)
    return cleaned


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
    def from_dollars(cls, value: float | int | str | Decimal, currency: str = "USD") -> "Money":
        if isinstance(value, bool):
            raise ValueError("Dollar amount cannot be a boolean.")
        try:
            dec = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Invalid dollar amount: {value}") from exc
        if not dec.is_finite():
            raise ValueError("Dollar amount must be finite.")
        if not Decimal(0) < dec <= Decimal(MAX_STORED_CENTS) / 100:
            raise ValueError("Amount must be between $0.01 and $21,474,836.47.")
        # int truncates. Comparing back to the original prevents silent rounding.
        cents = int(dec * 100)
        if Decimal(cents) / 100 != dec:
            raise ValueError("Amount must have at most two decimal places.")
        return cls(cents=cents, currency=currency)

    def to_dollars(self) -> Decimal:
        return Decimal(self.cents) / Decimal("100")


@dataclass(frozen=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self) -> None:
        if type(self.start) is not date or type(self.end) is not date:
            raise ValueError("Date range start and end must be dates.")
        if self.end < self.start:
            raise ValueError("End date cannot be earlier than start date.")


@dataclass(frozen=True)
class Category:
    name: str
    category_id: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", clean_text(self.name, "Category name", 50))
        if self.category_id is not None and (type(self.category_id) is not int or self.category_id <= 0):
            raise ValueError("category_id must be a positive integer.")


@dataclass
class BudgetItem:
    amount: Money
    description: str
    category: Category

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if not isinstance(self.amount, Money) or not 0 < self.amount.cents <= MAX_STORED_CENTS:
            raise ValueError("Budget item must have a positive amount within the supported range.")
        if not isinstance(self.category, Category):
            raise ValueError("Budget item needs a valid category.")
        self.description = clean_text(self.description, "Description", 255, required=False)

    def calculateBalanceImpact(self) -> int:
        return -self.amount.cents


@dataclass
class Budget:
    name: str
    period: str = "Monthly"
    date_range: DateRange | None = None
    id: UUID = field(default_factory=uuid4)
    user_id: str = DEFAULT_USER_ID
    spent_cents: int = 0
    items: list[BudgetItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        self.name = clean_text(self.name, "Budget name", 100)
        if self.period not in ALLOWED_PERIODS:
            raise ValueError(f"Period must be one of {ALLOWED_PERIODS}.")
        self.user_id = owner_id(self.user_id)
        if type(self.spent_cents) is not int or self.spent_cents < 0:
            raise ValueError("spent_cents must be a non-negative integer.")
        if self.date_range is not None and not isinstance(self.date_range, DateRange):
            raise ValueError("Budget date range must be a DateRange.")
        ids, names = set(), set()
        if not isinstance(self.items, list):
            raise ValueError("Budget items must be a list.")
        for item in self.items:
            if not isinstance(item, BudgetItem):
                raise ValueError("Expected a BudgetItem instance.")
            item.validate()
            cid, name = item.category.category_id, item.category.name.casefold()
            if name in names or (cid is not None and cid in ids):
                raise ValueError(f"Duplicate category in budget: '{item.category.name}'")
            names.add(name)
            if cid is not None:
                ids.add(cid)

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
            "user_id": self.user_id,
            "name": self.name,
            "category_id": primary_category.category_id if primary_category else None,
            "category_name": primary_category.name if primary_category else self.name,
            "limit_cents": limit_cents,
            "period": self.period,
            "spent_cents": self.spent_cents,
            "remaining_cents": limit_cents - self.spent_cents,
        }


@dataclass
class Expense:
    account_id: int
    category_id: int
    amount_cents: int
    posted_on: date
    description: str = ""
    user_id: str = DEFAULT_USER_ID
    expense_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if isinstance(self.account_id, bool) or not isinstance(self.account_id, int) or self.account_id <= 0:
            raise ValueError("account_id must be a positive integer.")
        if isinstance(self.category_id, bool) or not isinstance(self.category_id, int) or self.category_id <= 0:
            raise ValueError("category_id must be a positive integer.")
        if isinstance(self.amount_cents, bool) or not isinstance(self.amount_cents, int) or not 0 < self.amount_cents <= MAX_STORED_CENTS:
            raise ValueError("amount_cents must be a positive integer within the supported range.")
        if type(self.posted_on) is not date:
            raise ValueError("posted_on must be a calendar date.")
        self.user_id = owner_id(self.user_id)
        self.description = clean_text(self.description, "Description", 255, required=False)

    def to_dict(self) -> dict[str, Any]:
        return {
            "expense_id": str(self.expense_id),
            "user_id": self.user_id,
            "account_id": self.account_id,
            "category_id": self.category_id,
            "amount_cents": self.amount_cents,
            "posted_on": self.posted_on.isoformat(),
            "description": self.description,
        }
