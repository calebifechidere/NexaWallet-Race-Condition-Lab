# Burp Suite — NexaWallet double-spending demonstration

## Purpose

Use Burp Suite to trigger the race condition against the currently signed-in fictional NexaWallet account. The application does not generate parallel requests itself. `/lab` only reads account state and displays transaction evidence.

## Before starting

- Start NexaWallet with `APP_ENV=development`.
- Bind Uvicorn to `127.0.0.1`, not `0.0.0.0`.
- Use a fictional test account and simulated funds only.
- Sign in to that account through Burp's built-in browser so the captured request contains the correct session cookie.
- Record the account's starting balance and transaction history on `/lab` using **Capture baseline**.

## Capture a legitimate withdrawal request without executing it

1. Keep Burp Proxy **Intercept OFF** while signing in and opening the NexaWallet dashboard.
2. Open `/lab` and click **Capture baseline**. This records the current wallet balance and existing transaction IDs.
3. Return to the wallet dashboard. In Burp, turn **Proxy → Intercept ON**.
4. Submit one ordinary withdrawal from the dashboard. Choose an amount that the account can individually afford. Burp should pause the genuine request before the server receives it.
5. Confirm the paused request is `POST /api/wallet/withdraw`.
6. Right-click the paused request and choose **Send to Repeater**.
7. Return to Proxy Intercept and click **Drop** on the paused original request. Do not forward it; otherwise it will execute once before the concurrent test.
8. Turn **Intercept OFF** again.

The server obtains the account identity from the `wallet_session` cookie. Do not add `user_id` or `wallet_id` fields to the JSON body.

## Prepare two copies

1. In Repeater, duplicate the captured request so two request tabs contain the same request.
2. Confirm both requests contain the same current `wallet_session` cookie and the same JSON amount.
3. Group the two request tabs.
4. Confirm the baseline is still the expected starting balance before sending the group. Because the original paused browser request was dropped, it did not deduct funds. If you previously sent a withdrawal, restore the fictional balance through normal application actions and capture a fresh baseline.

## Submit concurrently

1. In the Repeater group, select **Send group in parallel**.
2. Wait for both responses.
3. Record the HTTP status, transaction ID/reference, `wallet_id`, `observed_balance`, `resulting_balance`, amount, and status from each response.
4. Do not interpret two successful responses alone as proof. Verify that two separate completed withdrawal records were committed to the same wallet.

## Verify in NexaWallet

1. Return to `/lab` and select **Refresh account**.
2. Select **Compare after Burp test**.
3. Confirm the same wallet ID is still shown.
4. Check that two new completed withdrawals appear in the transaction history.
5. Compare their combined amount with the captured starting balance and compare the current balance with the expected one-deduction balance.
6. Export the JSON snapshot and save screenshots of Burp and NexaWallet for the capstone report.

## Example

Starting balance: NGN 200,000. Two parallel requests each withdraw NGN 150,000.

A successful demonstration should show two completed transactions totalling NGN 300,000, both based on an observed starting balance of NGN 200,000. Because each stale write can store NGN 50,000, the displayed balance may reflect only one deduction. This is the lost-update/double-spend condition being studied.

## Troubleshooting

- **Only one request succeeds:** verify that the group was sent in parallel, not sequentially; both requests use the same current cookie; the amount is individually affordable; and both requests overlap during the configured two-second race window.
- **401 response:** the session cookie is missing or expired. Sign in again through Burp's browser and recapture the request.
- **400 insufficient funds:** restore the fictional account balance using the application's deposit feature, then capture a new baseline and request.
- **403 production-disabled response:** check that the local `.env` sets `APP_ENV=development` and restart the local server.
- **Dashboard does not update:** use `/lab` → **Refresh account**. It reads the same wallet and transaction tables as the dashboard.

Never run this deliberately vulnerable build against a real wallet, external service, or network-accessible deployment.

## Optional read-only PostgreSQL confirmation

Connect to the local database as your normal application database user and run read-only queries. Replace the email with the fictional account you signed in as.

```sql
SELECT u.id AS user_id, u.email, w.id AS wallet_id, w.balance, w.currency
FROM users AS u
JOIN wallets AS w ON w.user_id = u.id
WHERE u.email = 'your-test-user@example.test';
```

Use the returned wallet ID in the next query:

```sql
SELECT id, reference, transaction_type, amount, status, created_at
FROM transactions
WHERE wallet_id = 1
ORDER BY id DESC
LIMIT 20;
```

These queries only read the actual wallet and transaction records. Do not manually alter rows to create the demonstration result.
