import os
import secrets
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, url_for

import database
import finance


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FINPLAN_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / "finplan.sqlite3"),
        SEED_DATA=True,
    )
    if test_config:
        app.config.update(test_config)

    if app.config["DATABASE"] != ":memory:":
        Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)

    database.init_db(app.config["DATABASE"], seed_data=app.config["SEED_DATA"])
    app.teardown_appcontext(database.close_db)
    app.add_template_filter(finance.format_inr, "inr")

    @app.get("/")
    def dashboard():
        conn = database.get_db()
        transactions = database.list_transactions(conn)
        budgets = database.list_budgets(conn)
        goals = database.list_goals(conn)
        as_of_date = finance.today()
        summary = finance.calculate_summary(
            transactions, goals=goals, on_date=as_of_date
        )
        comparison_ranges = finance.expense_comparison_ranges(as_of_date)
        current_expenses_cents, previous_expenses_cents = (
            database.get_expense_totals_for_periods(conn, *comparison_ranges)
        )
        spending_comparison = finance.calculate_spending_comparison(
            current_expenses_cents, previous_expenses_cents
        )
        month_start, month_end = finance.current_month_range()
        budget_status = database.list_budgets(
            conn, start_date=month_start, end_date=month_end
        )
        return render_template(
            "dashboard.html",
            summary=summary,
            budgets=budget_status,
            goals=goals,
            spending_comparison=spending_comparison,
            recent_transactions=transactions[:6],
        )

    @app.route("/transactions", methods=["GET", "POST"])
    def transactions():
        conn = database.get_db()
        if request.method == "POST":
            try:
                transaction = finance.validate_transaction(request.form)
                database.add_transaction(conn, transaction)
                conn.commit()
                flash("Transaction added.", "success")
                return redirect(url_for("transactions"))
            except ValueError as error:
                flash(str(error), "error")

        return render_template(
            "transactions.html",
            transactions=database.list_transactions(conn),
            current_date=finance.today().isoformat(),
        )

    @app.post("/transactions/<int:transaction_id>/delete")
    def delete_transaction(transaction_id):
        conn = database.get_db()
        if database.delete_transaction(conn, transaction_id):
            conn.commit()
            flash("Transaction deleted.", "success")
        else:
            flash("Transaction was not found.", "error")
        return redirect(url_for("transactions"))

    @app.route("/budgets", methods=["GET", "POST"])
    def budgets():
        conn = database.get_db()
        if request.method == "POST":
            try:
                budget = finance.validate_budget(request.form)
                database.save_budget(conn, budget)
                conn.commit()
                flash("Budget saved.", "success")
                return redirect(url_for("budgets"))
            except ValueError as error:
                flash(str(error), "error")

        month_start, month_end = finance.current_month_range()
        return render_template(
            "budgets.html",
            budgets=database.list_budgets(
                conn, start_date=month_start, end_date=month_end
            ),
        )

    @app.post("/budgets/<int:budget_id>/delete")
    def delete_budget(budget_id):
        conn = database.get_db()
        if database.delete_budget(conn, budget_id):
            conn.commit()
            flash("Budget deleted.", "success")
        else:
            flash("Budget was not found.", "error")
        return redirect(url_for("budgets"))

    @app.route("/goals", methods=["GET", "POST"])
    def goals():
        conn = database.get_db()
        if request.method == "POST":
            try:
                goal = finance.validate_goal(request.form)
                database.add_goal(conn, goal)
                conn.commit()
                flash("Savings goal created.", "success")
                return redirect(url_for("goals"))
            except ValueError as error:
                flash(str(error), "error")

        return render_template("goals.html", goals=database.list_goals(conn))

    @app.post("/goals/<int:goal_id>/contribute")
    def contribute_to_goal(goal_id):
        conn = database.get_db()
        goal = database.get_goal(conn, goal_id)
        if goal is None:
            flash("Savings goal was not found.", "error")
            return redirect(url_for("goals"))

        try:
            contribution_cents = finance.validate_contribution(request.form)
            if not database.add_goal_contribution(
                conn, goal_id, contribution_cents
            ):
                raise ValueError("Contribution cannot exceed the remaining target.")
            conn.commit()
            flash("Savings contribution added.", "success")
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("goals"))

    @app.post("/goals/<int:goal_id>/delete")
    def delete_goal(goal_id):
        conn = database.get_db()
        if database.delete_goal(conn, goal_id):
            conn.commit()
            flash("Savings goal deleted.", "success")
        else:
            flash("Savings goal was not found.", "error")
        return redirect(url_for("goals"))

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
