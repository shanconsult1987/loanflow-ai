import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

import app as loan_app


class DatabaseConnectionTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.database = str(Path(directory) / "test.db")
        self.enterContext(patch.object(loan_app, "DB", self.database))

    def test_commits_and_closes_connection(self):
        with loan_app.connect() as db:
            self.addCleanup(db.close)
            db.execute("CREATE TABLE example (value INTEGER)")
            db.execute("INSERT INTO example VALUES (?)", (1,))

        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

        verification = sqlite3.connect(self.database)
        self.addCleanup(verification.close)
        self.assertEqual(
            verification.execute("SELECT value FROM example").fetchone()[0], 1
        )

    def test_rolls_back_and_closes_connection_on_failure(self):
        with loan_app.connect() as setup:
            self.addCleanup(setup.close)
            setup.execute("CREATE TABLE example (value INTEGER)")

        with self.assertRaisesRegex(RuntimeError, "transaction failed"):
            with loan_app.connect() as db:
                self.addCleanup(db.close)
                db.execute("INSERT INTO example VALUES (?)", (1,))
                raise RuntimeError("transaction failed")

        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

        verification = sqlite3.connect(self.database)
        self.addCleanup(verification.close)
        self.assertEqual(
            verification.execute("SELECT COUNT(*) FROM example").fetchone()[0], 0
        )

    def test_closes_connection_when_setup_fails(self):
        connection = Mock()
        connection.execute.side_effect = sqlite3.OperationalError("setup failed")
        with patch.object(loan_app.sqlite3, "connect", return_value=connection):
            with self.assertRaisesRegex(sqlite3.OperationalError, "setup failed"):
                with loan_app.connect():
                    self.fail("Connection setup should fail")

        connection.close.assert_called_once()


class LoanFlowApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        schema = Path(__file__).resolve().parents[1] / "database" / "schema.sql"
        self.db.executescript(schema.read_text(encoding="utf-8"))
        self.enterContext(patch.object(loan_app, "connect", return_value=self.db))
        self.enterContext(patch.dict(loan_app.app.config, {"TESTING": True}))
        self.client = loan_app.app.test_client()

    def authenticate(self):
        with self.client.session_transaction() as session:
            session["employee"] = "test-employee"

    def create_customer(self):
        response = self.client.post("/api/customers", json={
            "first_name": "Test",
            "last_name": "Person",
            "date_of_birth": "1990-01-01",
            "address": "Example Street",
            "phone": "1234567890",
            "email": "test@example.invalid",
        })
        self.assertEqual(response.status_code, 201)
        return response.get_json()["customer_id"]

    def create_employment(self, customer_id, income):
        response = self.client.post("/api/employment", json={
            "customer_id": customer_id,
            "company_name": "Example Company",
            "net_income": income,
            "last_salary_date": "2020-01-01",
        })
        self.assertEqual(response.status_code, 201)
        return response.get_json()

    def test_customer_and_loan_endpoints_require_authentication(self):
        for method, path in (
            ("post", "/api/customers"),
            ("get", "/api/customers/search"),
            ("post", "/api/employment"),
            ("post", "/api/loans"),
            ("get", "/api/customers/1/history"),
        ):
            with self.subTest(path=path):
                response = getattr(self.client, method)(path)
                self.assertEqual(response.status_code, 401)

    def test_customer_validation_rejects_invalid_fields(self):
        self.authenticate()
        customer = {
            "first_name": "Test",
            "last_name": "Person",
            "date_of_birth": "1990-01-01",
            "address": "Example Street",
            "phone": "1234567890",
            "email": "test@example.invalid",
        }
        for field, value in (
            ("first_name", ""),
            ("last_name", "X"),
            ("date_of_birth", "not-a-date"),
            ("date_of_birth", date.today().isoformat()),
            ("phone", "invalid"),
            ("email", "invalid"),
        ):
            with self.subTest(field=field, value=value):
                response = self.client.post(
                    "/api/customers", json={**customer, field: value}
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM customers").fetchone()[0], 0)

    def test_employment_rejects_invalid_income_and_unknown_customer(self):
        self.authenticate()
        customer_id = self.create_customer()
        employment = {
            "customer_id": customer_id,
            "company_name": "Example Company",
            "net_income": 90000,
            "last_salary_date": "2020-01-01",
        }
        for income in (0, -1):
            with self.subTest(income=income):
                response = self.client.post(
                    "/api/employment", json={**employment, "net_income": income}
                )
                self.assertEqual(response.status_code, 400)
        response = self.client.post(
            "/api/employment", json={**employment, "customer_id": 999}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM employment").fetchone()[0], 0)

    def test_loan_amount_limits_and_pending_review(self):
        self.authenticate()
        customer_id = self.create_customer()
        employment_90k = self.create_employment(customer_id, 90000)
        employment_60k = self.create_employment(customer_id, 60000)
        self.assertEqual(employment_90k["suggested_amount"], 30000)
        self.assertEqual(employment_90k["maximum_amount"], 45000)
        self.assertEqual(employment_60k["suggested_amount"], 20000)
        self.assertEqual(employment_60k["maximum_amount"], 30000)

        for employment, amount, expected in (
            (employment_90k, 30000, 201),
            (employment_90k, 40000, 201),
            (employment_90k, 45000, 201),
            (employment_90k, 50000, 400),
            (employment_60k, 30000, 201),
            (employment_60k, 35000, 400),
            (employment_90k, -1000, 400),
            (employment_90k, 0, 400),
        ):
            with self.subTest(employment=employment["employment_id"], amount=amount):
                response = self.client.post("/api/loans", json={
                    "customer_id": customer_id,
                    "employment_id": employment["employment_id"],
                    "requested_amount": amount,
                })
                self.assertEqual(response.status_code, expected)
                if expected == 201:
                    self.assertEqual(response.get_json()["status"], "PENDING_REVIEW")

        loans = self.db.execute("SELECT status FROM loans").fetchall()
        self.assertEqual(len(loans), 4)
        self.assertTrue(all(loan["status"] == "PENDING_REVIEW" for loan in loans))

    def test_loan_rejects_employment_from_another_customer(self):
        self.authenticate()
        first_customer = self.create_customer()
        other_customer = self.create_customer()
        employment = self.create_employment(first_customer, 90000)

        response = self.client.post("/api/loans", json={
            "customer_id": other_customer,
            "employment_id": employment["employment_id"],
            "requested_amount": 30000,
        })

        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM loans").fetchone()[0], 0)

    def test_customer_history_includes_submitted_application(self):
        self.authenticate()
        customer_id = self.create_customer()
        employment = self.create_employment(customer_id, 90000)
        loan = self.client.post("/api/loans", json={
            "customer_id": customer_id,
            "employment_id": employment["employment_id"],
            "requested_amount": 30000,
        })
        self.assertEqual(loan.status_code, 201)

        response = self.client.get(f"/api/customers/{customer_id}/history")
        self.assertEqual(response.status_code, 200)
        history = response.get_json()
        self.assertEqual(history["customer"]["id"], customer_id)
        self.assertEqual(history["loans"][0]["id"], loan.get_json()["loan_id"])
        self.assertEqual(history["loans"][0]["status"], "PENDING_REVIEW")


if __name__ == "__main__":
    unittest.main()
