# LoanFlow AI Implementation Plan

**Status:** Proposed — awaiting human approval  
**Scope:** Plan only. No application code, schema, or tests are implemented by this document.

## 1. Business requirements

- Provide a minimal loan-origination workflow for employees: authenticate, find or register a customer, record and validate employment information, calculate loan limits, submit a loan application, and view the customer's loan history.
- Calculate the suggested loan as net income divided by three, rounded to the nearest whole unit.
- Set the maximum requested loan to net income divided by two and reject requests above that maximum.
- Associate each loan application with an existing customer and that customer's employment record.
- Keep loan applications pending human review until an authorized employee explicitly records a decision. Never approve automatically.
- Support English, Spanish, and French for visible interface text and validation messages.
- Use Python, Flask, SQLite, HTML, CSS, and vanilla JavaScript; keep the application as a simple monolith without unnecessary dependencies or external integrations.
- Validate all input, use parameterized SQL, preserve foreign-key relationships, and avoid exposing PINs, PIN hashes, or unnecessary customer data.

## 2. Expected output

A locally runnable Flask application with an accessible, multilingual employee interface; authenticated JSON APIs; SQLite persistence; deterministic loan calculations and validation; a human-controlled review workflow; and focused tests for business rules, API behavior, and security boundaries.

## 3. Proposed application architecture

1. **Flask application (`app.py`)** — serves the UI and JSON API, enforces authentication, validates requests, and coordinates workflow operations.
2. **Business-rule layer** — centralizes suggested amount, maximum amount, eligibility validation, and human decision transitions so API handlers cannot bypass the rules.
3. **SQLite persistence (`database/schema.sql` plus application data-access helpers)** — owns schema creation and persistence. Enable foreign-key enforcement and use parameterized statements and transactions.
4. **Frontend (`templates/`, `static/`)** — server-rendered HTML with vanilla JavaScript and CSS; use a shared translation catalog for English, Spanish, and French.
5. **Tests (`tests/`)** — unit tests for deterministic calculations and validation, plus Flask API and SQLite integration tests.

Keep the initial implementation in-process and local. Do not add a third-party service or deployment automation as part of this scope.

## 4. Proposed API endpoints

All API responses use JSON except `204 No Content` where noted. Every endpoint that reads or changes customer or loan data requires an authenticated employee session.

| Method and path | Purpose | Key behavior |
|---|---|---|
| `POST /api/auth/login` | Authenticate employee | Accept employee identifier and PIN; return a generic authentication error on failure; establish a session on success. |
| `POST /api/auth/logout` | End employee session | Clear the session; return `204`. |
| `GET /api/me` | Return current employee's non-sensitive identity | Require authentication; never return a PIN or PIN hash. |
| `GET /api/customers?q=...` | Search customers | Require authentication and bound/validated query input; return only fields needed for employee workflow. |
| `POST /api/customers` | Register customer | Validate required fields; return the created record's non-sensitive fields. |
| `GET /api/customers/{customer_id}` | Retrieve a customer | Require authentication and authorization; return `404` for an unknown or inaccessible record. |
| `POST /api/customers/{customer_id}/employment` | Record employment information | Require an existing customer; validate employer/job and income fields; associate the record with that customer. |
| `GET /api/customers/{customer_id}/loan-applications` | View customer loan history | Require authentication and authorization; return a limited, non-sensitive history. |
| `POST /api/customers/{customer_id}/loan-applications` | Submit a loan application | Accept the employment record and requested amount; verify the employment record belongs to the customer; calculate limits on the server; reject amounts above maximum; create the application in `pending_review`. |
| `GET /api/loan-applications/{application_id}` | Retrieve application details | Require authentication and authorization; do not expose unrelated customer data. |
| `POST /api/loan-applications/{application_id}/decision` | Record a human review decision | Require an authenticated, authorized employee and a pending application; accept an explicit approve/reject decision and rationale; record the actor and time; never invoke this automatically during submission. |

Use consistent JSON error shapes with meaningful public messages and appropriate status codes (`400` malformed input, `401` unauthenticated, `403` unauthorized, `404` missing/inaccessible resource, `409` invalid state transition, `422` business-rule validation failure, and `429` throttled authentication attempts). Do not return stack traces or internal exception details.

## 5. Proposed database entities

