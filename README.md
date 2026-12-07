# NexaWallet — Double-Spending Race-Condition Capstone

NexaWallet is a fictional, locally hosted academic wallet application. It uses simulated NGN balances and is not connected to a bank, payment provider, or real financial account.

## Sole application objective

The application is intentionally configured to demonstrate a double-spending race condition through concurrent withdrawals against the **currently authenticated user's actual NexaWallet account**.

- The normal endpoint under test is `POST /api/wallet/withdraw`.
- The endpoint identifies the account from the authenticated `wallet_session` cookie. The client does not submit a user ID or wallet ID.
- The withdrawal updates the actual `wallets` table and records the debit in the actual `transactions` table.
- Burp Suite is used to capture one legitimate withdrawal request, duplicate it, and submit the copies concurrently.
- `/lab` is a read-only evidence monitor. It does not create a second wallet, copy a balance, or generate withdrawal requests.
- There is no protected/synchronized mode or in-application prevention demonstration. Prevention and remediation are discussed in the technical report only.

**Safety boundary:** This deliberately vulnerable build is for the fictional local application only. Do not deploy it, expose it to a LAN/public interface, connect it to real payment services, or use real funds. The withdrawal endpoint runs only when `APP_ENV` is `development`, `test`, or `academic-lab`. Start Uvicorn bound to `127.0.0.1`.

## Architecture changes in this revision

1. The normal authenticated withdrawal route now calls `process_vulnerable_withdrawal()`.
2. The deliberate race window is placed between the unlocked balance read/check and the stale balance write.
3. Each accepted withdrawal writes a normal `Transaction` row and audit event.
4. The response includes `wallet_id`, `observed_balance`, and `resulting_balance` to make the request evidence easier to interpret.
5. Deposits and transfers retain their existing implementation. The race demonstration is focused on withdrawals.
6. `/api/lab/me` and `/api/lab/me/transactions` expose read-only details for the current signed-in user only.
7. The `/lab` page is a read-only monitor with baseline capture, after-test comparison, transaction history, and JSON evidence export. It never sends a withdrawal.
8. The old `lab_wallets` and `lab_transactions` schema/migration files are retained to avoid destructive changes to an existing database, but the revised application no longer reads or writes those tables.

## Setup

1. Activate your existing virtual environment.
2. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Preserve your existing `.env`. For a fresh setup only, copy the example:

   ```bash
   cp .env.example .env
   ```

4. Set your local PostgreSQL database credentials and a long random `SECRET_KEY` in `.env`. Ensure:

   ```env
   APP_ENV=development
   DB_HOST=127.0.0.1
   DB_PORT=5432
   ```

5. Apply the existing migrations:

   ```bash
   alembic upgrade head
   ```

6. Create an administrator if one does not already exist:

   ```bash
   python scripts/create_admin.py
   ```

7. Start the app on loopback only, with one Uvicorn process:

   ```bash
   uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 1
   ```

8. Open `http://127.0.0.1:8000/`, register or sign in to a fictional test account, and use only simulated funds.

## Burp Suite demonstration — normal wallet endpoint

The application does not simulate concurrency in the browser. Burp Suite generates the concurrent requests.

1. Sign in to NexaWallet using the fictional test account you want to demonstrate.
2. Ensure the account has a known simulated balance. You can use the existing deposit form to fund the fictional account. For a clear example, use a starting balance of `200000.00` NGN.
3. Open `/lab` and click **Capture baseline**. This is a read-only snapshot of the current user's real wallet and transaction IDs.
4. Open Burp Suite's built-in browser, or configure your browser to use Burp's local proxy listener. Sign in to NexaWallet through that browser.
5. Turn **Proxy → Intercept** ON. Submit one ordinary withdrawal through the dashboard using an amount that is individually affordable. For the example balance above, use `150000.00` NGN. Burp should pause the genuine `POST /api/wallet/withdraw` request before it reaches the server.
6. Send the paused request to Repeater, then return to Proxy Intercept and **Drop** the original paused request. Do not forward it; otherwise it would execute once before the concurrent test.
7. Turn Intercept OFF. In Repeater, duplicate the captured request so there are two tabs containing the same authenticated request and same amount. Confirm both use the same `wallet_session` cookie.
8. Put the two request tabs in a Repeater group and use **Send group in parallel**. Do not send them sequentially.
9. Inspect both responses. The response fields include `wallet_id`, `observed_balance`, `resulting_balance`, `amount`, and `status`.
10. Return to `/lab`, click **Refresh account**, then **Compare after Burp test**. The page reads the same `wallets` and `transactions` records used by the normal dashboard.
11. Capture screenshots of the two Burp responses, the updated dashboard balance, and the two new completed withdrawal rows in transaction history. Export the JSON comparison if useful for the report.

### Example expected evidence pattern

For a fictional wallet with `200000.00` NGN and two concurrent withdrawals of `150000.00` NGN:

- Both requests should return HTTP `201` and `status: completed` if they overlap inside the deliberate race window.
- Both responses should show the same `observed_balance` (`200000.00`).
- Two distinct completed withdrawal transactions should appear in the normal account history, totalling `300000.00`.
- The stale writes can leave the wallet balance at `50000.00`, reflecting one deduction even though two withdrawal records were accepted.

That combination demonstrates the lost-update/double-spend condition: the accepted withdrawal ledger total exceeds the starting balance while the account balance reflects only one stale deduction. The exact outcome must be confirmed from your own Burp responses and PostgreSQL records; it is not guaranteed if the requests do not overlap.

## Important testing notes

- Use the same logged-in user and same session cookie for both requests.
- Use a test account with fictional funds only.
- Both withdrawal amounts must be individually less than or equal to the starting balance, while their combined amount is greater than it.
- Send the requests in parallel. Sequential requests should normally cause the second request to see the reduced balance and fail.
- The deliberate race window is `RACE_WINDOW_SECONDS` in `backend/services/wallet_service.py` (default 2 seconds).
- If only one request succeeds, check that Repeater used **Send group in parallel**, both tabs carried the same current session cookie, and both requests reached the endpoint at overlapping times.
- Use a fresh fictional test account or restore the balance through the application's simulated deposit feature before another experiment. Do not manually edit transaction history to manufacture evidence.

## Technical report

The technical report should explain the race window, concurrent balance reads, stale writes, duplicate completed withdrawal records, the discrepancy between the transaction ledger and displayed balance, impact, and remediation. Do not add an in-app protected mode or prevention experiment; remediation belongs in the report.

## Verification

Run the automated tests:

```bash
pytest -q
```

The service-level concurrency test uses a barrier to verify that two requests can read the same balance before either stale write commits. The API tests verify that the normal withdrawal endpoint and evidence monitor use the authenticated user's actual wallet and transaction tables. End-to-end concurrency must still be verified locally with PostgreSQL and Burp Suite.
