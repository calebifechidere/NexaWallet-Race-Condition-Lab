# Technical report notes — NexaWallet double-spending race condition

## Vulnerability summary

NexaWallet's normal authenticated withdrawal endpoint is intentionally vulnerable for the local academic capstone. The endpoint derives the wallet from the authenticated user session, reads the current balance without acquiring a row lock, checks whether the amount is affordable, waits in a deliberate race window, then writes a new balance calculated from the earlier read. Concurrent requests can therefore both pass validation against the same observed balance.

## Observable impact

Two completed withdrawal transactions can be committed for one wallet even though their combined value exceeds the balance observed by each request. Since each request writes a stale calculated balance, the final wallet balance can reflect only one deduction. This creates an inconsistency between the transaction ledger and the displayed wallet balance and demonstrates double spending/lost update.

## Evidence to include

- Starting balance and transaction count captured before the test.
- Two Burp Repeater requests sent in parallel, showing the same authenticated session and same wallet endpoint.
- Both HTTP responses, including status, transaction ID/reference, wallet ID, observed balance, and resulting balance.
- The normal NexaWallet transaction history showing both completed withdrawals.
- The post-test wallet balance and comparison with the starting balance.
- PostgreSQL query output confirming the actual wallet row and both actual transaction rows.

## Root cause

The withdrawal operation performs a read-check-write sequence without serializing concurrent updates or using a single atomic conditional debit. Each request can validate against a stale copy of the same balance. The later writes overwrite one another while both transaction records are committed.

## Remediation discussion — report only

The technical report should discuss atomic conditional updates or row-level locking inside a transaction, consistent transaction-ledger updates, appropriate isolation/concurrency controls, idempotency where applicable, and concurrency regression testing. Do not implement an in-app protected mode or prevention demonstration; this project build is intentionally focused on demonstrating the vulnerable behaviour.

## Scope statement

This is a fictional, locally hosted educational wallet with simulated funds. The deliberately vulnerable code must not be deployed, exposed to an untrusted network, connected to payment services, or used with real financial accounts.
