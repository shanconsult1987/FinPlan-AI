# FinApp

FinApp is a local personal-finance planner built with Flask, SQLite, HTML, CSS, and vanilla JavaScript. Record income and expenses, set category budgets, track savings goals, and review a monthly financial summary.

> **Educational use only.** FinApp is a tracking tool, not financial, investment, tax, or legal advice. Verify entries and consult a qualified professional for advice about your circumstances.

## Features

- Record, list, and delete income and expense transactions.
- Set monthly category budgets and compare them with recorded expenses.
- Create savings goals and add contributions without exceeding the goal target.
- View monthly income, expenses, balance, savings progress, and recent activity.
- Compare this month's expenses to the same period last month.
- Store data locally in SQLite, using integer paise for exact currency calculations.
- Start with fictional sample records in a newly initialized database.

## Requirements

- Python 3.11 or newer
- pip
- Flask (installed from `requirements.txt`)

No AI model or external service is required at runtime. The MCP Python SDK is required for the local MCP server. GitHub Copilot guidance for contributors is in `.github/copilot-instructions.md`.

## Setup and run

Run these commands from the repository root in PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:FLASK_DEBUG = "1"
python app.py
```

Open <http://127.0.0.1:5000>. On first run, FinApp creates `instance/finplan.sqlite3` and inserts fictional transactions, budgets, and goals. The `instance/` database is local runtime data and is excluded from Git.

## Local MCP server

The `.mcp.json` configuration starts `mcp_server.py` over standard input/output. Start the Flask app once to create the database before calling MCP tools. The server opens the database read-only and never initializes or seeds it. It uses `instance/finplan.sqlite3` by default; set `FINPLAN_DATABASE` to an absolute SQLite path to use a different local fictional database. Restart the MCP server after installing dependencies or changing its configuration.

Use only local fictional financial data. The server exposes read-only financial summary, transaction, current-month budget utilization, and savings-goal progress tools. Their monetary fields ending in `_cents` are integer paise. The multi-agent review tool reports an error until the agent team is implemented.

For a shared or deployed environment:

- Do not enable Flask debug mode.
- Set `FINPLAN_SECRET_KEY` in the process environment to a long, random value.
- Note that the application does not load `.env` files; `.env.example` only documents supported environment variables.
- The application has no user authentication and is intended for local personal use.

## Tests

The test suite uses Python's built-in `unittest` and an isolated temporary SQLite database:

```powershell
python -m unittest discover -s tests -v
```

## Line coverage

Install `coverage` separately (it is a development tool, not an application dependency), then run:

```powershell
python -m pip install coverage
python -m coverage run -m unittest discover -s tests
python -m coverage report -m app.py database.py finance.py
```

Coverage snapshot from the earlier 22-test suite, before the MCP server tests:

| File | Statements | Covered | Missed | Line coverage | Lines not exercised |
|---|---:|---:|---:|---:|---|
| `app.py` | 117 | 91 | 26 | 78% | 79–85, 97–98, 110–116, 128–129, 138–139, 155–161, 165, 174 |
| `database.py` | 77 | 69 | 8 | 90% | 150–151, 186–189, 226–227, 266–269 |
| `finance.py` | 112 | 105 | 7 | 94% | 57, 71–72, 75, 104, 118, 128 |
| **Total** | **306** | **265** | **41** | **87%** | |

This is a point-in-time report; rerun the commands above after changing code or tests. The unexercised application lines are mainly delete routes, invalid-form and missing-goal responses, the 404 handler, and the direct script entry point.

## Key classes, modules, and interfaces

FinApp currently defines no custom Python classes. Its main interfaces are the application factory, module functions, HTTP routes, and SQLite tables:

- **Application interface — `app.py`**
  - `create_app(test_config=None)` creates and configures the Flask application.
  - `GET /` renders the financial dashboard.
  - `GET|POST /transactions` lists and records transactions.
  - `POST /transactions/<id>/delete` removes a transaction.
  - `GET|POST /budgets` lists and saves monthly category budgets.
  - `POST /budgets/<id>/delete` removes a budget.
  - `GET|POST /goals` lists and creates savings goals.
  - `POST /goals/<id>/contribute` adds a validated contribution.
  - `POST /goals/<id>/delete` removes a goal.
- **Database interface — `database.py`**
  - `init_db(...)` creates the SQLite schema and optionally seeds fictional data.
  - `get_db()` provides a request-scoped connection; `close_db(...)` closes it.
  - Query and persistence functions handle transactions, budgets, savings goals, and month-to-date expense totals.
  - Runtime SQL uses bound parameters; database amounts are stored as integer paise.
- **Finance interface — `finance.py`**
  - `validate_transaction(...)`, `validate_budget(...)`, `validate_goal(...)`, and `validate_contribution(...)` validate submitted values.
  - `calculate_summary(...)` computes the current month's income, expenses, balance, goal totals, and savings rate.
  - `expense_comparison_ranges(...)` and `calculate_spending_comparison(...)` provide comparable month-to-date periods and spending changes.
  - `current_month_range(...)` returns the month boundaries; `format_inr(...)` formats paise as INR.
- **Browser interface**
  - Jinja templates in `templates/` render pages and forms.
  - `static/css/style.css` provides responsive styling.
  - `static/js/app.js` adds confirmation prompts for delete actions; server-side validation remains authoritative.

## Project structure

```text
FinPlan-AI/
├── .github/
│   └── copilot-instructions.md  # Repository guidance for GitHub Copilot
├── static/
│   ├── css/style.css            # Responsive application styles
│   └── js/app.js                # Small browser-side enhancements
├── templates/
│   ├── base.html                # Shared layout, navigation, and disclaimer
│   ├── dashboard.html           # Monthly summary and recent activity
│   ├── transactions.html        # Transaction entry and history
│   ├── budgets.html             # Category budgets and monthly progress
│   ├── goals.html               # Savings goals and contributions
│   └── errors/404.html          # Not-found page
├── tests/
│   ├── test_app.py              # Flask routes, persistence, and seed-data tests
│   └── test_finance.py          # Validation and financial calculation tests
├── .env.example                 # Names of optional environment variables
├── .gitignore                   # Excludes local databases, secrets, and caches
├── app.py                       # Flask app factory and routes
├── database.py                  # SQLite schema, seed data, and queries
├── finance.py                   # Validation, INR formatting, and calculations
├── requirements.txt             # Runtime dependency list
├── README.md                    # Project documentation
└── instance/                    # Created at runtime; local SQLite database
```

`agents.py` is a placeholder for a later multi-agent stage.

## License

No license has been selected or included in this repository. Do not assume permission to redistribute or reuse the project; add an appropriate `LICENSE` file before publishing or sharing it.
