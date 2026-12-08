from decimal import Decimal

from backend.backend2.account_dao import AccountDAO
from backend.backend2.models import DEFAULT_USER_ID, FinancialAccount, Money


class AccountService:
    """Service layer for user financial accounts."""

    def __init__(self, accountDAO: AccountDAO):
        self.accountDAO = accountDAO

    def createAccount(
        self,
        name: str,
        account_type: str,
        initial_balance_dollars: float | int | str | Decimal = "0",
        account_number: str = "",
        user_id: str = DEFAULT_USER_ID,
    ) -> FinancialAccount:
        money = Money.from_dollars(initial_balance_dollars, allow_zero=True)
        account = FinancialAccount(
            name=name,
            account_type=account_type,
            balance_cents=money.cents,
            user_id=user_id,
            account_number=account_number,
        )
        return self.accountDAO.save(account)

    def listAccounts(self, user_id: str) -> list[FinancialAccount]:
        return self.accountDAO.listAll(user_id=user_id)

    def getAccount(self, account_id: int) -> FinancialAccount | None:
        return self.accountDAO.findById(account_id)

    def updateAccount(
        self,
        account_id: int,
        user_id: str,
        name: str | None = None,
        account_type: str | None = None,
        balance_dollars: float | int | str | Decimal | None = None,
        account_number: str | None = None,
    ) -> FinancialAccount:
        existing = self.accountDAO.findById(account_id)
        if existing is None or existing.user_id != user_id:
            raise ValueError("Account not found.")

        new_balance = (
            Money.from_dollars(balance_dollars, allow_zero=True).cents
            if balance_dollars is not None
            else existing.balance_cents
        )
        updated = FinancialAccount(
            account_id=existing.account_id,
            user_id=existing.user_id,
            name=name if name is not None else existing.name,
            account_type=account_type if account_type is not None else existing.account_type,
            balance_cents=new_balance,
            account_number=(
                account_number if account_number is not None else existing.account_number
            ),
        )
        return self.accountDAO.save(updated)

    def deleteAccount(self, account_id: int, user_id: str) -> None:
        existing = self.accountDAO.findById(account_id)
        if existing is None or existing.user_id != user_id:
            raise ValueError("Account not found.")
        self.accountDAO.delete(account_id)