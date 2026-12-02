
const el = (id) => document.getElementById(id);

async function getData(path) {

    const response = await fetch(path, {
        credentials: "same-origin",
        cache: "no-store"
    });

    if (!response.ok) {

        if (response.status === 403) {
            throw new Error(
                "Administrator access required."
            );
        }

        if (response.status === 401) {
            throw new Error(
                "Please sign in first."
            );
        }

        throw new Error("Unable to load information.");
    }

    return response.json();
}

function addRow(table, values) {

    const row = table.insertRow();

    for (const value of values) {
        row.insertCell().textContent = value ?? "—";
    }
}

async function loadAdmin() {

    el("admin-content").hidden = true;

    try {

        const user = await getData("/api/auth/me");

        if (user.role !== "admin") {
            throw new Error(
                "Administrator access required."
            );
        }

        const [stats, users, logs] = await Promise.all([
            getData("/api/admin/statistics"),
            getData("/api/admin/users"),
            getData("/api/admin/audit-logs")
        ]);

        el("total-users").textContent =
            stats.total_users;

        el("total-wallets").textContent =
            stats.total_wallets;

        el("total-transactions").textContent =
            stats.total_transactions;

        el("total-transfers").textContent =
            stats.total_transfers;

        el("total-audit-events").textContent =
            stats.total_audit_events;

        const usersTable = el("admin-users");
        usersTable.replaceChildren();

        for (const user of users) {

            addRow(usersTable, [
                user.id,
                user.full_name,
                user.email,
                user.role,
                user.balance
            ]);
        }

        const logsTable = el("admin-logs");
        logsTable.replaceChildren();

        for (const log of logs) {

            addRow(logsTable, [
                log.id,
                log.user_id,
                log.action,
                log.status,
                log.description,
                new Date(log.created_at).toLocaleString()
            ]);
        }

        el("admin-message").textContent =
            "Administrator session verified.";

        el("admin-message").className = "success";

        el("admin-content").hidden = false;

    } catch (error) {

        el("admin-users").replaceChildren();
        el("admin-logs").replaceChildren();

        el("admin-message").textContent =
            error.message;

        el("admin-message").className = "error";

        el("admin-content").hidden = true;
    }
}

el("refresh-admin").onclick = loadAdmin;

loadAdmin();
