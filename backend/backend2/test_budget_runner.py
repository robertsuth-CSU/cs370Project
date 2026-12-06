# Standalone terminal script to test BudgetService + ExpenseService together
# on Neon PostgreSQL (or flip USE_NEON = False to test in memory).

from datetime import date
from decimal import Decimal
from uuid import UUID

from backend.backend2.budget_dao import BudgetDAOImpl, InMemoryBudgetDAO
from backend.backend2.budget_service import BudgetService
from backend.backend2.db import DatabaseConnection
from backend.backend2.expense_dao import ExpenseDAOImpl, InMemoryExpenseDAO
from backend.backend2.expense_service import ExpenseService
from backend.backend2.models import (
    DEFAULT_USER_ID,
    BudgetItem,
    Category,
    Money,
)

USE_NEON = True


def prompt_single_budget_item() -> list[BudgetItem]:
    cat_name = input("  Category name (e.g., Food): ").strip()
    if not cat_name:
        return []
    raw_cat_id = input("  Existing Category ID (optional, press Enter for auto): ").strip()
    cat_id = int(raw_cat_id) if raw_cat_id else None
    raw_limit = input("  Budget limit ($): ").strip()
    desc = input("  Description (optional): ").strip()
    return [
        BudgetItem(
            amount=Money.from_dollars(Decimal(raw_limit)),
            description=desc,
            category=Category(name=cat_name, category_id=cat_id),
        )
    ]


def main_menu(
    budget_service: BudgetService,
    expense_service: ExpenseService,
    user_id: str = DEFAULT_USER_ID,
) -> None:
    last_budget_id: UUID | None = None
    last_expense_id: UUID | None = None

    while True:
        print(f"\n--- backend2 Budget & Expense Tester (user: {user_id}) ---")
        print("1. Create Budget")
        print("2. List All Budgets (with live spent_cents & remaining_cents)")
        print("3. Get Budget by ID")
        print("4. Add Item & Save Budget")
        print("5. Remove Item/Category from Budget")
        print("6. Delete Budget by ID")
        print("7. Create Expense")
        print("8. List Expenses")
        print("9. Edit Expense (e.g., change posted_on date or amount)")
        print("10. Delete Expense by ID")
        print("11. Exit")
        choice = input("Choice: ").strip()

        try:
            if choice == "1":
                name = input("Budget name (e.g., Food): ").strip()
                period = (
                    input("Period [Weekly/Monthly/Yearly] (default Monthly): ").strip()
                    or "Monthly"
                )
                items = prompt_single_budget_item()
                created = budget_service.createBudget(
                    name=name,
                    period=period,
                    items=items,
                    user_id=user_id,
                )
                last_budget_id = created.id
                print("Created:", created.to_dict())

            elif choice == "2":
                for b in budget_service.listBudgets(user_id=user_id):
                    print(b.to_dict())

            elif choice == "3":
                raw_id = (
                    input(f"Budget ID [{last_budget_id or ''}]: ").strip()
                    or str(last_budget_id or "")
                )
                found = budget_service.getBudget(UUID(raw_id))
                print(found.to_dict() if found else "Budget not found.")

            elif choice == "4":
                raw_id = (
                    input(f"Budget ID [{last_budget_id or ''}]: ").strip()
                    or str(last_budget_id or "")
                )
                found = budget_service.getBudget(UUID(raw_id))
                if not found:
                    print("Budget not found.")
                    continue
                new_items = prompt_single_budget_item()
                for item in new_items:
                    found.addItem(item)
                budget_service.updateBudget(found)
                print("Updated:", found.to_dict())

            elif choice == "5":
                raw_id = (
                    input(f"Budget ID [{last_budget_id or ''}]: ").strip()
                    or str(last_budget_id or "")
                )
                cat_name = input("Category name to remove from budget: ").strip()
                updated = budget_service.removeBudgetItemByCategory(
                    UUID(raw_id), cat_name
                )
                print("Updated:", updated.to_dict())

            elif choice == "6":
                raw_id = (
                    input(f"Budget ID [{last_budget_id or ''}]: ").strip()
                    or str(last_budget_id or "")
                )
                target_id = UUID(raw_id)
                if budget_service.getBudget(target_id) is None:
                    print(f"Budget not found: {target_id}")
                    continue
                budget_service.deleteBudget(target_id)
                if last_budget_id == target_id:
                    last_budget_id = None
                print(f"Deleted budget: {target_id}")

            elif choice == "7":
                account_id = int(input("Account ID (e.g., 7): ").strip())
                category_id = int(input("Category ID (e.g., 2): ").strip())
                raw_dollars = input("Amount ($ or cents via '1250c'): ").strip()
                if raw_dollars.lower().endswith("c"):
                    amount_cents = int(raw_dollars[:-1].strip())
                    amount_dollars = None
                else:
                    amount_cents = None
                    amount_dollars = Decimal(raw_dollars)
                raw_date = (
                    input(f"Posted on YYYY-MM-DD (default {date.today().isoformat()}): ").strip()
                    or date.today().isoformat()
                )
                description = input("Description (optional): ").strip()

                created_exp = expense_service.createExpense(
                    account_id=account_id,
                    category_id=category_id,
                    posted_on=raw_date,
                    description=description,
                    amount_cents=amount_cents,
                    amount_dollars=amount_dollars,
                    user_id=user_id,
                )
                last_expense_id = created_exp.expense_id
                print("Saved Expense:", created_exp.to_dict())

            elif choice == "8":
                for exp in expense_service.listExpenses(user_id=user_id):
                    print(exp.to_dict())

            elif choice == "9":
                raw_id = (
                    input(f"Expense ID [{last_expense_id or ''}]: ").strip()
                    or str(last_expense_id or "")
                )
                target_id = UUID(raw_id)
                if expense_service.getExpense(target_id) is None:
                    print(f"Expense not found: {target_id}")
                    continue
                raw_date = input("New posted_on YYYY-MM-DD (or Enter to keep): ").strip()
                raw_dollars = input("New amount ($) (or Enter to keep): ").strip()
                raw_desc = input("New description (or Enter to keep): ").strip()

                edited = expense_service.editExpense(
                    expense_id=target_id,
                    posted_on=raw_date if raw_date else None,
                    amount_dollars=Decimal(raw_dollars) if raw_dollars else None,
                    description=raw_desc if raw_desc else None,
                )
                print("Updated Expense:", edited.to_dict())

            elif choice == "10":
                raw_id = (
                    input(f"Expense ID [{last_expense_id or ''}]: ").strip()
                    or str(last_expense_id or "")
                )
                target_id = UUID(raw_id)
                if expense_service.getExpense(target_id) is None:
                    print(f"Expense not found: {target_id}")
                    continue
                expense_service.deleteExpense(target_id)
                if last_expense_id == target_id:
                    last_expense_id = None
                print(f"Deleted expense: {target_id}")

            elif choice == "11":
                break
        except Exception as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    if USE_NEON:
        with DatabaseConnection() as conn:
            b_service = BudgetService(
                budgetDAO=BudgetDAOImpl(conn),
                expenseDAO=ExpenseDAOImpl(conn),
            )
            e_service = ExpenseService(expenseDAO=ExpenseDAOImpl(conn))
            main_menu(b_service, e_service)
    else:
        mem_budgets = InMemoryBudgetDAO()
        mem_expenses = InMemoryExpenseDAO()
        main_menu(
            BudgetService(budgetDAO=mem_budgets, expenseDAO=mem_expenses),
            ExpenseService(expenseDAO=mem_expenses),
        )