- **Employee** — primary key, unique login identifier, PIN hash, active flag, and creation timestamp. Store no plaintext PIN. The authorization policy for recording loan decisions must be confirmed before implementation.
- **Customer** — primary key, only the customer attributes needed by the approved workflow, and creation/update timestamps. Avoid collecting optional sensitive fields without a stated business need.
- **EmploymentRecord** — primary key, customer foreign key, required employment fields, net income, income period, and creation timestamp. Keep historical records rather than silently overwriting income used by earlier applications.
- **LoanApplication** — primary key, customer and employment-record foreign keys, requested/suggested/maximum amounts, status, submitting employee, and submission timestamp. Persist the calculated values used at submission for review traceability.
- **LoanDecision** — primary key, application foreign key, deciding employee foreign key, explicit decision, rationale, and decision timestamp. Keep decisions attributable and prevent duplicate or conflicting decisions for an already-decided application.

Use restrictive foreign-key behavior for business records; do not cascade-delete customer, employment, application, or decision history. Define indexes for employee login identifiers, customer lookup fields, and customer/application history queries as supported by actual query patterns.

## 6. Validation rules

- Require authentication and authorization before any customer or loan data access.
- Reject missing, malformed, oversized, or unexpected request fields; validate server-side even when the browser also validates.
- Require the customer and employment record to exist, and verify the employment record belongs to the customer in the URL.
- Require net income and requested amount to be positive numeric values; reject zero and negative values. Reject non-finite values and invalid numeric formats.
- Require the fields identified as mandatory in the approved customer/employment form; bound text lengths and normalize whitespace.
- Compute suggested and maximum amounts on the server. Never trust client-supplied calculated amounts or status values.
- Reject a requested amount above `net income / 2`; accept a request exactly equal to the maximum.
- Permit a decision only for a pending application and only through an explicit employee action. Record the decision-maker, timestamp, outcome, and rationale.
- Use parameterized SQL for all data values. Escape or safely render user-controlled text in HTML.
- Return stable, localized user-facing validation messages while keeping internal errors out of API responses.

**Business-rule details requiring confirmation:** the source says “rounded to the nearest whole number” but does not define halfway/tie behavior; `round()` in Python uses ties-to-even. The currency/unit and representation of half-unit maximums are also unspecified. Confirm these before implementation and tests; do not change the stated formula. The income period and mandatory customer/employment fields must likewise be agreed before finalizing the schema and UI.

## 7. Security risks and mitigations

| Risk | Planned mitigation |
|---|---|
| Unauthorized customer record access or insecure direct object references | Require an employee session on every customer/loan API; authorize every referenced record and verify customer/employment relationships. |
| PIN disclosure, guessing, or brute force | Store only a salted one-way PIN hash using an established password-hashing utility; use generic login errors, throttling/lockout, and never log or return PIN data. Confirm PIN policy and operational lockout behavior. |
| Session theft or forgery | Use a strong secret supplied outside source control; configure session cookies as `HttpOnly`, `SameSite`, and `Secure` in HTTPS deployments; expire sessions and clear them on logout. |
| Cross-site request forgery on cookie-authenticated mutations | Apply CSRF protection to state-changing requests and avoid state changes on `GET`; confirm the chosen mechanism without adding unnecessary dependencies. |
| SQL injection | Parameterize all SQL values; avoid building SQL from user input. |
| XSS or unsafe disclosure | Escape user-controlled text, return only fields needed by the UI, and exclude PIN hashes and unnecessary personal data from API payloads and logs. |
| Incorrect financial limits or client tampering | Centralize deterministic server-side calculation; compare against the maximum on the server; reject invalid amounts and persist the calculation snapshot. |
| Automatic or unauthorized approval | Default new applications to `pending_review`; require an explicit, authorized decision request; record an immutable decision trail and reject invalid transitions. |
| Sensitive data loss or unauthorized deletion | Use foreign keys and restrictive deletion behavior; do not delete existing business data without approval. Define backup/retention operations only after human review. |
| Local development secrets or unsafe deployment defaults | Do not commit credentials; fail clearly if required secrets are absent in deployment configuration; document local setup and production security requirements. |

## 8. Files anticipated for implementation

The repository currently contains documentation/instructions and empty application-related directories, but no Flask application, database schema, frontend, or tests. Anticipated implementation files are:

