import sqlite3
from datetime import date

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
    transaction_date TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_transactions_date
    ON transactions(transaction_date);
CREATE INDEX IF NOT EXISTS idx_transactions_category_date
    ON transactions(category, transaction_date);

CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL COLLATE NOCASE UNIQUE,
    limit_cents INTEGER NOT NULL CHECK (limit_cents > 0)
);

CREATE TABLE IF NOT EXISTS savings_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    target_cents INTEGER NOT NULL CHECK (target_cents > 0),
    saved_cents INTEGER NOT NULL DEFAULT 0
        CHECK (saved_cents >= 0 AND saved_cents <= target_cents)
);
"""

SEED_TRANSACTIONS = (
    ("income", "Monthly salary", "Salary", 12500000, 5),
    ("income", "Design freelance project", "Freelance", 1800000, 9),
    ("expense", "Apartment rent", "Housing", 3200000, 2),
    ("expense", "Weekly groceries", "Food", 485000, 7),
    ("expense", "Metro pass", "Transport", 180000, 10),
    ("expense", "Electricity and internet", "Utilities", 295000, 12),
    ("expense", "Dinner with friends", "Food", 125000, 14),
)

SEED_BUDGETS = (
    ("Housing", 3500000),
    ("Food", 1200000),
    ("Transport", 500000),
    ("Utilities", 450000),
)

SEED_GOALS = (
    ("Emergency fund", 10000000, 3500000),
    ("Weekend getaway", 4000000, 1250000),
)


def connect(database_path):
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(database_path, seed_data=False):
    connection = connect(database_path)
    try:
        connection.executescript(SCHEMA)
        if seed_data:
            seed_fictional_data(connection)
        connection.commit()
    finally:
        connection.close()


def seed_fictional_data(connection):
    existing_data = connection.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM transactions) +
            (SELECT COUNT(*) FROM budgets) +
            (SELECT COUNT(*) FROM savings_goals)
        """
    ).fetchone()[0]
    if existing_data:
        return

    today = date.today()
    for kind, description, category, amount_cents, day in SEED_TRANSACTIONS:
        safe_day = min(day, today.day)
        transaction_date = today.replace(day=safe_day).isoformat()
        connection.execute(
            """
            INSERT INTO transactions
                (kind, description, category, amount_cents, transaction_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (kind, description, category, amount_cents, transaction_date),
        )

    connection.executemany(
        "INSERT INTO budgets (category, limit_cents) VALUES (?, ?)",
        SEED_BUDGETS,
    )
    connection.executemany(
        """
        INSERT INTO savings_goals (name, target_cents, saved_cents)
        VALUES (?, ?, ?)
        """,
        SEED_GOALS,
    )


def get_db():
    if "database" not in g:
        g.database = connect(current_app.config["DATABASE"])
    return g.database


def close_db(error=None):
    connection = g.pop("database", None)
    if connection is not None:
        connection.close()


def add_transaction(connection, transaction):
    cursor = connection.execute(
        """
        INSERT INTO transactions
            (kind, description, category, amount_cents, transaction_date)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            transaction["kind"],
            transaction["description"],
            transaction["category"],
            transaction["amount_cents"],
            transaction["transaction_date"],
        ),
    )
    return cursor.lastrowid


def list_transactions(connection, limit=None):
    query = "SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC"
    parameters = ()
    if limit is not None:
        query += " LIMIT ?"
        parameters = (limit,)
    return connection.execute(query, parameters).fetchall()


def get_expense_totals_for_periods(
    connection: sqlite3.Connection,
    current_start: str,
    current_end: str,
    previous_start: str,
    previous_end: str,
) -> tuple[int, int]:
    """Return expense totals for the current and previous comparison periods."""
    row = connection.execute(
        """
        SELECT
            (
                SELECT COALESCE(SUM(amount_cents), 0)
                FROM transactions
                WHERE kind = 'expense'
                  AND transaction_date >= ?
                  AND transaction_date < ?
            ) AS current_expenses_cents,
            (
                SELECT COALESCE(SUM(amount_cents), 0)
                FROM transactions
                WHERE kind = 'expense'
                  AND transaction_date >= ?
                  AND transaction_date < ?
            ) AS previous_expenses_cents
        """,
        (current_start, current_end, previous_start, previous_end),
    ).fetchone()
    return row["current_expenses_cents"], row["previous_expenses_cents"]


def delete_transaction(connection, transaction_id):
    cursor = connection.execute(
        "DELETE FROM transactions WHERE id = ?", (transaction_id,)
    )
    return cursor.rowcount > 0


def save_budget(connection, budget):
    connection.execute(
        """
        INSERT INTO budgets (category, limit_cents)
        VALUES (?, ?)
        ON CONFLICT(category) DO UPDATE SET limit_cents = excluded.limit_cents
        """,
        (budget["category"], budget["limit_cents"]),
    )


def list_budgets(connection, start_date=None, end_date=None):
    if start_date is None or end_date is None:
        return connection.execute(
            "SELECT *, 0 AS spent_cents FROM budgets ORDER BY category"
        ).fetchall()
    return connection.execute(
        """
        SELECT b.id, b.category, b.limit_cents,
               COALESCE(SUM(t.amount_cents), 0) AS spent_cents
        FROM budgets AS b
        LEFT JOIN transactions AS t
          ON t.category = b.category COLLATE NOCASE
         AND t.kind = 'expense'
         AND t.transaction_date >= ?
         AND t.transaction_date < ?
        GROUP BY b.id, b.category, b.limit_cents
        ORDER BY b.category
        """,
        (start_date, end_date),
    ).fetchall()


def delete_budget(connection, budget_id):
    cursor = connection.execute("DELETE FROM budgets WHERE id = ?", (budget_id,))
    return cursor.rowcount > 0


def add_goal(connection, goal):
    cursor = connection.execute(
        """
        INSERT INTO savings_goals (name, target_cents, saved_cents)
        VALUES (?, ?, ?)
        """,
        (goal["name"], goal["target_cents"], goal["saved_cents"]),
    )
    return cursor.lastrowid


def list_goals(connection):
    return connection.execute(
        "SELECT * FROM savings_goals ORDER BY id DESC"
    ).fetchall()


def get_goal(connection, goal_id):
    return connection.execute(
        "SELECT * FROM savings_goals WHERE id = ?", (goal_id,)
    ).fetchone()


def add_goal_contribution(connection, goal_id, contribution_cents):
    cursor = connection.execute(
        """
        UPDATE savings_goals
        SET saved_cents = saved_cents + ?
        WHERE id = ? AND saved_cents + ? <= target_cents
        """,
        (contribution_cents, goal_id, contribution_cents),
    )
    return cursor.rowcount > 0


def delete_goal(connection, goal_id):
    cursor = connection.execute(
        "DELETE FROM savings_goals WHERE id = ?", (goal_id,)
    )
    return cursor.rowcount > 0
