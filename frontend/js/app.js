
const el = (id) => document.getElementById(id);

async function api(path, method = "GET", data = null) {

    const options = {
        method,
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json"
        }
    };

    if (data !== null) {
        options.body = JSON.stringify(data);
    }

    const response = await fetch(path, options);
    const result = await response.json();

    if (!response.ok) {
        const message = typeof result.detail === "string"
            ? result.detail
            : "Request failed. Check your input.";

        const error = new Error(message);
        error.status = response.status;
        throw error;
    }

    return result;
}

function message(id, text, success = true) {
    el(id).textContent = text;
    el(id).className = success ? "success" : "error";
}

function showAuth() {
    el("dashboard").hidden = true;
    el("auth-section").hidden = false;
}

function showDashboard() {
    el("auth-section").hidden = true;
    el("dashboard").hidden = false;
}

function currency(amount) {
    return new Intl.NumberFormat("en-NG", {
        style: "currency",
        currency: "NGN"
    }).format(amount);
}

async function refreshDashboard() {

    const user = await api("/api/auth/me");
    const wallet = await api("/api/wallet/balance");
    const transactions = await api("/api/wallet/transactions");

    el("welcome-name").textContent =
        `Welcome, ${user.full_name}`;

    // Every authenticated user can open the read-only evidence monitor for their own wallet.
    const labLink = el("lab-nav-link");
    if (labLink) {
        labLink.hidden = false;
    }

    el("wallet-balance").textContent =
        currency(wallet.balance);

    const list = el("transaction-list");
    list.replaceChildren();

    if (transactions.length === 0) {
        const row = list.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 4;
        cell.textContent = "No transactions yet.";
    }

    for (const transaction of transactions) {

        const row = list.insertRow();

        const values = [
            transaction.transaction_type.replaceAll("_", " "),
            currency(transaction.amount),
            transaction.status,
            new Date(transaction.created_at).toLocaleString()
        ];

        for (const value of values) {
            row.insertCell().textContent = value;
        }
    }

    showDashboard();
}

el("show-register").onclick = () => {
    el("login-form").hidden = true;
    el("register-form").hidden = false;
    el("auth-message").textContent = "";
};

el("show-login").onclick = () => {
    el("register-form").hidden = true;
    el("login-form").hidden = false;
    el("auth-message").textContent = "";
};

el("login-form").addEventListener("submit", async (event) => {

    event.preventDefault();

    try {

        await api("/api/auth/login", "POST", {
            email: el("login-email").value,
            password: el("login-password").value
        });

        event.target.reset();
        await refreshDashboard();

    } catch (error) {

        message("auth-message", error.message, false);

    }
});

el("register-form").addEventListener("submit", async (event) => {

    event.preventDefault();

    try {

        await api("/api/auth/register", "POST", {
            full_name: el("register-name").value,
            email: el("register-email").value,
            password: el("register-password").value
        });

        event.target.reset();

        el("register-form").hidden = true;
        el("login-form").hidden = false;

        message(
            "auth-message",
            "Account created. You can now sign in."
        );

    } catch (error) {

        message("auth-message", error.message, false);

    }
});

function transactionForm(formId, endpoint, getData) {

    el(formId).addEventListener("submit", async (event) => {

        event.preventDefault();

        const form = event.target;
        const button = form.querySelector("button[type=submit]");

        button.disabled = true;

        try {

            await api(endpoint, "POST", getData());

            form.reset();

            message(
                "operation-message",
                "Transaction completed successfully."
            );

            try {
                await refreshDashboard();
            } catch {
                message(
                    "operation-message",
                    "Transaction completed. Refresh the page to update your balance."
                );
            }

        } catch (error) {

            message("operation-message", error.message, false);

        } finally {

            button.disabled = false;

        }
    });
}

transactionForm(
    "deposit-form",
    "/api/wallet/deposit",
    () => ({
        amount: el("deposit-amount").value
    })
);

transactionForm(
    "withdraw-form",
    "/api/wallet/withdraw",
    () => ({
        amount: el("withdraw-amount").value
    })
);

transactionForm(
    "transfer-form",
    "/api/transfers/send",
    () => ({
        recipient_email: el("recipient-email").value,
        amount: el("transfer-amount").value
    })
);

el("logout-button").onclick = async () => {

    try {

        await api("/api/auth/logout", "POST");
        showAuth();

    } catch (error) {

        message("operation-message", error.message, false);

    }
};

refreshDashboard().catch((error) => {
    showAuth();

    if (error.status !== 401) {
        message("auth-message", error.message, false);
    }
});
