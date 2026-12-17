import json
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import database
import mcp_server


class ReadOnlyDatabaseTests(unittest.TestCase):
    def test_connection_does_not_create_or_modify_databases(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "finplan.sqlite3"
            with patch.dict(os.environ, {"FINPLAN_DATABASE": str(path)}):
                with self.assertRaises(sqlite3.OperationalError):
                    mcp_server.open_read_only_database()
                self.assertFalse(path.exists())

                database.init_db(str(path))
                connection = mcp_server.open_read_only_database()
                try:
                    with self.assertRaises(sqlite3.OperationalError):
                        connection.execute("CREATE TABLE forbidden (id INTEGER)")
                finally:
                    connection.close()


class McpProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_server_starts_and_exposes_read_only_tools(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "finplan.sqlite3"
            database.init_db(str(path), seed_data=True)
            workspace = Path(mcp_server.__file__).resolve().parent
            config = json.loads((workspace / ".mcp.json").read_text(encoding="utf-8"))
            server = config["mcpServers"]["finplanLocal"]
            parameters = StdioServerParameters(
                command=server["command"],
                args=[
                    argument.replace("${workspaceFolder}", str(workspace))
                    for argument in server["args"]
                ],
                env={**os.environ, "FINPLAN_DATABASE": str(path)},
                cwd=temporary_directory,
            )
            async with stdio_client(parameters) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.list_tools()
                    self.assertEqual(
                        {tool.name for tool in result.tools},
                        {
                            "get_financial_summary",
                            "list_transactions",
                            "analyze_budgets",
                            "analyze_savings_goals",
                            "run_multi_agent_review",
                        },
                    )

                    outputs = {}
                    for name in (
                        "get_financial_summary",
                        "list_transactions",
                        "analyze_budgets",
                        "analyze_savings_goals",
                    ):
                        with self.subTest(tool=name):
                            response = await session.call_tool(name, {})
                            self.assertFalse(response.isError, response.content)
                            values = [
                                json.loads(item.text) for item in response.content
                            ]
                            outputs[name] = (
                                values[0] if name == "get_financial_summary" else values
                            )

                    self.assertEqual(
                        outputs["get_financial_summary"]["income_cents"], 14300000
                    )
                    self.assertEqual(len(outputs["list_transactions"]), 7)
                    self.assertEqual(len(outputs["analyze_budgets"]), 4)
                    self.assertEqual(len(outputs["analyze_savings_goals"]), 2)
                    self.assertIn("utilization_percent", outputs["analyze_budgets"][0])
                    self.assertIn("progress_percent", outputs["analyze_savings_goals"][0])

                    limited = await session.call_tool("list_transactions", {"limit": 1})
                    self.assertFalse(limited.isError)
                    self.assertEqual(len(limited.content), 1)

                    invalid = await session.call_tool(
                        "list_transactions", {"limit": 0}
                    )
                    self.assertTrue(invalid.isError)
                    unavailable = await session.call_tool("run_multi_agent_review", {})
                    self.assertTrue(unavailable.isError)
                    self.assertIn("not been implemented", unavailable.content[0].text)


if __name__ == "__main__":
    unittest.main()
