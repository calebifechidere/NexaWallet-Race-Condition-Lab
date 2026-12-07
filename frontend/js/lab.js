const el = (id) => document.getElementById(id);

let currentSnapshot = null;
let baselineSnapshot = null;
let latestEvidence = null;

function money(value, currency = "NGN") {
    return new Intl.NumberFormat("en-NG", {
        style: "currency",
        currency
    }).format(Number(value || 0));
}

async function api(path) {
    const response = await fetch(path, {
        method: "GET",
        credentials: "same-origin",
        cache: "no-store",
        headers: { "Accept": "application/json" }
    });
    const result = await response.json().catch(() => ({}));

    if (!response.ok) {
        const error = new Error(
            typeof result.detail === "string"
                ? result.detail
                : `Request failed (HTTP ${response.status}).`
        );
        error.status = response.status;
        throw error;
    }
    return result;
}

function setStatus(text, kind = "") {
    const node = el("lab-status");
    node.textContent = text;
    node.className = kind;
}

function showTransactions(transactions, currency) {
    const body = el("transaction-list");
    body.replaceChildren();

    if (!transactions.length) {
        const row = body.insertRow();
        const cell = row.insertCell();
        cell.colSpan = 5;
        cell.textContent = "No transactions recorded for this wallet yet.";
        return;
    }

    for (const transaction of transactions) {
        const row = body.insertRow();
        const values = [
            transaction.id,
            String(transaction.transaction_type || "").replaceAll("_", " "),
            money(transaction.amount, currency),
            transaction.status,
            new Date(transaction.created_at).toLocaleString()
        ];
        for (const value of values) row.insertCell().textContent = value;
    }
}

function makeSnapshot(account, history) {
    return {
        captured_at: new Date().toISOString(),
        user_id: account.user_id,
        wallet_id: account.wallet_id,
        full_name: account.full_name,
        email: account.email,
        role: account.role,
        balance: account.balance,
        currency: account.currency,
        transaction_count: history.count,
        transactions: history.transactions
    };
}

async function refreshAccount() {
    setStatus("Refreshing the currently signed-in wallet...", "");
    el("refresh-all").disabled = true;

    try {
        const [accountData, history] = await Promise.all([
            api("/api/lab/me"),
            api("/api/lab/me/transactions")
        ]);

        const account = accountData.account;
        if (baselineSnapshot && (
            baselineSnapshot.wallet_id !== account.wallet_id ||
            baselineSnapshot.user_id !== account.user_id
        )) {
            baselineSnapshot = null;
            latestEvidence = null;
            el("baseline-summary").textContent =
                "The signed-in account changed. Capture a new baseline.";
            el("comparison-result").textContent =
                "Capture a new baseline for the currently signed-in account.";
        }
        currentSnapshot = makeSnapshot(account, history);

        el("account-name").textContent = account.full_name;
        el("account-email").textContent = account.email;
        el("wallet-balance").textContent = money(account.balance, account.currency);
        el("wallet-meta").textContent = `Wallet #${account.wallet_id} · User #${account.user_id}`;
        el("transaction-count").textContent = `${history.count} transaction${history.count === 1 ? "" : "s"}`;
        el("admin-nav-link").hidden = account.role !== "admin";

        showTransactions(history.transactions, account.currency);
        el("capture-baseline").disabled = false;
        el("download-evidence").disabled = !baselineSnapshot;
        el("compare-current").disabled = !baselineSnapshot;

        if (baselineSnapshot) {
            el("evidence").textContent = JSON.stringify({
                baseline: baselineSnapshot,
                current: currentSnapshot
            }, null, 2);
        } else {
            el("evidence").textContent = JSON.stringify({ current: currentSnapshot }, null, 2);
        }

        setStatus("Showing the actual wallet belonging to your signed-in NexaWallet account.", "success");
        return currentSnapshot;

    } catch (error) {
        currentSnapshot = null;
        baselineSnapshot = null;
        latestEvidence = null;
        el("compare-current").disabled = true;
        el("download-evidence").disabled = true;
        el("account-name").textContent = "--";
        el("account-email").textContent = "--";
        el("wallet-balance").textContent = "--";
        el("wallet-meta").textContent = "--";
        showTransactions([], "NGN");
        setStatus(
            error.status === 401
                ? "Please sign in to NexaWallet first, then reopen this page."
                : error.message,
            "error"
        );
        throw error;
    } finally {
        el("refresh-all").disabled = false;
    }
}

