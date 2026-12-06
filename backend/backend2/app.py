from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

from flask import Flask, jsonify, render_template, request

from backend.backend2.budget_dao import BudgetDAOImpl
from backend.backend2.budget_service import BudgetService
from backend.backend2.db import DatabaseConnection
from backend.backend2.expense_dao import ExpenseDAOImpl
from backend.backend2.expense_service import ExpenseService
from backend.backend2.models import (
    DEFAULT_USER_ID,
    BudgetItem,
    Category,
    Money,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

app = Flask(
    __name__,
    template_folder=str(REPO_ROOT / "frontend" / "templates"),
    static_folder=str(REPO_ROOT / "frontend" / "static"),
    static_url_path="/static",
)


def _get_user_id() -> str:
    """Resolves user_id from request header (or session when login is wired up)."""
    return (request.headers.get("X-User-Id") or DEFAULT_USER_ID).strip()


def _make_services(conn: DatabaseConnection) -> tuple[BudgetService, ExpenseService]:
    b_dao = BudgetDAOImpl(conn)
    e_dao = ExpenseDAOImpl(conn)
    return BudgetService(b_dao, e_dao), ExpenseService(e_dao)


@app.route("/")
@app.route("/budgets")
def budgets_page():
    return render_template("budgets.html")


@app.route("/expenses")
def expenses_page():
    return render_template("expenses.html")


@app.get("/api/categories")
def api_list_categories():
    with DatabaseConnection() as conn:
        BudgetDAOImpl(conn)
        rows = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
    return jsonify({"categories": rows})


@app.get("/api/budgets")
def api_get_budgets():
    user_id = _get_user_id()
    with DatabaseConnection() as conn:
        b_service, e_service = _make_services(conn)
        budgets = [b.to_dict() for b in b_service.listBudgets(user_id=user_id)]
        categories = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
        expenses = [e.to_dict() for e in e_service.listExpenses(user_id=user_id)]
    return jsonify({
        "budgets": budgets,
        "categories": categories,
        "expenses": expenses,
    })


@app.post("/api/budgets")
def api_create_budget():
    payload = request.get_json(force=True) or {}
    user_id = _get_user_id()
    category_id = int(payload["category_id"])
    period = (payload.get("period") or "Monthly").strip()

    if payload.get("limit_cents") is not None:
        money = Money(cents=int(payload["limit_cents"]))
    else:
        money = Money.from_dollars(Decimal(str(payload["limit_text"])))

    with DatabaseConnection() as conn:
        b_service, _ = _make_services(conn)
        cat_rows = conn.query(
            "SELECT category_id, name FROM categories WHERE category_id = %s;",
            (category_id,),
        )
        if not cat_rows:
            return jsonify({"error": {"message": "Category not found."}}), 400

        cat = Category(
            name=cat_rows[0]["name"],
            category_id=int(cat_rows[0]["category_id"]),
        )
        created = b_service.createBudget(
            name=(payload.get("name") or cat.name).strip(),
            period=period,
            items=[
                BudgetItem(
                    amount=money,
                    description=(payload.get("description") or "").strip(),
                    category=cat,
                )
            ],
            user_id=user_id,
        )
    return jsonify({"budget": created.to_dict()}), 201


@app.put("/api/budgets/<budget_id>")
def api_update_budget(budget_id: str):
    payload = request.get_json(force=True) or {}
    uid = UUID(budget_id)

    with DatabaseConnection() as conn:
        b_service, _ = _make_services(conn)
        existing = b_service.getBudget(uid)
        if existing is None:
            return jsonify({"error": {"message": "Budget not found."}}), 404

        if payload.get("period"):
            existing.period = str(payload["period"]).strip()

        cat_id = (
            int(payload["category_id"])
            if payload.get("category_id") is not None and str(payload["category_id"]) != ""
            else None
        )
        cat_rows = (
            conn.query(
                "SELECT category_id, name FROM categories WHERE category_id = %s;",
                (cat_id,),
            )
            if cat_id is not None
            else []
        )
        if cat_rows:
            resolved_cat = Category(
                name=cat_rows[0]["name"],
                category_id=int(cat_rows[0]["category_id"]),
            )
        elif existing.items:
            resolved_cat = existing.items[0].category
        else:
            resolved_cat = Category(name=existing.name)

        if payload.get("limit_cents") is not None:
            new_money = Money(cents=int(payload["limit_cents"]))
        elif payload.get("limit_text") is not None and str(payload["limit_text"]).strip() != "":
            new_money = Money.from_dollars(Decimal(str(payload["limit_text"])))
        else:
            new_money = existing.total() if existing.total().cents > 0 else Money(cents=100)

        desc = (
            payload["description"].strip()
            if payload.get("description") is not None
            else (existing.items[0].description if existing.items else "")
        )
        existing.items = [
            BudgetItem(amount=new_money, description=desc, category=resolved_cat)
        ]
        existing.name = (payload.get("name") or resolved_cat.name).strip()

        updated = b_service.updateBudget(existing)
    return jsonify({"budget": updated.to_dict()})


@app.delete("/api/budgets/<budget_id>")
def api_delete_budget(budget_id: str):
    uid = UUID(budget_id)
    with DatabaseConnection() as conn:
        b_service, _ = _make_services(conn)
        if b_service.getBudget(uid) is None:
            return jsonify({"error": {"message": "Budget not found."}}), 404
        b_service.deleteBudget(uid)
    return jsonify({"deleted": True})


@app.get("/api/expenses")
def api_list_expenses():
    user_id = _get_user_id()
    month = (request.args.get("month") or "").strip()
    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        items = [e.to_dict() for e in e_service.listExpenses(user_id=user_id)]
    if month:
        items = [e for e in items if e["posted_on"].startswith(month)]
    return jsonify({"expenses": items})


@app.post("/api/expenses")
def api_create_expense():
    payload = request.get_json(force=True) or {}
    user_id = _get_user_id()
    posted_on = (payload.get("posted_on") or date.today().isoformat()).strip()

    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        created = e_service.createExpense(
            account_id=int(payload["account_id"]),
            category_id=int(payload["category_id"]),
            posted_on=posted_on,
            description=(payload.get("description") or "").strip(),
            amount_cents=(
                int(payload["amount_cents"])
                if payload.get("amount_cents") is not None
                else None
            ),
            amount_dollars=(
                Decimal(str(payload["amount_text"]))
                if payload.get("amount_text") is not None
                else None
            ),
            user_id=user_id,
        )
    return jsonify({"expense": created.to_dict()}), 201


@app.put("/api/expenses/<expense_id>")
def api_update_expense(expense_id: str):
    payload = request.get_json(force=True) or {}
    eid = UUID(expense_id)

    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        if e_service.getExpense(eid) is None:
            return jsonify({"error": {"message": "Expense not found."}}), 404

        updated = e_service.editExpense(
            expense_id=eid,
            account_id=(
                int(payload["account_id"])
                if payload.get("account_id") is not None
                else None
            ),
            category_id=(
                int(payload["category_id"])
                if payload.get("category_id") is not None
                else None
            ),
            posted_on=(
                str(payload["posted_on"]).strip()
                if payload.get("posted_on")
                else None
            ),
            description=(
                str(payload["description"]).strip()
                if payload.get("description") is not None
                else None
            ),
            amount_cents=(
                int(payload["amount_cents"])
                if payload.get("amount_cents") is not None
                else None
            ),
            amount_dollars=(
                Decimal(str(payload["amount_text"]))
                if payload.get("amount_text") is not None
                else None
            ),
        )
    return jsonify({"expense": updated.to_dict()})


@app.delete("/api/expenses/<expense_id>")
def api_delete_expense(expense_id: str):
    eid = UUID(expense_id)
    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        if e_service.getExpense(eid) is None:
            return jsonify({"error": {"message": "Expense not found."}}), 404
        e_service.deleteExpense(eid)
    return jsonify({"deleted": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)