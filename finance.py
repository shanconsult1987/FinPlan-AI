from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


MAX_AMOUNT_CENTS = 9_223_372_036_854_775_807


def today():
    return date.today()


def current_month_range(on_date=None):
    current = on_date or today()
    start = current.replace(day=1)
    if current.month == 12:
        end = current.replace(year=current.year + 1, month=1, day=1)
    else:
        end = current.replace(month=current.month + 1, day=1)
    return start.isoformat(), end.isoformat()


def expense_comparison_ranges(
    on_date: date | None = None,
) -> tuple[str, str, str, str]:
    """Return comparable current and previous month-to-date date ranges."""
    current = on_date or today()
    current_start = current.replace(day=1)
    current_end = current + timedelta(days=1)

    previous_month = current_start - timedelta(days=1)
    previous_start = previous_month.replace(day=1)
    previous_month_days = monthrange(previous_month.year, previous_month.month)[1]
    previous_day = min(current.day, previous_month_days)
    previous_end = previous_start.replace(day=previous_day) + timedelta(days=1)

    return (
        current_start.isoformat(),
        current_end.isoformat(),
        previous_start.isoformat(),
        previous_end.isoformat(),
    )


def calculate_spending_comparison(
    current_expenses_cents: int, previous_expenses_cents: int
) -> dict[str, int | float | str | None]:
    """Compare expense totals and return the delta and percentage change."""
    change_cents = current_expenses_cents - previous_expenses_cents
    if previous_expenses_cents == 0:
        change_percent = 0.0 if current_expenses_cents == 0 else None
        change_label = "No change" if current_expenses_cents == 0 else "New spending"
    else:
        change_percent = round(change_cents / previous_expenses_cents * 100, 1)
        if change_cents > 0:
            change_label = "Higher spending than last month"
        elif change_cents < 0:
            change_label = "Lower spending than last month"
        else:
            change_label = "No change"

    return {
        "current_expenses_cents": current_expenses_cents,
        "previous_expenses_cents": previous_expenses_cents,
        "change_cents": change_cents,
        "change_percent": change_percent,
        "change_label": change_label,
    }


def parse_amount(value, *, allow_zero=False):
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount in rupees.") from None

    if not amount.is_finite():
        raise ValueError("Enter a valid amount in rupees.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValueError("Amount must be greater than zero.")
    amount_cents = amount * 100
    if amount_cents > MAX_AMOUNT_CENTS:
        raise ValueError("Amount is too large.")
    if amount_cents != amount_cents.to_integral_value():
        raise ValueError("Use no more than two decimal places.")
    return int(amount_cents)


def validate_transaction(form):
    kind = form.get("kind", "").strip().lower()
    if kind not in {"income", "expense"}:
        raise ValueError("Choose income or expense.")

    description = form.get("description", "").strip()
    category = form.get("category", "").strip()
    if not description or len(description) > 100:
        raise ValueError("Description is required and must be 100 characters or fewer.")
    if not category or len(category) > 40:
        raise ValueError("Category is required and must be 40 characters or fewer.")

    transaction_date = form.get("transaction_date", "").strip()
    try:
        parsed_date = date.fromisoformat(transaction_date)
    except ValueError:
        raise ValueError("Enter a valid transaction date.") from None
    if parsed_date.isoformat() != transaction_date:
        raise ValueError("Enter a valid transaction date.")

    return {
        "kind": kind,
        "description": description,
        "category": category,
        "amount_cents": parse_amount(form.get("amount", "")),
        "transaction_date": transaction_date,
    }


def validate_budget(form):
    category = form.get("category", "").strip()
    if not category or len(category) > 40:
        raise ValueError("Category is required and must be 40 characters or fewer.")
    return {
        "category": category,
        "limit_cents": parse_amount(form.get("limit", "")),
    }


def validate_goal(form):
    name = form.get("name", "").strip()
    if not name or len(name) > 80:
        raise ValueError("Goal name is required and must be 80 characters or fewer.")

    target_cents = parse_amount(form.get("target", ""))
    saved_cents = parse_amount(form.get("saved", "0"), allow_zero=True)
    if saved_cents > target_cents:
        raise ValueError("Saved amount cannot be greater than the goal target.")
    return {
        "name": name,
        "target_cents": target_cents,
        "saved_cents": saved_cents,
    }


def validate_contribution(form):
    return parse_amount(form.get("amount", ""))


def calculate_summary(transactions, goals=(), on_date=None):
    current = on_date or today()
    month_start, month_end = current_month_range(current)
    income_cents = 0
    expense_cents = 0
    for transaction in transactions:
        transaction_date = transaction["transaction_date"]
        if month_start <= transaction_date < month_end:
            if transaction["kind"] == "income":
                income_cents += transaction["amount_cents"]
            elif transaction["kind"] == "expense":
                expense_cents += transaction["amount_cents"]
    return {
        "income_cents": income_cents,
        "expense_cents": expense_cents,
        "balance_cents": income_cents - expense_cents,
        "saved_cents": sum(goal["saved_cents"] for goal in goals),
        "goal_target_cents": sum(goal["target_cents"] for goal in goals),
        "savings_rate": (
            round((income_cents - expense_cents) / income_cents * 100, 1)
            if income_cents
            else 0
        ),
    }


def analyze_budget(budget):
    """Return budget utilization: spending divided by limit, as a percentage."""
    result = dict(budget)
    result["remaining_cents"] = budget["limit_cents"] - budget["spent_cents"]
    result["utilization_percent"] = round(
        budget["spent_cents"] * 100 / budget["limit_cents"], 2
    )
    return result


def analyze_goal(goal):
    """Return goal progress: saved amount divided by target, as a percentage."""
    result = dict(goal)
    result["remaining_cents"] = goal["target_cents"] - goal["saved_cents"]
    result["progress_percent"] = round(
        goal["saved_cents"] * 100 / goal["target_cents"], 2
    )
    return result


def format_inr(amount_cents):
    amount = int(amount_cents)
    rupees, paise = divmod(abs(amount), 100)
    digits = str(rupees)
    if len(digits) > 3:
        last_three = digits[-3:]
        leading = digits[:-3]
        groups = []
        while len(leading) > 2:
            groups.insert(0, leading[-2:])
            leading = leading[:-2]
        if leading:
            groups.insert(0, leading)
        digits = ",".join(groups + [last_three])
    sign = "-" if amount < 0 else ""
    return f"{sign}₹{digits}.{paise:02d}"
