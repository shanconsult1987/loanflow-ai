
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP


# --------------------------------------------------
# MCP SERVER
# --------------------------------------------------

mcp = FastMCP("LoanFlow MCP Server")

BASE_DIR = Path(__file__).resolve().parent
LOANS_FILE = BASE_DIR / "loans.json"


# --------------------------------------------------
# LOAN DATA STORAGE
# --------------------------------------------------

def load_loans():
    if not LOANS_FILE.exists():
        return []

    try:
        with open(LOANS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except (json.JSONDecodeError, OSError):
        return []


def save_loans(loans):
    with open(LOANS_FILE, "w", encoding="utf-8") as file:
        json.dump(loans, file, indent=4)


# --------------------------------------------------
# LOAN TOOL 1: REGISTER LOAN
# --------------------------------------------------

@mcp.tool()
def register_loan(
    applicant_name: str,
    monthly_income: float,
    loan_amount: float,
    annual_interest_rate: float,
    tenure_months: int
) -> dict:
    """Register a new loan application."""

    if monthly_income <= 0:
        return {"error": "Monthly income must be greater than zero."}

    if loan_amount <= 0 or tenure_months <= 0:
        return {"error": "Loan amount and tenure must be greater than zero."}

    if annual_interest_rate < 0:
        return {"error": "Interest rate cannot be negative."}

    loans = load_loans()

    loan_id = f"LN{len(loans) + 1:04d}"

    application = {
        "loan_id": loan_id,
        "applicant_name": applicant_name,
        "monthly_income": monthly_income,
        "loan_amount": loan_amount,
        "annual_interest_rate": annual_interest_rate,
        "tenure_months": tenure_months,
        "status": "Registered",
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    loans.append(application)
    save_loans(loans)

    return {
        "message": "Loan application registered successfully.",
        "application": application
    }


# --------------------------------------------------
# LOAN TOOL 2: CALCULATE EMI
# --------------------------------------------------

@mcp.tool()
def calculate_emi(
    loan_amount: float,
    annual_interest_rate: float,
    tenure_months: int
) -> dict:
    """Calculate monthly EMI, total payment, and interest."""

    if loan_amount <= 0 or tenure_months <= 0:
        return {"error": "Loan amount and tenure must be greater than zero."}

    if annual_interest_rate < 0:
        return {"error": "Interest rate cannot be negative."}

    monthly_rate = annual_interest_rate / 12 / 100

    if monthly_rate == 0:
        emi = loan_amount / tenure_months
    else:
        factor = (1 + monthly_rate) ** tenure_months
        emi = loan_amount * monthly_rate * factor / (factor - 1)

    total_payment = emi * tenure_months
    total_interest = total_payment - loan_amount

    return {
        "loan_amount": round(loan_amount, 2),
        "monthly_emi": round(emi, 2),
        "total_payment": round(total_payment, 2),
        "total_interest": round(total_interest, 2),
        "currency": "INR"
    }


# --------------------------------------------------
# LOAN TOOL 3: CHECK ELIGIBILITY
# --------------------------------------------------

@mcp.tool()
def check_loan_eligibility(
    monthly_income: float,
    proposed_emi: float,
    existing_monthly_obligations: float = 0
) -> dict:
    """
    Illustrative affordability check.

    This is a workshop demonstration, not a real lending
    eligibility or underwriting decision.
    """

    if monthly_income <= 0:
        return {"error": "Monthly income must be greater than zero."}

    if proposed_emi < 0 or existing_monthly_obligations < 0:
        return {"error": "EMI and obligations cannot be negative."}

    total_obligations = proposed_emi + existing_monthly_obligations
    obligation_ratio = total_obligations / monthly_income

    illustrative_limit = 0.50
    eligible = obligation_ratio <= illustrative_limit

    return {
        "monthly_income": monthly_income,
        "proposed_emi": proposed_emi,
        "existing_obligations": existing_monthly_obligations,
        "total_obligations": round(total_obligations, 2),
        "obligation_ratio_percent": round(obligation_ratio * 100, 2),
        "illustrative_result": "Within threshold" if eligible else "Above threshold",
        "threshold_percent": illustrative_limit * 100,
        "disclaimer": "Illustrative workshop calculation only. Not a lending decision."
    }


# --------------------------------------------------
# LOAN TOOL 4: GET LOAN APPLICATION
# --------------------------------------------------

@mcp.tool()
def get_loan_application(loan_id: str) -> dict:
    """Retrieve a loan application using its loan ID."""

    loans = load_loans()

    for loan in loans:
        if loan["loan_id"].lower() == loan_id.lower():
            return loan

    return {"error": f"Loan application {loan_id} was not found."}


# --------------------------------------------------
# LOAN TOOL 5: LIST LOAN APPLICATIONS
# --------------------------------------------------

@mcp.tool()
def list_loan_applications() -> list:
    """List all registered loan applications."""

    return load_loans()


# --------------------------------------------------
# GITHUB HELPERS
# --------------------------------------------------

def detect_github_repository():
    """
    Detect owner/repository from the current project's
    Git origin remote.
    """

    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            check=True
        )

        remote_url = result.stdout.strip()

        # Supports:
        # https://github.com/owner/repo.git
        # git@github.com:owner/repo.git
        # https://github.com/owner/repo

        match = re.search(
            r"github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?$",
            remote_url
        )

        if not match:
            return None

        return match.group(1), match.group(2)

    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def github_api_request(url):
    """Call the GitHub REST API."""

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "LoanFlow-MCP-Server"
    }

    token = os.getenv("GITHUB_TOKEN")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        return {
            "error": f"GitHub API returned HTTP {error.code}.",
            "details": error_body
        }

    except urllib.error.URLError as error:
        return {
            "error": "Unable to connect to GitHub.",
            "details": str(error.reason)
        }


# --------------------------------------------------
# GITHUB TOOL 6: CHECK REPOSITORY PULL REQUESTS
# --------------------------------------------------

@mcp.tool()
def check_repository_prs(
    state: str = "open",
    limit: int = 10
) -> dict:
    """
    List pull requests from the GitHub repository configured
    as this project's Git origin.

    State can be open, closed, or all.
    """

    if state not in ("open", "closed", "all"):
        return {
            "error": "Invalid state. Use open, closed, or all."
        }

    if limit < 1 or limit > 100:
        return {
            "error": "Limit must be between 1 and 100."
        }

    repository = detect_github_repository()

    if not repository:
        return {
            "error": "Could not detect a GitHub repository.",
            "instruction": (
                "Configure a GitHub origin remote in this project "
                "using git remote add origin <repository-url>."
            )
        }

    owner, repo = repository

    url = (
        f"https://api.github.com/repos/{owner}/{repo}/pulls"
        f"?state={state}&per_page={limit}&sort=updated&direction=desc"
    )

    result = github_api_request(url)

    if isinstance(result, dict) and "error" in result:
        return result

    pull_requests = []

    for pr in result:
        pull_requests.append({
            "number": pr["number"],
            "title": pr["title"],
            "author": pr["user"]["login"],
            "state": pr["state"],
            "draft": pr["draft"],
            "created_at": pr["created_at"],
            "updated_at": pr["updated_at"],
            "url": pr["html_url"],
            "head_branch": pr["head"]["ref"],
            "base_branch": pr["base"]["ref"]
        })

    return {
        "repository": f"{owner}/{repo}",
        "requested_state": state,
        "returned_count": len(pull_requests),
        "pull_requests": pull_requests
    }


# --------------------------------------------------
# START MCP SERVER
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
