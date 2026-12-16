
---
applyTo: "app.py,database/**/*.sql"
---

# LoanFlow Backend Instructions

These instructions apply only to backend Python and
database schema files.

## Framework

- Use Python and Flask.
- Use SQLite.
- Use parameterized SQL queries.
- Avoid unnecessary dependencies.

## Security

- Every customer API must require authentication.
- Never expose employee PIN hashes.
- Never expose customer records without authorization.
- Validate all incoming API data.
- Never construct SQL queries using string concatenation.

## Financial rules

- Suggested loan = round(net income / 3).
- Maximum loan = net income / 2.
- Reject loan amounts above the maximum.
- Never automatically approve a loan.

## API conventions

- Return JSON.
- Use appropriate HTTP status codes.
- Return meaningful error messages.
- Avoid exposing internal exception details.

## Database conventions

- Maintain foreign key relationships.
- Use parameterized SQL.
- Do not delete existing business data without approval.