- `app.py`
- `database/schema.sql` and, if needed, a small SQLite data-access module
- `templates/` for login, customer search/detail, application, and review screens
- `static/` for localized UI strings, vanilla JavaScript, and CSS
- `tests/` for business-rule, API, authentication, and persistence tests
- `README.md` for verified run instructions and important implementation decisions
- `requirements.txt` only if a required dependency is absent; prefer existing Flask and standard-library functionality
- `artifacts/plan.md` (this plan)

This list is provisional and should be reconciled with human approval and the actual implementation design before coding. Preserve unrelated existing working-tree changes.

## 9. Acceptance criteria

1. An employee can authenticate and end a session; failed authentication does not disclose whether an account exists or reveal PIN data.
2. Unauthenticated requests to customer and loan endpoints are rejected.
3. An authenticated employee can find/register a customer, record valid employment information, submit an application, and view that customer's history.
4. The server calculates the suggested amount using the approved rounding interpretation and the maximum using net income divided by two; a request at the maximum is accepted and one above it is rejected.
5. Invalid income, amount, customer ID, or mismatched employment/customer relationship is rejected with a meaningful JSON error and no unintended database write.
6. New applications remain pending human review. No code path approves an application as a side effect of submission or calculation.
7. Only an authorized, explicit human decision can transition a pending application; decision actor, time, outcome, and rationale are persisted.
8. SQLite foreign keys prevent orphaned records, SQL values are parameterized, and business history is not silently deleted.
9. All visible UI labels and validation messages are available in English, Spanish, and French; the interface remains usable with keyboard navigation and clear labels.
10. Tests cover business-rule boundaries, validation failures, authentication/authorization, relationship checks, persistence, and human-only decisions.
11. The application starts using the documented local setup without unnecessary dependencies; API failures do not expose internal exception details.

## 10. Failure scenarios to handle

- Missing or invalid employee credentials, disabled employee, repeated failed login attempts, or expired session.
- Malformed JSON, missing fields, invalid numeric values, oversized text, or unsupported values.
- Unknown customer/application, inactive or unauthorized employee, or employment record belonging to another customer.
- Zero/negative income or requested amount; amount exceeding maximum; ambiguous half-unit/tie calculation until resolved.
- Duplicate or stale decision request, application not pending review, or concurrent state change.
- SQLite constraint/locking error or transaction failure: roll back the operation and return a safe error without partial business records.
- Missing/invalid session secret or unavailable database: fail explicitly and do not use insecure fallback credentials.
- Missing translation key: test-detect the omission rather than silently showing untranslated or misleading text.

## 11. Test scenarios

### Business-rule unit tests

- Income `90000`: suggested amount is `30000`; maximum is `45000`.
- Income `60000`: suggested amount is `20000`; maximum is `30000`.
- Requests of `30000`, `40000`, and `45000` against income `90000` are accepted; `50000` is rejected.
- Request `35000` against income `60000` is rejected.
- Zero/negative income and zero/negative requested amount are rejected.
- Add exact halfway rounding cases once tie behavior is approved; test odd income values and maximum boundary precision after currency/unit representation is approved.

### API and persistence tests

- Valid employee login/logout; generic rejection for invalid credentials; throttling behavior.
- Every customer/application endpoint rejects unauthenticated access.
- Customer creation, retrieval, search, and history return only permitted fields.
- Missing customer and employment-record/customer mismatch are rejected; foreign keys prevent orphan records.
- Invalid/malformed request bodies return the documented status and JSON shape without partial writes.
- A new application is pending review and stores server-computed limits; forged client-supplied values/status are ignored or rejected.
- Explicit decision by an authorized employee succeeds once; unauthenticated, unauthorized, duplicate, or invalid-state decisions fail; decision attribution is retained.
- SQL-like input is treated as data; PIN and PIN hash do not appear in responses or logs.

### UI and localization tests

- Required fields validate before submission; invalid forms cannot be submitted.
- API errors are displayed meaningfully and successful updates refresh/clear stale cached data.
- Verify visible labels and validation messages for English, Spanish, and French; verify keyboard-accessible labels and controls.

## 12. Approval requirements and next step

Human approval is required before implementation. Before coding, confirm:

1. The proposed endpoint set, employee authorization model, and who may record loan decisions.
2. Rounding behavior for exact halfway cases, currency/unit, and how fractional maximum values are represented.
3. Income period and the minimum customer/employment fields that the application must collect.
4. Whether to proceed with the proposed security controls and application scope.

No loan decision, production change, external integration, or change to financial rules is part of this plan. Stop here until the human reviews and approves the plan and resolves the listed business decisions.
