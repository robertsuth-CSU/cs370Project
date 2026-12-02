#Standalone terminal script so you can test creating, listing, updating,
# and deleting budgets on Neon with live input (or flip USE_NEON = False to test in memory):

from decimal import Decimal
from uuid import UUID

from backend.backend2.budget_dao import BudgetDAOImpl, InMemoryBudgetDAO
from backend.backend2.budget_service import BudgetService
from backend.backend2.db import DatabaseConnection
from backend.backend2.models import BudgetItem, Category, Money

USE_NEON = True


def prompt_items() -> list[BudgetItem]:
    items: list[BudgetItem] = []
    print("Enter budget items (leave category blank to stop):")
    while True:
        cat_name = input("  Category (e.g., Food): ").strip()
        if not cat_name:
            break
        raw_limit = input("  Limit ($): ").strip()
        desc = input("  Description (optional): ").strip()
        items.append(
            BudgetItem(
                amount=Money.from_dollars(Decimal(raw_limit)),
                description=desc,
                category=Category(name=cat_name),
            )
        )
    return items


def main_menu(service: BudgetService) -> None:
    last_id: UUID | None = None

    while True:
        print("\n--- backend2 Budget Tester ---")
        print("1. Create Budget")
        print("2. List All Budgets")
        print("3. Get Budget by ID")
        print("4. Add Item & Save Budget")
        print("5. Remove Item/Category from Budget")
        print("6. Delete Budget by ID")
        print("7. Exit")
        choice = input("Choice: ").strip()

        try:
            if choice == "1":
                name = input("Budget name: ").strip()
                period = input("Period [Weekly/Monthly/Yearly] (default Monthly): ").strip() or "Monthly"
                items = prompt_items()
                created = service.createBudget(name=name, period=period, items=items)
                last_id = created.id
                print("Created:", created.to_dict())

            elif choice == "2":
                for b in service.listBudgets():
                    print(b.to_dict())

            elif choice == "3":
                raw_id = input(f"Budget ID [{last_id or ''}]: ").strip() or str(last_id or "")
                found = service.getBudget(UUID(raw_id))
                print(found.to_dict() if found else "Not found.")

            elif choice == "4":
                raw_id = input(f"Budget ID [{last_id or ''}]: ").strip() or str(last_id or "")
                found = service.getBudget(UUID(raw_id))
                if not found:
                    print("Budget not found.")
                    continue
                cat_name = input("New item category: ").strip()
                raw_limit = input("New item limit ($): ").strip()
                desc = input("Description: ").strip()
                found.addItem(
                    BudgetItem(
                        amount=Money.from_dollars(Decimal(raw_limit)),
                        description=desc,
                        category=Category(name=cat_name),
                    )
                )
                service.updateBudget(found)
                print("Updated:", found.to_dict())

            elif choice == "5":
                raw_id = input(f"Budget ID [{last_id or ''}]: ").strip() or str(last_id or "")
                cat_name = input("Category name to remove from budget: ").strip()
                updated = service.removeBudgetItemByCategory(UUID(raw_id), cat_name)
                print("Updated:", updated.to_dict())

            elif choice == "6":
                raw_id = input(f"Budget ID [{last_id or ''}]: ").strip() or str(last_id or "")
                service.deleteBudget(UUID(raw_id))
                print("Deleted.")

            elif choice == "7":
                break
        except Exception as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    if USE_NEON:
        with DatabaseConnection() as conn:
            main_menu(BudgetService(BudgetDAOImpl(conn)))
    else:
        main_menu(BudgetService(InMemoryBudgetDAO()))