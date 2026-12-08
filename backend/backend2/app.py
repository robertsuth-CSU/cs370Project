import os
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import wraps
from pathlib import Path
from uuid import UUID

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from backend.backend2.account_dao import AccountDAOImpl
from backend.backend2.account_service import AccountService
from backend.backend2.auth_service import AuthService
from backend.backend2.budget_dao import BudgetDAOImpl
from backend.backend2.budget_service import BudgetService, DuplicateBudgetError
from backend.backend2.db import DatabaseConnection
from backend.backend2.expense_dao import ExpenseDAOImpl
from backend.backend2.expense_service import ExpenseService
from backend.backend2.goal_dao import GoalDAOImpl
from backend.backend2.goal_service import GoalService
from backend.backend2.knowledge_service import KnowledgeService
from backend.backend2.models import BudgetItem, Category, Money
from backend.backend2.user_dao import UserDAOImpl

REPO_ROOT = Path(__file__).resolve().parents[2]

app = Flask(
    __name__,
    template_folder=str(REPO_ROOT / "frontend" / "templates"),
    static_folder=str(REPO_ROOT / "frontend" / "static"),
    static_url_path="/static",
)
app.secret_key = (
    os.getenv("FLASK_SECRET_KEY")
    or os.getenv("DATABASE_URL")
    or "fin-dev-secret-key"
)


def _current_user_id() -> str | None:
    uid = session.get("user_id")
    return str(uid).strip() if uid else None


