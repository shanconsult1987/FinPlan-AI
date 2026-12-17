
---
name: finplan-quality
description: Run the FinPlan AI quality workflow when reviewing or changing financial calculations, Flask routes, SQLite queries, MCP tools or multi-agent code.
---

# FinPlan AI Quality Skill

## Purpose

Perform a repeatable quality validation
of the FinPlan AI application.

Use this workflow when:

- Financial calculations are modified.
- New financial features are introduced.
- Database queries are changed.
- MCP tools are added or modified.
- Multi-agent orchestration is changed.
- Application security is reviewed.

## Step 1: Understand the Change

Inspect the modified files.

Identify:

- What functionality changed.
- Which application components are affected.
- Whether database changes are involved.
- Whether MCP tools are involved.
- Whether agents are involved.

Do not assume the implementation is correct.

## Step 2: Review Financial Logic

Inspect:

- Income calculation.
- Expense calculation.
- Monthly balance.
- Savings rate.
- Budget utilization.
- Savings goal progress.

Check zero-income and empty-data scenarios.

## Step 3: Review Database Security

Inspect SQL queries.

Verify:

- Parameterized queries are used.
- User input is validated.
- SQL statements do not concatenate user input.
- Database errors are handled appropriately.

## Step 4: Review MCP Security

Inspect the MCP server.

Verify:

- Tool descriptions are accurate.
- Tool arguments are validated.
- Tools expose only required data.
- Financial tools remain read-only.
- Secrets are not exposed.

## Step 5: Review Multi-Agent Logic

Inspect:

- Budget Analyst.
- Savings Planner.
- Financial Reviewer.
- Orchestrator.

Check:

- Each agent has one clear responsibility.
- Agent outputs are structured.
- Information is passed correctly.
- Invalid inputs are handled.

## Step 6: Execute Tests

Use the project virtual environment.

Run:

python -m unittest discover -s tests -v

Report:

- Number of tests executed.
- Tests passed.
- Tests failed.
- Any tests not executed.

Do not claim tests passed without executing them.

## Step 7: Review Application Behavior

If Flask code changed:

1. Start the application.
2. Open the local dashboard.
3. Verify the affected feature.
4. Test valid inputs.
5. Test invalid inputs.
6. Check the application logs.

## Step 8: Produce Quality Report

Return:

### Change Summary
Explain the files modified.

### Financial Logic
Explain the calculation validation.

### Security Review
List any findings.

### MCP Review
Explain tool permissions and exposure.

### Multi-Agent Review
Explain orchestration validation.

### Test Results
Report actual test execution results.

### Remaining Risks
List unresolved issues.

## Important Restrictions

- Never use real financial records.
- Never expose credentials or secrets.
- Do not modify financial data during review.
- Do not claim a test was run if it was not.
- Do not provide investment advice.
- Preserve the educational disclaimer.
