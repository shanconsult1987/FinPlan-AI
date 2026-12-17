import unittest
from datetime import date

import finance


class FinanceValidationTests(unittest.TestCase):
    def test_validate_transaction_converts_rupees_to_paise(self):
        transaction = finance.validate_transaction(
            {
                "kind": "expense",
                "description": "Groceries",
                "category": "Food",
                "amount": "1250.45",
                "transaction_date": "2026-03-08",
            }
        )

        self.assertEqual(transaction["amount_cents"], 125045)
        self.assertEqual(transaction["kind"], "expense")

    def test_transaction_rejects_invalid_values(self):
        valid_form = {
            "kind": "income",
            "description": "Salary",
            "category": "Work",
            "amount": "100.00",
            "transaction_date": "2026-03-08",
        }
        invalid_values = (
            ("kind", "transfer"),
            ("amount", "0"),
            ("amount", "-4"),
            ("amount", "1.001"),
            ("transaction_date", "not-a-date"),
            ("description", "x" * 101),
        )
        for field, value in invalid_values:
            with self.subTest(field=field, value=value):
                form = dict(valid_form)
                form[field] = value
                with self.assertRaises(ValueError):
                    finance.validate_transaction(form)

    def test_large_amount_at_storage_limit_is_accepted_and_above_limit_is_rejected(self):
        form = {
            "kind": "income",
            "description": "Large transfer",
            "category": "Other",
            "amount": "92233720368547758.07",
            "transaction_date": "2026-03-08",
        }

        transaction = finance.validate_transaction(form)
        self.assertEqual(transaction["amount_cents"], finance.MAX_AMOUNT_CENTS)

        form["amount"] = "92233720368547758.08"
        with self.assertRaisesRegex(ValueError, "Amount is too large"):
            finance.validate_transaction(form)

    def test_missing_transaction_category_is_rejected(self):
        form = {
            "kind": "expense",
            "description": "Uncategorized",
            "amount": "25.00",
            "transaction_date": "2026-03-08",
        }

        with self.assertRaisesRegex(ValueError, "Category is required"):
            finance.validate_transaction(form)

    def test_budget_and_goal_amounts_are_validated(self):
        budget = finance.validate_budget({"category": "Food", "limit": "900.50"})
        self.assertEqual(budget["limit_cents"], 90050)

        goal = finance.validate_goal(
            {"name": "Rainy day", "target": "1000", "saved": "125.25"}
        )
        self.assertEqual(goal["saved_cents"], 12525)
        with self.assertRaises(ValueError):
            finance.validate_goal(
                {"name": "Too much", "target": "100", "saved": "101"}
            )

    def test_zero_value_budget_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Amount must be greater than zero"):
            finance.validate_budget({"category": "Food", "limit": "0"})

    def test_zero_saved_amount_is_allowed_but_contribution_must_be_positive(self):
        goal = finance.validate_goal(
            {"name": "Trip", "target": "500", "saved": "0"}
        )
        self.assertEqual(goal["saved_cents"], 0)
        with self.assertRaises(ValueError):
            finance.validate_contribution({"amount": "0"})


class FinanceCalculationTests(unittest.TestCase):
    def test_budget_and_goal_analysis(self):
        budget = finance.analyze_budget(
            {"limit_cents": 10000, "spent_cents": 12500}
        )
        self.assertEqual(budget["remaining_cents"], -2500)
        self.assertEqual(budget["utilization_percent"], 125.0)
        goal = finance.analyze_goal(
            {"target_cents": 30000, "saved_cents": 10000}
        )
        self.assertEqual(goal["remaining_cents"], 20000)
        self.assertEqual(goal["progress_percent"], 33.33)

    def test_expense_comparison_ranges_handle_year_rollover_and_short_months(self):
        self.assertEqual(
            finance.expense_comparison_ranges(date(2026, 1, 15)),
            ("2026-01-01", "2026-01-16", "2025-12-01", "2025-12-16"),
        )
        self.assertEqual(
            finance.expense_comparison_ranges(date(2024, 3, 31)),
            ("2024-03-01", "2024-04-01", "2024-02-01", "2024-03-01"),
        )

    def test_spending_comparison_calculates_change_and_handles_zero_baseline(self):
        increase = finance.calculate_spending_comparison(12500, 7500)
        self.assertEqual(increase["change_cents"], 5000)
        self.assertEqual(increase["change_percent"], 66.7)
        self.assertEqual(increase["change_label"], "Higher spending than last month")

        decrease = finance.calculate_spending_comparison(5000, 10000)
        self.assertEqual(decrease["change_cents"], -5000)
        self.assertEqual(decrease["change_percent"], -50.0)
        self.assertEqual(decrease["change_label"], "Lower spending than last month")

        new_spending = finance.calculate_spending_comparison(500, 0)
        self.assertIsNone(new_spending["change_percent"])
        self.assertEqual(new_spending["change_label"], "New spending")

        no_spending = finance.calculate_spending_comparison(0, 0)
        self.assertEqual(no_spending["change_percent"], 0.0)
        self.assertEqual(no_spending["change_label"], "No change")

    def test_empty_transactions_produce_zero_summary(self):
        summary = finance.calculate_summary([], on_date=date(2026, 3, 25))

        self.assertEqual(
            summary,
            {
                "income_cents": 0,
                "expense_cents": 0,
                "balance_cents": 0,
                "saved_cents": 0,
                "goal_target_cents": 0,
                "savings_rate": 0,
            },
        )

    def test_negative_cash_flow_is_reported_as_negative_balance_and_rate(self):
        transactions = [
            {"kind": "income", "amount_cents": 100000, "transaction_date": "2026-03-01"},
            {"kind": "expense", "amount_cents": 125000, "transaction_date": "2026-03-02"},
        ]

        summary = finance.calculate_summary(
            transactions, on_date=date(2026, 3, 25)
        )

        self.assertEqual(summary["balance_cents"], -25000)
        self.assertEqual(summary["savings_rate"], -25.0)

    def test_summary_only_counts_current_month_and_sums_goal_progress(self):
        transactions = [
            {"kind": "income", "amount_cents": 200000, "transaction_date": "2026-03-01"},
            {"kind": "expense", "amount_cents": 50000, "transaction_date": "2026-03-20"},
            {"kind": "income", "amount_cents": 80000, "transaction_date": "2026-02-28"},
        ]
        goals = [
            {"saved_cents": 30000, "target_cents": 100000},
            {"saved_cents": 20000, "target_cents": 50000},
        ]

        summary = finance.calculate_summary(
            transactions, goals=goals, on_date=date(2026, 3, 25)
        )

        self.assertEqual(summary["income_cents"], 200000)
        self.assertEqual(summary["expense_cents"], 50000)
        self.assertEqual(summary["balance_cents"], 150000)
        self.assertEqual(summary["saved_cents"], 50000)
        self.assertEqual(summary["goal_target_cents"], 150000)
        self.assertEqual(summary["savings_rate"], 75.0)

    def test_month_range_handles_december_rollover(self):
        self.assertEqual(
            finance.current_month_range(date(2026, 12, 17)),
            ("2026-12-01", "2027-01-01"),
        )

    def test_currency_format_uses_indian_grouping(self):
        self.assertEqual(finance.format_inr(123456789), "₹12,34,567.89")
        self.assertEqual(finance.format_inr(-99), "-₹0.99")


if __name__ == "__main__":
    unittest.main()
