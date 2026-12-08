# Models the FIN domain (Money, DateRange, Category, BudgetItem, Budget,
# Expense, User, FinancialAccount, FinancialGoal).

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID, uuid4

from backend.backend2.security import mask_account_number

ALLOWED_PERIODS = ("Weekly", "Monthly", "Yearly")
ALLOWED_TRANSACTION_TYPES = ("expense", "income")
ALLOWED_ACCOUNT_TYPES = ("Checking", "Savings", "Cash", "Credit", "Other")
DEFAULT_USER_ID = "default_user"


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
    def from_dollars(
        cls,
        value: float | int | str | Decimal,
        currency: str = "USD",
        allow_zero: bool = False,
    ) -> "Money":
        if isinstance(value, bool):
            raise ValueError("Dollar amount cannot be a boolean.")
        try:
            dec = Decimal(str(value).strip())
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"Invalid dollar amount: {value}") from exc
        if not dec.is_finite():
            raise ValueError("Dollar amount must be finite.")
        if allow_zero:
            if dec < 0:
                raise ValueError("Amount cannot be negative.")
        else:
            if dec <= 0:
                raise ValueError("Amount must be greater than $0.00.")
        if dec > Decimal("21474836.47"):
            raise ValueError("Amount is too large.")
        if dec > 0 and dec < Decimal("0.01"):
            raise ValueError("Amount must have at most two decimal places.")
        digits = dec.as_tuple().digits
        scale = -dec.as_tuple().exponent
        if scale > 2 and any(digits[-(scale - 2):]):
            raise ValueError("Amount must have at most two decimal places.")
        cents = int(dec * 100)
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
    user_id: str = DEFAULT_USER_ID
    spent_cents: int = 0
    items: list[BudgetItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        cleaned_name = self.name.strip()
        if not cleaned_name or len(cleaned_name) > 100:
            raise ValueError("Budget name must be between 1 and 100 characters.")
        if self.period not in ALLOWED_PERIODS:
            raise ValueError(f"Period must be one of {ALLOWED_PERIODS}.")
        cleaned_user = self.user_id.strip()
        if not cleaned_user:
            raise ValueError("user_id cannot be empty.")
        if isinstance(self.spent_cents, bool) or self.spent_cents < 0:
            raise ValueError("spent_cents must be a non-negative integer.")
        self.name = cleaned_name
        self.user_id = cleaned_user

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
    transaction_type: str = "expense"
    user_id: str = DEFAULT_USER_ID
    expense_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if isinstance(self.account_id, bool) or not isinstance(self.account_id, int) or self.account_id <= 0:
            raise ValueError("account_id must be a positive integer.")
        if isinstance(self.category_id, bool) or not isinstance(self.category_id, int) or self.category_id <= 0:
            raise ValueError("category_id must be a positive integer.")
        if isinstance(self.amount_cents, bool) or not isinstance(self.amount_cents, int) or self.amount_cents <= 0:
            raise ValueError("amount_cents must be a positive integer.")
        if not isinstance(self.posted_on, date):
            raise ValueError("posted_on must be a datetime.date instance.")
        normalized_type = self.transaction_type.strip().lower()
        if normalized_type not in ALLOWED_TRANSACTION_TYPES:
            raise ValueError(f"transaction_type must be one of {ALLOWED_TRANSACTION_TYPES}.")
        cleaned_user = self.user_id.strip()
        if not cleaned_user:
            raise ValueError("user_id cannot be empty.")
        self.transaction_type = normalized_type
        self.user_id = cleaned_user
        self.description = self.description.strip()

    def to_dict(self) -> dict[str, Any]:
        return {
            "expense_id": str(self.expense_id),
            "transaction_type": self.transaction_type,
            "user_id": self.user_id,
            "account_id": self.account_id,
            "category_id": self.category_id,
            "amount_cents": self.amount_cents,
            "posted_on": self.posted_on.isoformat(),
            "description": self.description,
        }


@dataclass
class User:
    username: str
    email: str
    password_hash: str
    user_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        cleaned_user = self.username.strip()
        cleaned_email = self.email.strip().lower()
        if not cleaned_user or len(cleaned_user) > 64:
            raise ValueError("Username must be between 1 and 64 characters.")
        if not cleaned_email or "@" not in cleaned_email or len(cleaned_email) > 120:
            raise ValueError("A valid email address is required.")
        if not self.password_hash:
            raise ValueError("Password hash is required.")
        self.username = cleaned_user
        self.email = cleaned_email

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": str(self.user_id),
            "username": self.username,
            "email": self.email,
        }


@dataclass
class FinancialAccount:
    name: str
    account_type: str
    balance_cents: int = 0
    user_id: str = DEFAULT_USER_ID
    account_number: str = ""
    account_id: int | None = None

    def __post_init__(self) -> None:
        cleaned_name = self.name.strip()
        if not cleaned_name or len(cleaned_name) > 100:
            raise ValueError("Account name must be between 1 and 100 characters.")
        if self.account_type not in ALLOWED_ACCOUNT_TYPES:
            raise ValueError(f"Account type must be one of {ALLOWED_ACCOUNT_TYPES}.")
        if isinstance(self.balance_cents, bool) or not isinstance(self.balance_cents, int):
            raise ValueError("balance_cents must be an integer.")
        cleaned_user = self.user_id.strip()
        if not cleaned_user:
            raise ValueError("user_id cannot be empty.")
        self.name = cleaned_name
        self.user_id = cleaned_user
        self.account_number = (self.account_number or "").strip()

    def to_dict(self) -> dict[str, Any]:
        return {
            "account_id": self.account_id,
            "user_id": self.user_id,
            "name": self.name,
            "account_type": self.account_type,
            "account_number_masked": mask_account_number(self.account_number),
            "has_account_number": bool(self.account_number),
            "balance_cents": self.balance_cents,
        }


@dataclass
class FinancialGoal:
    name: str
    target_amount_cents: int
    target_date: date
    current_amount_cents: int = 0
    user_id: str = DEFAULT_USER_ID
    goal_id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        cleaned_name = self.name.strip()
        if not cleaned_name or len(cleaned_name) > 100:
            raise ValueError("Goal name must be between 1 and 100 characters.")
        if isinstance(self.target_amount_cents, bool) or self.target_amount_cents <= 0:
            raise ValueError("target_amount_cents must be a positive integer.")
        if isinstance(self.current_amount_cents, bool) or self.current_amount_cents < 0:
            raise ValueError("current_amount_cents cannot be negative.")
        if not isinstance(self.target_date, date):
            raise ValueError("target_date must be a datetime.date instance.")
        cleaned_user = self.user_id.strip()
        if not cleaned_user:
            raise ValueError("user_id cannot be empty.")
        self.name = cleaned_name
        self.user_id = cleaned_user

    def to_dict(self) -> dict[str, Any]:
        remaining = max(self.target_amount_cents - self.current_amount_cents, 0)
        pct = (
            min(round((self.current_amount_cents / self.target_amount_cents) * 100, 1), 100.0)
            if self.target_amount_cents > 0
            else 0.0
        )
        return {
            "goal_id": str(self.goal_id),
            "user_id": self.user_id,
            "name": self.name,
            "target_amount_cents": self.target_amount_cents,
            "current_amount_cents": self.current_amount_cents,
            "remaining_amount_cents": remaining,
            "progress_percentage": pct,
            "target_date": self.target_date.isoformat(),
        }