def login_required_page(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _current_user_id():
            return redirect(url_for("login_page"))
        return fn(*args, **kwargs)

    return wrapper


def login_required_api(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _current_user_id():
            return jsonify({"error": {"message": "Authentication required."}}), 401
        return fn(*args, **kwargs)

    return wrapper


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


# ---------------- HTML Routes ----------------

@app.route("/login")
@app.route("/login.html")
def login_page():
    if _current_user_id():
        return redirect(url_for("accounts_page"))
    return render_template("login.html")


@app.route("/logout")
def logout_redirect():
    session.clear()
    return redirect(url_for("login_page"))


@app.route("/")
@app.route("/accounts")
@app.route("/accounts.html")
@login_required_page
def accounts_page():
    return render_template("accounts.html")


@app.route("/expenses")
@app.route("/expenses.html")
@login_required_page
def expenses_page():
    return render_template("expenses.html")


@app.route("/budgets")
@app.route("/budgets.html")
@login_required_page
def budgets_page():
    return render_template("budgets.html")


@app.route("/goals")
@app.route("/goals.html")
@login_required_page
def goals_page():
    return render_template("goals.html")


@app.route("/knowledge")
@app.route("/knowledge.html")
@login_required_page
def knowledge_page():
    return render_template("knowledge.html")


# ---------------- Auth API ----------------

@app.get("/api/auth/me")
def api_auth_me():
    uid = _current_user_id()
    if not uid:
        return jsonify({"authenticated": False}), 401
    return jsonify({
        "authenticated": True,
        "user": {
            "user_id": uid,
            "username": session.get("username", ""),
            "email": session.get("email", ""),
        },
    })


@app.post("/api/auth/register")
def api_auth_register():
    payload = request.get_json(force=True) or {}
    try:
        with DatabaseConnection() as conn:
            auth = AuthService(UserDAOImpl(conn))
            user = auth.register(
                username=payload.get("username") or "",
                email=payload.get("email") or "",
                password=payload.get("password") or "",
                confirm_password=payload.get("confirm_password"),
            )
        session["user_id"] = str(user.user_id)
        session["username"] = user.username
        session["email"] = user.email
        return jsonify({"user": user.to_dict()}), 201
    except ValueError as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.post("/api/auth/login")
def api_auth_login():
    payload = request.get_json(force=True) or {}
    try:
        with DatabaseConnection() as conn:
            auth = AuthService(UserDAOImpl(conn))
            user = auth.login(
                identifier=payload.get("username") or payload.get("identifier") or "",
                password=payload.get("password") or "",
            )
        session["user_id"] = str(user.user_id)
        session["username"] = user.username
        session["email"] = user.email
        return jsonify({"user": user.to_dict()})
    except ValueError as exc:
        return jsonify({"error": {"message": str(exc)}}), 401


@app.post("/api/auth/logout")
def api_auth_logout():
    session.clear()
    return jsonify({"logged_out": True})


# ---------------- Accounts API ----------------

@app.get("/api/accounts")
@login_required_api
def api_list_accounts():
    user_id = _current_user_id()
    assert user_id is not None
    with DatabaseConnection() as conn:
        acc_service = AccountService(AccountDAOImpl(conn))
        _, exp_service = _make_services(conn)
        accounts = [a.to_dict() for a in acc_service.listAccounts(user_id=user_id)]
        total_balance_cents = sum(a["balance_cents"] for a in accounts)
        account_map = {a["account_id"]: a["name"] for a in accounts}
        recent_activity = []
        for tx in exp_service.listExpenses(user_id=user_id)[:10]:
            signed_cents = (
                tx.amount_cents if tx.transaction_type == "income" else -tx.amount_cents
            )
            recent_activity.append({
                "date": tx.posted_on.isoformat(),
                "description": tx.description or tx.transaction_type.capitalize(),
                "account_name": account_map.get(tx.account_id, f"Account #{tx.account_id}"),
                "amount_cents": signed_cents,
            })
    return jsonify({
        "accounts": accounts,
        "total_balance_cents": total_balance_cents,
        "recent_activity": recent_activity,
    })


@app.post("/api/accounts")
@login_required_api
def api_create_account():
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
    try:
        with DatabaseConnection() as conn:
            acc_service = AccountService(AccountDAOImpl(conn))
            created = acc_service.createAccount(
                name=payload.get("name") or "",
                account_type=payload.get("account_type") or "",
                initial_balance_dollars=payload.get("initial_balance_text", "0"),
                account_number=payload.get("account_number") or "",
                user_id=user_id,
            )
        return jsonify({"account": created.to_dict()}), 201
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.put("/api/accounts/<int:account_id>")
@login_required_api
def api_update_account(account_id: int):
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
    try:
        with DatabaseConnection() as conn:
            acc_service = AccountService(AccountDAOImpl(conn))
            updated = acc_service.updateAccount(
                account_id=account_id,
                user_id=user_id,
                name=payload.get("name"),
                account_type=payload.get("account_type"),
                balance_dollars=payload.get("initial_balance_text"),
                account_number=(
                    payload.get("account_number")
                    if (payload.get("account_number") or "").strip() != ""
                    else None
                ),
            )
        return jsonify({"account": updated.to_dict()})
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.delete("/api/accounts/<int:account_id>")
@login_required_api
def api_delete_account(account_id: int):
    user_id = _current_user_id()
    assert user_id is not None
    try:
        with DatabaseConnection() as conn:
            acc_service = AccountService(AccountDAOImpl(conn))
            acc_service.deleteAccount(account_id=account_id, user_id=user_id)
        return jsonify({"deleted": True})
    except ValueError as exc:
        return jsonify({"error": {"message": str(exc)}}), 404


# ---------------- Financial Goals API ----------------

@app.get("/api/goals")
@login_required_api
def api_list_goals():
    user_id = _current_user_id()
    assert user_id is not None
    with DatabaseConnection() as conn:
        g_service = GoalService(GoalDAOImpl(conn))
        goals = [g.to_dict() for g in g_service.listGoals(user_id=user_id)]
    return jsonify({"goals": goals})


@app.post("/api/goals")
@login_required_api
def api_create_goal():
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
    try:
        with DatabaseConnection() as conn:
            g_service = GoalService(GoalDAOImpl(conn))
            created = g_service.createGoal(
                name=payload.get("name") or "",
                target_amount_dollars=payload.get("target_amount_text", ""),
                target_date=payload.get("target_date") or "",
                current_amount_dollars=payload.get("current_amount_text") or "0",
                user_id=user_id,
            )
        return jsonify({"goal": created.to_dict()}), 201
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.put("/api/goals/<goal_id>")
@login_required_api
def api_update_goal(goal_id: str):
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
    try:
        gid = UUID(goal_id)
        with DatabaseConnection() as conn:
            g_service = GoalService(GoalDAOImpl(conn))
            updated = g_service.updateGoal(
                goal_id=gid,
                user_id=user_id,
                name=payload.get("name"),
                target_amount_dollars=payload.get("target_amount_text"),
                current_amount_dollars=(
                    payload.get("current_amount_text")
                    if payload.get("current_amount_text") is not None
                    and str(payload.get("current_amount_text")).strip() != ""
                    else None
                ),
                target_date=payload.get("target_date"),
            )
        return jsonify({"goal": updated.to_dict()})
    except (ValueError, InvalidOperation) as exc:
        return jsonify({"error": {"message": str(exc)}}), 400


@app.delete("/api/goals/<goal_id>")
@login_required_api
def api_delete_goal(goal_id: str):
    user_id = _current_user_id()
    assert user_id is not None
    try:
        gid = UUID(goal_id)
        with DatabaseConnection() as conn:
            g_service = GoalService(GoalDAOImpl(conn))
            g_service.deleteGoal(goal_id=gid, user_id=user_id)
        return jsonify({"deleted": True})
    except ValueError as exc:
        return jsonify({"error": {"message": str(exc)}}), 404


# ---------------- Categories, Budgets & Expenses API ----------------

@app.get("/api/categories")
@login_required_api
def api_list_categories():
    with DatabaseConnection() as conn:
        BudgetDAOImpl(conn)
        rows = conn.query(
            "SELECT category_id, name FROM categories ORDER BY category_id ASC;"
        )
    return jsonify({"categories": rows})


@app.post("/api/categories")
@login_required_api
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
@login_required_api
def api_get_budgets():
    user_id = _current_user_id()
    assert user_id is not None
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
@login_required_api
def api_create_budget():
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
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
@login_required_api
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
@login_required_api
def api_delete_budget(budget_id: str):
    uid = UUID(budget_id)
    with DatabaseConnection() as conn:
        b_service, _ = _make_services(conn)
        if b_service.getBudget(uid) is None:
            return jsonify({"error": {"message": "Budget not found."}}), 404
        b_service.deleteBudget(uid)
    return jsonify({"deleted": True})


@app.get("/api/expenses")
@login_required_api
def api_list_expenses():
    user_id = _current_user_id()
    assert user_id is not None
    month = (request.args.get("month") or "").strip()
    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        items = [e.to_dict() for e in e_service.listExpenses(user_id=user_id)]
    if month:
        items = [e for e in items if e["posted_on"].startswith(month)]
    return jsonify({"expenses": items})


@app.post("/api/expenses")
@login_required_api
def api_create_expense():
    payload = request.get_json(force=True) or {}
    user_id = _current_user_id()
    assert user_id is not None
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
@login_required_api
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
@login_required_api
def api_delete_expense(expense_id: str):
    eid = UUID(expense_id)
    with DatabaseConnection() as conn:
        _, e_service = _make_services(conn)
        if e_service.getExpense(eid) is None:
            return jsonify({"error": {"message": "Expense not found."}}), 404
        e_service.deleteExpense(eid)
    return jsonify({"deleted": True})


# ---------------- Financial Knowledge API ----------------

@app.get("/api/knowledge")
@login_required_api
def api_get_knowledge():
    query = request.args.get("q", "")
    data = KnowledgeService().getArticles(query=query)
    return jsonify(data)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)