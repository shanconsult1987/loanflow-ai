
import csv
import os
import sys
import tempfile
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as loan_app


def run_evaluation():
    temp = tempfile.NamedTemporaryFile(delete=False)
    temp.close()

    original_db = loan_app.DB
    loan_app.DB = temp.name

    try:
        loan_app.initialize_database()

        client = loan_app.app.test_client()

        client.post(
            "/api/login",
            json={
                "username": "employee1",
                "pin": "2468",
                "language": "en"
            }
        )

        passed = 0
        failed = 0

        with open("evaluation/evaluation.csv", newline="") as file:
            rows = csv.DictReader(file)

            for index, row in enumerate(rows, start=1):
                income = float(row["net_income"])
                amount = float(row["requested_amount"])

                customer = client.post(
                    "/api/customers",
                    json={
                        "first_name": "Eval",
                        "last_name": "User",
                        "date_of_birth": "1990-05-15",
                        "address": "Evaluation Street",
                        "phone": "9876543210",
                        "email": f"eval{index}@example.com"
                    }
                )

                customer_id = customer.json["customer_id"]

                employment = client.post(
                    "/api/employment",
                    json={
                        "customer_id": customer_id,
                        "company_name": "Evaluation Company",
                        "net_income": income,
                        "last_salary_date": "2026-12-01"
                    }
                )

                employment_id = employment.json["employment_id"]

                loan = client.post(
                    "/api/loans",
                    json={
                        "customer_id": customer_id,
                        "employment_id": employment_id,
                        "requested_amount": amount
                    }
                )

                actual_suggested = employment.json["suggested_amount"]
                actual_maximum = employment.json["maximum_amount"]

                actual_status = (
                    "ACCEPT" if loan.status_code == 201 else "REJECT"
                )

                checks = [
                    actual_suggested == int(row["expected_suggested"]),
                    actual_maximum == float(row["expected_maximum"]),
                    actual_status == row["expected_status"]
                ]

                if all(checks):
                    passed += 1
                    print(f"PASS: Evaluation case {index}")
                else:
                    failed += 1
                    print(f"FAIL: Evaluation case {index}")
                    print({
                        "expected": row,
                        "actual_suggested": actual_suggested,
                        "actual_maximum": actual_maximum,
                        "actual_status": actual_status
                    })

        print("\nEvaluation Summary")
        print("------------------")
        print("Passed:", passed)
        print("Failed:", failed)
        print("Total:", passed + failed)

        return failed == 0

    finally:
        loan_app.DB = original_db
        if os.path.exists(temp.name):
            os.remove(temp.name)


if __name__ == "__main__":
    if not run_evaluation():
        raise SystemExit(1)
