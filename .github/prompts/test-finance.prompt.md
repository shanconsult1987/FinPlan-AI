
---
description: Generate and explain unit tests for FinPlan financial calculations.
---

# FinPlan Financial Test Generator

Act as an experienced Python test engineer.

Inspect the selected code and its callers.

Generate unittest test cases covering:

1. Normal income and expenses.
2. Zero income.
3. Negative transaction amounts.
4. Empty transactions.
5. Budget overruns.
6. Savings goal completion.
7. Invalid dates.
8. Large monetary values.

For each test explain:

- Test objective.
- Input.
- Expected output.
- Defect it can detect.

Use the existing unittest framework.

Do not modify production code.

Present the tests for developer review.
