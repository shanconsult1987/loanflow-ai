
# LoanFlow AI

A minimal loan origination application built with Python,
Flask, SQLite, HTML, CSS and JavaScript.

## Business scenario

Employees use LoanFlow to authenticate, find customers,
register new customers, capture employment information,
calculate loan amounts and view loan history.

## Business rules

- Suggested loan = Net income / 3, rounded to nearest whole number.
- Maximum loan = Net income / 2.
- Employee must provide a valid customer record.
- Employment information must be validated.
- Loan applications are linked to customers.
- Loan decisions require human review.

## Technology

- Python
- Flask
- SQLite
- HTML, CSS and JavaScript
- GitHub
- GitHub Copilot

## Run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000

Use the virtual-environment interpreter for both installation and startup.
The project requires Flask 3.1 or newer; an older global Flask installation
may fail on Python 3.14 with `AttributeError: module 'pkgutil' has no
attribute 'get_loader'`.

The LoanFlow MCP server uses the same virtual environment. Install
`requirements.txt` before starting the `loanflow` server from the MCP
configuration; the server entry point is `mcp/server.py`.
