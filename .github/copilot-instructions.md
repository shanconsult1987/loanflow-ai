
# LoanFlow Copilot Instructions

You are working on LoanFlow AI.

## Technology constraints

- Use Python and Flask.
- Use SQLite for persistence.
- Use HTML, CSS and vanilla JavaScript.
- Avoid unnecessary dependencies.
- Do not introduce microservices.
- Keep the application simple.

## Engineering requirements

- Validate all user inputs.
- Keep business rules deterministic.
- Use parameterized SQL.
- Never expose PINs or sensitive customer data.
- Write tests for business logic.
- Document important decisions.

## Loan rules

Suggested loan amount:
Net income divided by three, rounded to nearest whole number.

Maximum loan amount:
Net income divided by two.

## Agent boundaries

Do not approve a loan automatically.

Do not change financial rules without explicit human approval.

Produce plans and test evidence before declaring work complete.
