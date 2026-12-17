
# FinPlan AI – GitHub Copilot Instructions

## 1. Project Overview

FinPlan AI is a personal financial planning application
built using Python, Flask, SQLite, HTML, CSS and JavaScript.

The application supports:

- Income and expense tracking.
- Category-wise budget management.
- Savings goal tracking.
- Financial summaries.
- Financial review through specialist agents.
- MCP integration for approved read-only tools.

This is an educational application using fictional data.

## 2. Technology Standards

- Use Python 3.11 or later.
- Use Flask for backend routes.
- Use SQLite for local persistence.
- Use HTML, CSS and JavaScript for the frontend.
- Prefer Python standard library functionality.
- Do not introduce unnecessary dependencies.
- Do not introduce cloud services or external APIs
  without explicit approval.

## 3. Architecture Standards

Follow these responsibilities:

- app.py: Flask application and HTTP routes.
- database.py: Database initialization and queries.
- finance.py: Financial calculations and validation.
- agents.py: Multi-agent orchestration.
- mcp_server.py: MCP server and exposed tools.
- tests/: Automated unit tests.
- templates/: HTML templates.
- static/: CSS and JavaScript.

Do not place all business logic inside app.py.

## 4. Python Coding Standards

- Use meaningful variable and function names.
- Use type hints where appropriate.
- Write descriptive docstrings.
- Prefer small reusable functions.
- Handle invalid inputs explicitly.
- Avoid unnecessary global variables.
- Keep code readable for beginner developers.

## 5. Database Security

- Always use parameterized SQL queries.
- Never concatenate user input into SQL.
- Validate input before database insertion.
- Do not expose database credentials.
- Do not return sensitive information.

## 6. Financial Calculation Standards

- Use INR for displayed currency.
- Round monetary calculations to two decimal places.
- Handle zero income.
- Handle empty transaction lists.
- Reject negative transaction amounts.
- Avoid silently accepting invalid financial values.
- Explain the formula used in important calculations.

## 7. MCP Standards

- MCP tools must be read-only in this workshop.
- Do not expose transaction modification tools.
- Validate tool arguments.
- Do not expose secrets or credentials.
- Use only local fictional financial data.
- Keep tool responsibilities small and explicit.

## 8. Multi-Agent Standards

The application has three specialist agents:

1. Budget Analyst.
2. Savings Planner.
3. Financial Reviewer.

Each agent must have a clear responsibility.

Agents should return structured Python dictionaries.

Do not allow agents to modify financial records.

Keep the orchestrator responsible for passing results
between agents.

## 9. Testing Standards

- Use Python unittest.
- Every new financial calculation must have tests.
- Test normal, boundary and invalid inputs.
- Test zero-income scenarios.
- Test empty transaction lists.
- Test budget overruns.
- Test agent orchestration.

Run tests using:

python -m unittest discover -s tests -v

## 10. Security and Responsible AI

- Never use real bank credentials or bank statements.
- Never expose passwords, tokens or API keys.
- Do not make investment recommendations.
- Do not describe this application as a financial adviser.
- Keep the educational disclaimer visible.
- Review generated code before accepting it.

## 11. Change Management

Before implementing a multi-file feature:

1. Inspect the existing architecture.
2. Propose an implementation plan.
3. Identify impacted files.
4. Explain possible risks.
5. Wait for approval before implementation.

After implementation:

1. Review all modified files.
2. Run unit tests.
3. Explain the changes.
4. Report any remaining issues.
