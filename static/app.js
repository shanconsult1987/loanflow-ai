
const cache = new Map();

async function api(url, options = {}) {
    const method = (options.method || "GET").toUpperCase();

    if (method === "GET" && cache.has(url)) {
        return cache.get(url);
    }

    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    if (method === "GET") {
        cache.set(url, data);
    } else {
        cache.clear();
    }

    return data;
}

function showMessage(message) {
    document.getElementById("message").textContent = message;
}

function show(id) {
    document.querySelectorAll(
        "#dashboard > .panel"
    ).forEach(panel => panel.classList.add("hidden"));

    document.getElementById(id).classList.remove("hidden");
}

async function login() {
    try {
        const data = await api("/api/login", {
            method: "POST",
            body: JSON.stringify({
                username: document.getElementById("username").value,
                pin: document.getElementById("pin").value,
                language: document.getElementById("language").value
            })
        });

        document.getElementById("login-panel").classList.add("hidden");
        document.getElementById("dashboard").classList.remove("hidden");
        document.getElementById("welcome").textContent =
            data.message + ", " + data.employee;
        showMessage("Authentication successful");
    } catch (error) {
        showMessage(error.message);
    }
}

async function logout() {
    try {
        await api("/api/logout", {method: "POST"});
        cache.clear();
        document.getElementById("dashboard").classList.add("hidden");
        document.getElementById("login-panel").classList.remove("hidden");
    } catch (error) {
        showMessage(error.message);
    }
}

async function searchCustomer() {
    try {
        const query = new URLSearchParams({
            first_name: document.getElementById("search-first").value,
            last_name: document.getElementById("search-last").value,
            date_of_birth: document.getElementById("search-dob").value
        });

        const customers = await api("/api/customers/search?" + query);

        document.getElementById("search-results").textContent =
            JSON.stringify(customers, null, 2);
    } catch (error) {
        showMessage(error.message);
    }
}

async function createCustomer() {
    try {
        const data = await api("/api/customers", {
            method: "POST",
            body: JSON.stringify({
                first_name: document.getElementById("first").value,
                last_name: document.getElementById("last").value,
                date_of_birth: document.getElementById("dob").value,
                address: document.getElementById("address").value,
                phone: document.getElementById("phone").value,
                email: document.getElementById("email").value
            })
        });

        document.getElementById("customer-id").value = data.customer_id;
        document.getElementById("loan-customer-id").value =
            data.customer_id;

        showMessage("Customer registered. ID: " + data.customer_id);
    } catch (error) {
        showMessage(error.message);
    }
}

async function saveEmployment() {
    try {
        const data = await api("/api/employment", {
            method: "POST",
            body: JSON.stringify({
                customer_id: document.getElementById("customer-id").value,
                company_name: document.getElementById("company").value,
                net_income: document.getElementById("income").value,
                last_salary_date: document.getElementById("salary-date").value
            })
        });

        document.getElementById("employment-id").value =
            data.employment_id;

        document.getElementById("employment-result").textContent =
            "Suggested: " + data.suggested_amount +
            " | Maximum: " + data.maximum_amount;
    } catch (error) {
        showMessage(error.message);
    }
}

async function applyLoan() {
    try {
        const data = await api("/api/loans", {
            method: "POST",
            body: JSON.stringify({
                customer_id:
                    document.getElementById("loan-customer-id").value,
                employment_id:
                    document.getElementById("employment-id").value,
                requested_amount:
                    document.getElementById("amount").value
            })
        });

        document.getElementById("loan-result").textContent =
            JSON.stringify(data, null, 2);
    } catch (error) {
        showMessage(error.message);
    }
}

async function loadHistory() {
    try {
        const id = document.getElementById("history-id").value;
        const data = await api(`/api/customers/${id}/history`);

        document.getElementById("history-result").textContent =
            JSON.stringify(data, null, 2);
    } catch (error) {
        showMessage(error.message);
    }
}
