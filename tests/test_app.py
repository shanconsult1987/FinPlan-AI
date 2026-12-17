import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from app import create_app
import database


class FinPlanAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(self.temp_dir.name, "test.sqlite3")
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-key",
                "DATABASE": self.database_path,
                "SEED_DATA": False,
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_dashboard_renders_empty_state_and_disclaimer(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"YOUR FINANCIAL SNAPSHOT", response.data)
        self.assertIn(b"Educational use only", response.data)
        self.assertIn(b"No budgets yet", response.data)

    def test_dashboard_compares_expenses_for_matching_month_to_date_periods(self):
        comparison_date = date(2026, 3, 15)
        transactions = (
            ("expense", "Current first day", 10000, "2026-03-01"),
            ("expense", "Current last day", 2500, "2026-03-15"),
            ("expense", "After current period", 50000, "2026-03-16"),
            ("income", "Current income", 200000, "2026-03-10"),
            ("expense", "Previous first day", 5000, "2026-02-01"),
            ("expense", "Previous last day", 2500, "2026-02-15"),
            ("expense", "After previous period", 10000, "2026-02-16"),
            ("income", "Previous income", 100000, "2026-02-10"),
        )
        with self.app.app_context():
            conn = database.get_db()
            for kind, description, amount_cents, transaction_date in transactions:
                database.add_transaction(
                    conn,
                    {
                        "kind": kind,
                        "description": description,
                        "category": "Other",
                        "amount_cents": amount_cents,
                        "transaction_date": transaction_date,
                    },
                )
            conn.commit()

        with patch("app.finance.today", return_value=comparison_date):
            response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn("This month so far", page)
        self.assertIn("Same period last month", page)
        self.assertIn("₹125.00", page)
        self.assertIn("₹75.00", page)
        self.assertIn("+₹50.00", page)
        self.assertIn("+66.7% vs last month", page)

    def test_transaction_is_saved_and_invalid_amount_is_rejected(self):
        response = self.client.post(
            "/transactions",
            data={
                "kind": "income",
                "description": "Pay",
                "category": "Salary",
                "amount": "35000.25",
                "transaction_date": "2026-03-08",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Transaction added.", response.data)
        self.assertIn(b"Pay", response.data)
        with self.app.app_context():
            saved = database.list_transactions(database.get_db())
            self.assertEqual(saved[0]["amount_cents"], 3500025)

        invalid_response = self.client.post(
            "/transactions",
            data={
                "kind": "expense",
                "description": "Invalid",
                "category": "Food",
                "amount": "-1",
                "transaction_date": "2026-03-08",
            },
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertIn(b"Amount must be greater than zero", invalid_response.data)

    def test_transaction_without_category_is_rejected_and_not_saved(self):
        response = self.client.post(
            "/transactions",
            data={
                "kind": "expense",
                "description": "Uncategorized",
                "amount": "25.00",
                "transaction_date": date.today().isoformat(),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Category is required", response.data)
        with self.app.app_context():
            self.assertEqual(database.list_transactions(database.get_db()), [])

    def test_budget_tracks_expenses_for_current_month(self):
        self.client.post(
            "/transactions",
            data={
                "kind": "expense",
                "description": "Lunch",
                "category": "Food",
                "amount": "150.00",
                "transaction_date": date.today().isoformat(),
            },
        )
        response = self.client.post(
            "/budgets",
            data={"category": "Food", "limit": "500.00"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Budget saved.", response.data)
        self.assertIn(b"150.00", response.data)

    def test_goal_contribution_cannot_exceed_target(self):
        self.client.post(
            "/goals",
            data={"name": "New laptop", "target": "1000", "saved": "200"},
            follow_redirects=True,
        )
        with self.app.app_context():
            goal = database.list_goals(database.get_db())[0]
            goal_id = goal["id"]

        response = self.client.post(
            f"/goals/{goal_id}/contribute",
            data={"amount": "800.01"},
            follow_redirects=True,
        )
        self.assertIn(b"Contribution cannot exceed the remaining target", response.data)
        with self.app.app_context():
            goal = database.get_goal(database.get_db(), goal_id)
            self.assertEqual(goal["saved_cents"], 20000)

        success = self.client.post(
            f"/goals/{goal_id}/contribute",
            data={"amount": "800"},
            follow_redirects=True,
        )
        self.assertIn(b"Goal reached", success.data)

    def test_completed_goal_hides_contribution_form_and_rejects_more_savings(self):
        self.client.post(
            "/goals",
            data={"name": "Completed goal", "target": "100", "saved": "100"},
            follow_redirects=True,
        )
        with self.app.app_context():
            goal = database.list_goals(database.get_db())[0]
            goal_id = goal["id"]

        page = self.client.get("/goals")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Goal reached", page.data)
        self.assertNotIn(b"Add savings", page.data)

        response = self.client.post(
            f"/goals/{goal_id}/contribute",
            data={"amount": "0.01"},
            follow_redirects=True,
        )
        self.assertIn(b"Contribution cannot exceed the remaining target", response.data)
        with self.app.app_context():
            goal = database.get_goal(database.get_db(), goal_id)
            self.assertEqual(goal["saved_cents"], goal["target_cents"])

    def test_fictional_seed_data_is_inserted_on_first_initialization(self):
        seed_database_path = os.path.join(self.temp_dir.name, "seed.sqlite3")
        database.init_db(seed_database_path, seed_data=True)
        connection = database.connect(seed_database_path)
        try:
            transaction_count = connection.execute(
                "SELECT COUNT(*) FROM transactions"
            ).fetchone()[0]
            budget_count = connection.execute(
                "SELECT COUNT(*) FROM budgets"
            ).fetchone()[0]
            goal_count = connection.execute(
                "SELECT COUNT(*) FROM savings_goals"
            ).fetchone()[0]
            connection.execute("DELETE FROM transactions")
            database.seed_fictional_data(connection)
            budget_count_after_emptying_transactions = connection.execute(
                "SELECT COUNT(*) FROM budgets"
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(transaction_count, 7)
        self.assertEqual(budget_count, 4)
        self.assertEqual(goal_count, 2)
        self.assertEqual(budget_count_after_emptying_transactions, 4)


if __name__ == "__main__":
    unittest.main()