function captureBaseline() {
    if (!currentSnapshot) return;

    baselineSnapshot = JSON.parse(JSON.stringify(currentSnapshot));
    el("baseline-summary").textContent =
        `Baseline captured at ${new Date(baselineSnapshot.captured_at).toLocaleString()}\n` +
        `Account: ${baselineSnapshot.full_name} (${baselineSnapshot.email})\n` +
        `Wallet: #${baselineSnapshot.wallet_id}\n` +
        `Starting balance: ${money(baselineSnapshot.balance, baselineSnapshot.currency)}\n` +
        `Existing transaction count: ${baselineSnapshot.transaction_count}`;

    el("compare-current").disabled = false;
    el("download-evidence").disabled = false;
    latestEvidence = null;
    el("comparison-result").textContent =
        "Baseline saved in this page. Run your Burp Suite test, then refresh and compare.";
    el("evidence").textContent = JSON.stringify({ baseline: baselineSnapshot }, null, 2);
}

function compareCurrent() {
    if (!baselineSnapshot || !currentSnapshot) return;

    if (baselineSnapshot.wallet_id !== currentSnapshot.wallet_id ||
        baselineSnapshot.user_id !== currentSnapshot.user_id) {
        el("comparison-result").textContent =
            "The signed-in account changed. Capture a new baseline before comparing.";
        return;
    }

    const baselineIds = new Set(
        baselineSnapshot.transactions.map(item => String(item.id))
    );
    const newTransactions = currentSnapshot.transactions.filter(
        item => !baselineIds.has(String(item.id))
    );
    const newWithdrawals = newTransactions.filter(
        item => item.transaction_type === "withdrawal" && item.status === "completed"
    );
    const totalWithdrawn = newWithdrawals.reduce(
        (sum, item) => sum + Number(item.amount), 0
    );
    const startingBalance = Number(baselineSnapshot.balance);
    const currentBalance = Number(currentSnapshot.balance);
    const ledgerExcess = Math.max(0, totalWithdrawn - startingBalance);

    latestEvidence = {
        experiment: "NexaWallet Burp Suite race-condition evidence snapshot",
        classification: "CWE-362",
        captured_at: new Date().toISOString(),
        account: {
            user_id: currentSnapshot.user_id,
            wallet_id: currentSnapshot.wallet_id,
            full_name: currentSnapshot.full_name,
            email: currentSnapshot.email
        },
        endpoint_under_test: "POST /api/wallet/withdraw",
        baseline: baselineSnapshot,
        current: currentSnapshot,
        new_transactions_since_baseline: newTransactions,
        newly_completed_withdrawal_count: newWithdrawals.length,
        newly_completed_withdrawal_total: totalWithdrawn.toFixed(2),
        starting_balance: startingBalance.toFixed(2),
        current_balance: currentBalance.toFixed(2),
        new_withdrawal_total_exceeds_starting_balance: totalWithdrawn > startingBalance,
        amount_by_which_new_withdrawals_exceed_starting_balance: ledgerExcess.toFixed(2),
        note: "This is a read-only comparison of real NexaWallet records. Confirm concurrent request timing and HTTP responses in Burp Suite before concluding that a race condition was reproduced."
    };

    const summary =
        `Baseline balance: ${money(startingBalance, currentSnapshot.currency)}\n` +
        `Current balance: ${money(currentBalance, currentSnapshot.currency)}\n` +
        `New transactions: ${newTransactions.length}\n` +
        `New completed withdrawals: ${newWithdrawals.length}\n` +
        `Total new completed withdrawals: ${money(totalWithdrawn, currentSnapshot.currency)}\n` +
        `New withdrawal total exceeds starting balance: ${totalWithdrawn > startingBalance ? "YES" : "NO"}\n\n` +
        "Use Burp request/response evidence to confirm that the withdrawals were sent concurrently.";

    el("comparison-result").textContent = summary;
    el("evidence").textContent = JSON.stringify(latestEvidence, null, 2);
    el("download-evidence").disabled = false;
}

function downloadEvidence() {
    if (!latestEvidence) {
        latestEvidence = {
            export_type: "read-only account snapshot",
            exported_at: new Date().toISOString(),
            baseline: baselineSnapshot,
            current: currentSnapshot
        };
    }

    const blob = new Blob(
        [JSON.stringify(latestEvidence, null, 2)],
        { type: "application/json" }
    );
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "nexawallet-burp-race-condition-evidence.json";
    link.click();
    URL.revokeObjectURL(url);
}

el("refresh-all").addEventListener("click", () => {
    refreshAccount().catch(() => {});
});
el("capture-baseline").addEventListener("click", captureBaseline);
el("compare-current").addEventListener("click", compareCurrent);
el("download-evidence").addEventListener("click", downloadEvidence);

refreshAccount().catch(() => {});
