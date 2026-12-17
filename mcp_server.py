"""FinPlan local, read-only MCP server."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

from mcp.server.fastmcp import FastMCP

import database
import finance


mcp = FastMCP("FinPlan Financial Tools")


def open_read_only_database() -> sqlite3.Connection:
    """Open the existing application database without creating or changing it."""
    default_path = Path(__file__).resolve().parent / "instance" / "finplan.sqlite3"
    path = Path(os.environ.get("FINPLAN_DATABASE", str(default_path))).resolve()
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


@mcp.tool()
def get_financial_summary() -> dict:
    """Return the current month's financial summary in paise."""
    with closing(open_read_only_database()) as connection:
        transactions = database.list_transactions(connection)
        goals = database.list_goals(connection)
        return finance.calculate_summary(transactions, goals=goals)


@mcp.tool()
def list_transactions(limit: int = 20) -> list[dict]:
    """List up to 100 recent transactions, with amounts in paise."""
    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100")
    with closing(open_read_only_database()) as connection:
        return [
            dict(row) for row in database.list_transactions(connection, limit=limit)
        ]


@mcp.tool()
def analyze_budgets() -> list[dict]:
    """Return current-month budgets, expense totals, and utilization."""
    month_start, month_end = finance.current_month_range()
    with closing(open_read_only_database()) as connection:
        return [
            finance.analyze_budget(row)
            for row in database.list_budgets(connection, month_start, month_end)
        ]


@mcp.tool()
def analyze_savings_goals() -> list[dict]:
    """Return savings goals, remaining amounts, and progress."""
    with closing(open_read_only_database()) as connection:
        return [finance.analyze_goal(row) for row in database.list_goals(connection)]


@mcp.tool()
def run_multi_agent_review() -> dict:
    """Run the financial agent team when it has been implemented."""
    raise NotImplementedError("The financial agent team has not been implemented.")


if __name__ == "__main__":
    mcp.run(transport="stdio")
