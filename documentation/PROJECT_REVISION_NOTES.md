# NexaWallet revision notes

## Objective

Use Burp Suite to demonstrate double spending through concurrent requests against the actual wallet belonging to the currently authenticated fictional NexaWallet user. Do not add an in-app protected mode or browser-triggered simulation.

## Changes made

- Replaced the normal withdrawal service's locked balance update with a deliberately vulnerable read/check/wait/stale-write path for the local academic environment.
- The normal `POST /api/wallet/withdraw` endpoint now creates actual `Transaction` records against the authenticated user's `Wallet`.
- The response now exposes the wallet ID, observed balance, and resulting balance to aid evidence interpretation.
- Kept deposits on their existing locked path and left transfer behaviour unchanged.
- Replaced the old `/api/lab` account selector, balance-copy, and simulation endpoints with read-only current-user wallet and transaction views.
- Replaced the old `/lab` page with a read-only monitor that captures a baseline, refreshes actual records, compares transactions added since baseline, and exports JSON evidence.
- Removed the generic shared-counter simulation and its protected-counter tests.
- Added Burp Suite instructions and technical-report notes.
- Kept the historical `lab_wallets` and `lab_transactions` models/migrations in place to avoid destructive database changes. The revised application routes and services no longer use them.

## Automated verification performed in the build environment

- Python compilation: passed.
- JavaScript syntax checks for `frontend/js/app.js` and `frontend/js/lab.js`: passed.
- Pytest: 5 passed.
- The concurrency service test uses two synchronized threads and a fake committed-wallet store to verify that both requests can observe the same starting balance and commit two completed withdrawal records while the stale writes leave only one deduction.
- API tests use SQLite and verify that the normal withdrawal route updates the actual Wallet and Transaction ORM tables, and that the monitor is scoped to the currently authenticated user.

## Not yet verified

- Live PostgreSQL concurrency against the user's local database.
- Burp Suite Repeater parallel-group execution against the running app.
- End-to-end browser display after actual Burp requests.

Those checks must be completed on the user's Parrot OS machine. The build environment did not have the PostgreSQL client/server or `psycopg` driver available, so no claim is made that the live PostgreSQL/Burp test has passed.

## Operational warning

This intentionally vulnerable application is for a fictional local academic lab only. Keep Uvicorn bound to `127.0.0.1`, use simulated funds, and do not deploy or expose it to an untrusted network. The vulnerable withdrawal runs only when `APP_ENV` is `development`, `test`, or `academic-lab`.
