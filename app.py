
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import date, datetime
from functools import wraps

from flask import (
    Flask, jsonify, request, render_template,
    session
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get(
    "LOANFLOW_SECRET_KEY",
    "development-only-change-before-deployment"
)

DB = "loanflow.db"

TRANSLATIONS = {
    "en": {
        "title": "Loan Application Management",
        "welcome": "Welcome",
        "search": "Search Customer",
        "apply": "Apply for Loan",
        "history": "Loan History"
    },
    "es": {
        "title": "Gestión de solicitudes de préstamo",
        "welcome": "Bienvenido",
        "search": "Buscar Cliente",
        "apply": "Solicitar Préstamo",
        "history": "Historial de Préstamos"
    },
    "fr": {
        "title": "Gestion des demandes de prêt",
        "welcome": "Bienvenue",
        "search": "Rechercher un client",
        "apply": "Demander un prêt",
        "history": "Historique des prêts"
    }
}


@contextmanager
def connect():
    with closing(sqlite3.connect(DB)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            yield connection


def log_activity(customer_id, activity_type, description):
    with connect() as db:
        db.execute(
            """
            INSERT INTO activities
            (customer_id, activity_type, description, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                customer_id,
                activity_type,
                description,
                datetime.now().isoformat()
            )
        )


def initialize_database():
    with connect() as db:
        with open("database/schema.sql", encoding="utf-8") as file:
            db.executescript(file.read())

        employee = db.execute(
            "SELECT id FROM employees WHERE username = ?",
            ("employee1",)
        ).fetchone()

        if not employee:
            db.execute(
                "INSERT INTO employees (username, pin_hash) VALUES (?, ?)",
                (
                    "employee1",
                    generate_password_hash("2468")
                )
            )


def authenticated(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "employee" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return function(*args, **kwargs)
    return wrapper


def validate_customer(data):
    required = [
        "first_name", "last_name", "date_of_birth",
        "address", "phone", "email"
    ]

    if any(not str(data.get(field, "")).strip() for field in required):
        return "All customer fields are required."

    if not re.fullmatch(r"[A-Za-zÀ-ÿ '-]{2,60}", data["first_name"]):
        return "Invalid first name."

    if not re.fullmatch(r"[A-Za-zÀ-ÿ '-]{2,60}", data["last_name"]):
        return "Invalid last name."

    try:
        dob = date.fromisoformat(data["date_of_birth"])
        if dob >= date.today():
            return "Date of birth must be in the past."
    except ValueError:
        return "Date of birth must use YYYY-MM-DD."

    if not re.fullmatch(r"[0-9+\- ]{7,20}", data["phone"]):
        return "Invalid phone number."

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]):
        return "Invalid email address."

    return None


@app.route("/")
def home():
    return render_template("index.html")


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "")
    pin = str(data.get("pin", ""))

    if not re.fullmatch(r"\d{4}", pin):
        return jsonify({"error": "PIN must contain four digits"}), 400

    with connect() as db:
        employee = db.execute(
            "SELECT * FROM employees WHERE username = ?",
            (username,)
        ).fetchone()

    if not employee or not check_password_hash(employee["pin_hash"], pin):
        return jsonify({"error": "Invalid credentials"}), 401

    session.clear()
    session["employee"] = username

    language = data.get("language", "en")
    session["language"] = (
        language if language in TRANSLATIONS else "en"
    )

    return jsonify({
        "message": TRANSLATIONS[session["language"]]["welcome"],
        "employee": username
    })


@app.post("/api/logout")
@authenticated
def logout():
    session.clear()
    return jsonify({"message": "Logged out"})


@app.get("/api/language/<language>")
@authenticated
def language(language):
    if language not in TRANSLATIONS:
        return jsonify({"error": "Unsupported language"}), 400

    session["language"] = language
    return jsonify(TRANSLATIONS[language])


@app.get("/api/customers/search")
@authenticated
def search_customers():
    first = request.args.get("first_name", "").strip()
    last = request.args.get("last_name", "").strip()
    dob = request.args.get("date_of_birth", "").strip()

    with connect() as db:
        rows = db.execute(
            """
            SELECT * FROM customers
            WHERE first_name LIKE ?
            AND last_name LIKE ?
            AND date_of_birth = ?
            """,
            (f"%{first}%", f"%{last}%", dob)
        ).fetchall()

    return jsonify([dict(row) for row in rows])


@app.post("/api/customers")
@authenticated
def create_customer():
    data = request.get_json(silent=True) or {}
    error = validate_customer(data)

    if error:
        return jsonify({"error": error}), 400

    with connect() as db:
        cursor = db.execute(
            """
            INSERT INTO customers
            (first_name, last_name, date_of_birth,
             address, phone, email, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["first_name"].strip(),
                data["last_name"].strip(),
                data["date_of_birth"],
                data["address"].strip(),
                data["phone"].strip(),
                data["email"].strip(),
                datetime.now().isoformat()
            )
        )
        customer_id = cursor.lastrowid

    log_activity(
        customer_id, "CUSTOMER_CREATED",
        "Customer registration completed"
    )

    return jsonify({"customer_id": customer_id}), 201


@app.post("/api/employment")
@authenticated
def save_employment():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data["customer_id"])
        income = float(data["net_income"])
        salary_date = date.fromisoformat(data["last_salary_date"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid employment information"}), 400

    company = str(data.get("company_name", "")).strip()

    if not company or income <= 0 or salary_date > date.today():
        return jsonify({"error": "Invalid employment details"}), 400

    with connect() as db:
        customer = db.execute(
            "SELECT id FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if not customer:
            return jsonify({"error": "Customer not found"}), 404

        cursor = db.execute(
            """
            INSERT INTO employment
            (customer_id, company_name, net_income, last_salary_date)
            VALUES (?, ?, ?, ?)
            """,
            (customer_id, company, income, salary_date.isoformat())
        )

        employment_id = cursor.lastrowid

    log_activity(
        customer_id, "EMPLOYMENT_CAPTURED",
        "Employment information recorded"
    )

    return jsonify({
        "employment_id": employment_id,
        "suggested_amount": round(income / 3),
        "maximum_amount": income / 2
    }), 201


@app.post("/api/loans")
@authenticated
def create_loan():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data["customer_id"])
        employment_id = int(data["employment_id"])
        requested = float(data["requested_amount"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Invalid loan request"}), 400

    if requested <= 0:
        return jsonify({"error": "Loan amount must be positive"}), 400

    with connect() as db:
        employment = db.execute(
            """
            SELECT * FROM employment
            WHERE id = ? AND customer_id = ?
            """,
            (employment_id, customer_id)
        ).fetchone()

        if not employment:
            return jsonify({"error": "Employment record not found"}), 404

        income = employment["net_income"]
        suggested = round(income / 3)
        maximum = income / 2

        if requested > maximum:
            return jsonify({
                "error": "Requested amount exceeds maximum",
                "maximum_amount": maximum
            }), 400

        cursor = db.execute(
            """
            INSERT INTO loans
            (customer_id, employment_id, requested_amount,
             suggested_amount, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                customer_id,
                employment_id,
                requested,
                suggested,
                "PENDING_REVIEW",
                datetime.now().isoformat()
            )
        )

        loan_id = cursor.lastrowid

    log_activity(
        customer_id, "LOAN_SUBMITTED",
        f"Loan {loan_id} submitted for human review"
    )

    return jsonify({
        "loan_id": loan_id,
        "suggested_amount": suggested,
        "maximum_amount": maximum,
        "status": "PENDING_REVIEW"
    }), 201


@app.get("/api/customers/<int:customer_id>/history")
@authenticated
def customer_history(customer_id):
    with connect() as db:
        customer = db.execute(
            "SELECT * FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if not customer:
            return jsonify({"error": "Customer not found"}), 404

        loans = db.execute(
            "SELECT * FROM loans WHERE customer_id = ?",
            (customer_id,)
        ).fetchall()

        activities = db.execute(
            """
            SELECT * FROM activities
            WHERE customer_id = ?
            ORDER BY created_at DESC
            """,
            (customer_id,)
        ).fetchall()

    return jsonify({
        "customer": dict(customer),
        "loans": [dict(row) for row in loans],
        "activities": [dict(row) for row in activities]
    })


if __name__ == "__main__":
    initialize_database()
    app.run(host="127.0.0.1", port=5000, debug=False)
