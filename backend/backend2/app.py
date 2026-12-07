from datetime import date
from decimal import Decimal, InvalidOperation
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
)

REPO_ROOT = Path(__file__).resolve().parents[2]

app = Flask(
    __name__,
    template_folder=str(REPO_ROOT / "frontend" / "templates"),
    static_folder=str(REPO_ROOT / "frontend" / "static"),
    static_url_path="/static",
)


def _get_user_id() -> str:
    return (request.headers.get("X-User-Id") or DEFAULT_USER_ID).strip()


def _make_services(conn: DatabaseConnection) -> tuple[BudgetService, ExpenseService]:
    b_dao = BudgetDAOImpl(conn)
    e_dao = ExpenseDAOImpl(conn)
    return BudgetService(b_dao, e_dao), ExpenseService(e_dao)


def _resolve_category(
    conn: DatabaseConnection,
    category_id: int | str | None = None,
    new_category_name: str | None = None,
) -> Category:
    cleaned_new = (new_category_name or "").strip()
    if cleaned_new:
        existing = conn.query(
            "SELECT category_id, name FROM categories WHERE LOWER(name) = LOWER(%s) LIMIT 1;",
            (cleaned_new,),
        )
        if existing:
            return Category(
                name=existing[0]["name"],
                category_id=int(existing[0]["category_id"]),
            )
        inserted = conn.query(
            "INSERT INTO categories (name) VALUES (%s) RETURNING category_id, name;",
            (cleaned_new,),
        )
        return Category(
            name=inserted[0]["name"],
            category_id=int(inserted[0]["category_id"]),
        )

    if category_id is not None and str(category_id).strip() != "":
        rows = conn.query(
            "SELECT category_id, name FROM categories WHERE category_id = %s;",
            (int(category_id),),
        )
        if rows:
            return Category(
                name=rows[0]["name"],
                category_id=int(rows[0]["category_id"]),
            )

    raise ValueError("Please select an existing category or enter a new category name.")


@app.route("/")
@app.route("/budgets")
@app.route("/budgets.html")
def budgets_page():
    return render_template("budgets.html")


@app.route("/expenses")
@app.route("/expenses.html")
def expenses_page():
    return render_template("expenses.html")


@app.route("/accounts")
@app.route("/accounts.html")
def accounts_page():
    return render_template("accounts.html")


@app.route("/goals")
@app.route("/goals.html")
def goals_page():
    return render_template("goals.html")


@app.get("/api/categories")
def api_list_categories():
    with DatabaseConnection() as conn:
        BudgetDAOImpl(conn)
        rows = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
    return jsonify({"categories": rows})


@app.post("/api/categories")
def api_create_category():
    payload = request.get_json(force=True) or {}
    try:
        with DatabaseConnection() as conn:
            BudgetDAOImpl(conn)
            cat = _resolve_category(conn, new_category_name=payload.get("name"))
        return jsonify({"category": {"category_id": cat.category_id, "name": cat.name}}), 201
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.get("/api/budgets")
def api_get_budgets():
    user_id = _get_user_id()
    try:
        requested_date = request.args.get("reference_date")
        reference_date = date.fromisoformat(requested_date) if requested_date else date.today()
        period = request.args.get("period", "Monthly")
        if period not in ("Weekly", "Monthly", "Yearly"):
            raise ValueError("Period must be Weekly, Monthly, or Yearly.")
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400
    with DatabaseConnection() as conn:
        b_service, e_service = _make_services(conn)
        overview = b_service.getOverview(user_id, reference_date, period)
        categories = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
        expenses = [
            e.to_dict()
            for e in e_service.listExpenses(user_id=user_id)
            if e.transaction_type == "expense"
        ]
    return jsonify({
        **overview,
        "categories": categories,
        "expenses": expenses,
    })


@app.post("/api/budgets")
def api_create_budget():
    payload = request.get_json(force=True) or {}
    user_id = _get_user_id()
    period = (payload.get("period") or "Monthly").strip()

    try:
        if payload.get("limit_cents") is not None:
            money = Money(cents=int(payload["limit_cents"]))
        else:
            money = Money.from_dollars(Decimal(str(payload["limit_text"])))

        with DatabaseConnection() as conn:
            b_service, _ = _make_services(conn)
            cat = _resolve_category(
                conn,
                category_id=payload.get("category_id"),
                new_category_name=payload.get("new_category_name"),
            )
            budget_name = (payload.get("name") or "").strip() or cat.name
            created = b_service.createBudget(
                name=budget_name,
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
    except DuplicateBudgetError as exc:
        return jsonify({"error": {"message": str(exc)}}), 409
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.put("/api/budgets/<budget_id>")
def api_update_budget(budget_id: str):
    payload = request.get_json(force=True) or {}
    uid = UUID(budget_id)

    try:
        with DatabaseConnection() as conn:
            b_service, _ = _make_services(conn)
            existing = b_service.getBudget(uid)
            if existing is None:
                return jsonify({"error": {"message": "Budget not found."}}), 404

            if payload.get("period"):
                existing.period = str(payload["period"]).strip()

            has_cat_input = (
                (payload.get("new_category_name") or "").strip() != ""
                or (
                    payload.get("category_id") is not None
                    and str(payload["category_id"]).strip() != ""
                )
            )
            if has_cat_input:
                resolved_cat = _resolve_category(
                    conn,
                    category_id=payload.get("category_id"),
                    new_category_name=payload.get("new_category_name"),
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
            if (payload.get("name") or "").strip():
                existing.name = payload["name"].strip()

            updated = b_service.updateBudget(existing)
        return jsonify({"budget": updated.to_dict()})
    except DuplicateBudgetError as exc:
        return jsonify({"error": {"message": str(exc)}}), 409
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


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

    try:
        with DatabaseConnection() as conn:
            _, e_service = _make_services(conn)
            cat = _resolve_category(
                conn,
                category_id=payload.get("category_id"),
                new_category_name=payload.get("new_category_name"),
            )
            assert cat.category_id is not None
            created = e_service.createExpense(
                account_id=int(payload["account_id"]),
                category_id=cat.category_id,
                posted_on=posted_on,
                description=(payload.get("description") or "").strip(),
                transaction_type=(payload.get("transaction_type") or "expense").strip(),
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
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.put("/api/expenses/<expense_id>")
def api_update_expense(expense_id: str):
    payload = request.get_json(force=True) or {}
    eid = UUID(expense_id)

    try:
        with DatabaseConnection() as conn:
            _, e_service = _make_services(conn)
            if e_service.getExpense(eid) is None:
                return jsonify({"error": {"message": "Expense not found."}}), 404

            has_cat_input = (
                (payload.get("new_category_name") or "").strip() != ""
                or (
                    payload.get("category_id") is not None
                    and str(payload["category_id"]).strip() != ""
                )
            )
            resolved_cat_id = (
                _resolve_category(
                    conn,
                    category_id=payload.get("category_id"),
                    new_category_name=payload.get("new_category_name"),
                ).category_id
                if has_cat_input
                else None
            )

            updated = e_service.editExpense(
                expense_id=eid,
                account_id=(
                    int(payload["account_id"])
                    if payload.get("account_id") is not None
                    else None
                ),
                category_id=resolved_cat_id,
                transaction_type=(
                    str(payload["transaction_type"]).strip()
                    if payload.get("transaction_type")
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
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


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