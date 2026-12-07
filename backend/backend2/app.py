from datetime import date
from decimal import InvalidOperation
from pathlib import Path
from uuid import UUID

from flask import Flask, jsonify, render_template, request

from backend.backend2.budget_dao import BudgetDAOImpl
from backend.backend2.budget_service import BudgetService, DuplicateBudgetError
from backend.backend2.db import DatabaseConnection
from backend.backend2.expense_dao import ExpenseDAOImpl
from backend.backend2.expense_service import ExpenseService
from backend.backend2.models import (
    DEFAULT_USER_ID,
    BudgetItem,
    Category,
    Money,
    clean_text,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

app = Flask(
    __name__,
    template_folder=str(REPO_ROOT / "frontend" / "templates"),
    static_folder=str(REPO_ROOT / "frontend" / "static"),
    static_url_path="/static",
)


@app.errorhandler(DuplicateBudgetError)
def duplicate_budget(exc):
    return jsonify({"error": {"message": str(exc)}}), 409


@app.errorhandler(ValueError)
@app.errorhandler(InvalidOperation)
def invalid_input(exc):
    return jsonify({"error": {"message": str(exc) if isinstance(exc, ValueError) else "Invalid amount."}}), 422


def _payload():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValueError("Send a JSON object.")
    return body


def _positive_int(value, field):
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10:
        number = int(value)
        if number > 0:
            return number
    raise ValueError(f"{field} must be a positive integer.")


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
        selected_date = request.args.get("reference_date")
        overview = b_service.getOverview(
            user_id,
            date.fromisoformat(selected_date) if selected_date else date.today(),
            request.args.get("period", "Monthly"),
        )
        categories = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
        expenses = [e.to_dict() for e in e_service.listExpenses(user_id=user_id)]
    return jsonify({
        **overview,
        "categories": categories,
        "expenses": expenses,
    })


@app.post("/api/budgets")
def api_create_budget():
    payload = _payload()
    user_id = _get_user_id()
    category_id = _positive_int(payload.get("category_id"), "category_id")
    period = clean_text(payload.get("period", "Monthly"), "Period", 20)

    if payload.get("limit_cents") is not None:
        money = Money(cents=_positive_int(payload["limit_cents"], "limit_cents"))
    else:
        money = Money.from_dollars(payload.get("limit_text"))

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
            name=payload.get("name", cat.name),
            period=period,
            items=[
                BudgetItem(
                    amount=money,
                    description=payload.get("description", ""),
                    category=cat,
                )
            ],
            user_id=user_id,
        )
    return jsonify({"budget": created.to_dict()}), 201


@app.put("/api/budgets/<budget_id>")
def api_update_budget(budget_id: str):
    payload = _payload()
    uid = UUID(budget_id)

    with DatabaseConnection() as conn:
        b_service, _ = _make_services(conn)
        existing = b_service.getBudget(uid)
        if existing is None:
            return jsonify({"error": {"message": "Budget not found."}}), 404

        if "period" in payload:
            existing.period = clean_text(payload["period"], "Period", 20)

        cat_id = (
            _positive_int(payload.get("category_id"), "category_id")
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
        elif cat_id is not None:
            return jsonify({"error": {"message": "Category not found."}}), 400
        elif existing.items:
            resolved_cat = existing.items[0].category
        else:
            resolved_cat = Category(name=existing.name)

        if payload.get("limit_cents") is not None:
            new_money = Money(cents=_positive_int(payload["limit_cents"], "limit_cents"))
        elif payload.get("limit_text") is not None and str(payload["limit_text"]).strip() != "":
            new_money = Money.from_dollars(payload.get("limit_text"))
        else:
            new_money = existing.total() if existing.total().cents > 0 else Money(cents=100)

        desc = (
            payload["description"]
            if "description" in payload
            else (existing.items[0].description if existing.items else "")
        )
        existing.items = [
            BudgetItem(amount=new_money, description=desc, category=resolved_cat)
        ]
        existing.name = payload.get("name", resolved_cat.name)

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
    payload = _payload()
    user_id = _get_user_id()
    posted_on = payload.get("posted_on")

    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        created = e_service.createExpense(
            account_id=_positive_int(payload.get("account_id"), "account_id"),
            category_id=_positive_int(payload.get("category_id"), "category_id"),
            posted_on=posted_on,
            description=payload.get("description", ""),
            amount_cents=(
                _positive_int(payload.get("amount_cents"), "amount_cents")
                if payload.get("amount_cents") is not None
                else None
            ),
            amount_dollars=(
                payload["amount_text"]
                if payload.get("amount_text") is not None
                else None
            ),
            user_id=user_id,
        )
    return jsonify({"expense": created.to_dict()}), 201


@app.put("/api/expenses/<expense_id>")
def api_update_expense(expense_id: str):
    payload = _payload()
    eid = UUID(expense_id)

    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        if e_service.getExpense(eid) is None:
            return jsonify({"error": {"message": "Expense not found."}}), 404

        updated = e_service.editExpense(
            expense_id=eid,
            account_id=(
                _positive_int(payload.get("account_id"), "account_id")
                if payload.get("account_id") is not None
                else None
            ),
            category_id=(
                _positive_int(payload.get("category_id"), "category_id")
                if payload.get("category_id") is not None
                else None
            ),
            posted_on=(
                payload["posted_on"] if "posted_on" in payload else None
            ),
            description=(
                payload["description"] if "description" in payload else None
            ),
            amount_cents=(
                _positive_int(payload.get("amount_cents"), "amount_cents")
                if payload.get("amount_cents") is not None
                else None
            ),
            amount_dollars=(
                payload["amount_text"]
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
