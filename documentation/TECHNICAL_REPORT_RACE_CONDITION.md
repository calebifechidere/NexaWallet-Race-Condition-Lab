# TECH QUEST STEM ACADEMY

## TECHNICAL SECURITY ASSESSMENT REPORT

### NexaWallet: Race Condition and Double-Spending Vulnerability

**Student:** Godwin Caleb Ifechidere
**Tutor:** Mr. Noso
**Academy:** Tech Quest STEM Academy
**Project:** Design, Development and Security Assessment of a Digital Wallet Application with a Deliberately Engineered Race Condition Vulnerability
**Report date:** 8 December 2026
**Environment:** Academic localhost laboratory; simulated funds only

------------------------------------------------------------------------

## Abstract

This report documents a race-condition assessment of NexaWallet, a fictional digital wallet application developed for an academic cybersecurity capstone. The assessment focuses on the authenticated withdrawal process and demonstrates how concurrent requests can produce a double-spending condition and inconsistent wallet records.

The demonstration targeted the application’s normal authenticated endpoint, `POST /api/wallet/withdraw`, using the signed-in test account. Burp Suite was used to capture the legitimate withdrawal request and submit two copies concurrently through Repeater. The recorded starting balance was ₦4,000.00, and each withdrawal request was for ₦3,000.00. The transaction history recorded two completed withdrawals, while the displayed wallet balance ended at ₦1,000.00. This is consistent with both requests relying on the same previously observed balance while the wallet row reflected only one deduction.

The report describes the vulnerability, test method, observed results, security implications and recommended remediation. All activity was performed against the fictional, locally hosted NexaWallet application using simulated funds. No real financial service or third-party target was involved.

## 1. Introduction and Aim

Digital wallet applications must preserve balance integrity while processing deposits, withdrawals and transfers. A withdrawal requires the application to verify that sufficient funds are available and to ensure that this verification remains valid until the debit is committed.

A race condition can occur when concurrent operations access and modify the same shared resource without adequate synchronization. If two withdrawal requests read the same balance before either updates it, both may independently pass the funds check. If each then writes a result calculated from that earlier balance, the application can record more withdrawals than the wallet balance reflects.

**Aim:** To demonstrate and analyse a race-condition vulnerability in NexaWallet’s authenticated withdrawal process, showing how concurrent withdrawals can cause double spending and inconsistent wallet records.

The objectives were to capture the normal withdrawal request, submit two copies concurrently using Burp Suite, compare the account balance before and after execution, inspect the transaction history, explain the root cause and document remediation recommendations.

## 2. Scope, Authorisation and Safety

The assessment was limited to the fictional NexaWallet application built for this academic project. It used the researcher’s own signed-in test account and simulated funds.

The application was run locally, bound to the loopback interface (`127.0.0.1`). No real bank account, payment processor, external wallet, cryptocurrency network or third-party application was involved. The results must not be interpreted as a finding against a real financial institution or production service.

Before publication, screenshots must have session cookies, authentication tokens and unnecessary personal account identifiers redacted. No session-cookie value is reproduced in this report.

## 3. System Under Assessment

| Component             | Technology                    |
|:----------------------|:------------------------------|
| Backend               | Python, FastAPI               |
| Database access       | SQLAlchemy                    |
| Database              | PostgreSQL                    |
| Migrations            | Alembic                       |
| Frontend              | HTML, CSS, vanilla JavaScript |
| Request interception  | Burp Suite                    |
| Operating environment | Parrot OS                     |
| Automated testing     | pytest                        |

The relevant authenticated endpoint was:

``` http
POST /api/wallet/withdraw
```

The route obtains the current user through the application’s session-based authentication dependency and selects the wallet using that authenticated user’s identity. The request does not require a user-supplied wallet identifier to select another user’s wallet.

The route delegates withdrawal processing to `process_vulnerable_withdrawal()` in `backend/services/wallet_service.py`. The assessment documented here used the normal authenticated application wallet and its transaction records, not a separate balance simulator.

## 4. Vulnerability Classification

### 4.1 CWE-362: Concurrent Execution with Improper Synchronization

The primary classification is **CWE-362 – Concurrent Execution using Shared Resource with Improper Synchronization**. This weakness occurs when concurrent code sequences access a shared resource and a timing window allows one operation to interfere with another because access is not adequately synchronized.

### 4.2 Related TOCTOU pattern

The withdrawal logic also exhibits a time-of-check to time-of-use (TOCTOU) pattern, associated with **CWE-367**. The application checks whether the balance is sufficient, but the value used for that check may no longer represent the current balance when the withdrawal result is written.

The issue is not simply the absence of a balance check. It is that the read, validation and update are not protected as one indivisible operation.

## 5. Vulnerable Implementation Analysis

The vulnerable withdrawal service follows a read–validate–write sequence:

1.  It retrieves the wallet belonging to the authenticated user without requesting a row-level lock for this withdrawal path.
2.  It reads the wallet balance into an observed-balance value.
3.  It checks whether the observed balance is sufficient for the requested amount.
4.  A deliberate laboratory timing window allows concurrent requests to progress before either completes its update.
5.  The service calculates the new balance using the previously observed value.
6.  It creates a completed withdrawal transaction and commits the changes.

The relevant function is:

``` python
process_vulnerable_withdrawal(db, user_id, amount)
```

The route in `backend/routes/wallet.py` calls this function for `POST /api/wallet/withdraw`.

### Why the sequence is vulnerable

If two requests begin while the balance is ₦4,000.00, both can read ₦4,000.00 before either writes. Each request can independently pass a ₦3,000.00 funds check and calculate:

``` text
₦4,000.00 − ₦3,000.00 = ₦1,000.00
```

If both commit completed transaction records while writing a result derived from the same earlier value, the transaction history can contain two withdrawals even though the wallet row reflects only one deduction. This is a lost-update condition.

The deliberate timing window is part of the academic laboratory implementation. It makes the concurrency condition easier to observe; it is not a measurement of normal production latency.

## 6. Burp Suite Testing Methodology

Burp Suite was used to inspect the normal withdrawal request and compare the result of concurrent handling.

The evidence sequence records these stages:

1.  Sign in to the NexaWallet test account and record its initial balance.
2.  Capture the legitimate `POST /api/wallet/withdraw` request in Burp Proxy.
3.  Send the request to Burp Suite Repeater.
4.  Prepare two copies of the same authenticated request.
5.  Submit the two requests concurrently using Repeater’s parallel request-group capability.
6.  Inspect the captured HTTP response.
7.  Refresh the NexaWallet account view and record the resulting balance.
8.  Inspect transaction history to confirm the number, amount and status of the recorded withdrawals.

Both requests were associated with the same signed-in test account. Authentication material is omitted from this report and must remain redacted in published screenshots.

## 7. Demonstration Results

### 7.1 Observed values

| Measurement                    |             Observed result |
|:-------------------------------|----------------------------:|
| Signed-in account              | Test Student (test account) |
| Initial wallet balance         |                   ₦4,000.00 |
| Withdrawal request A           |                   ₦3,000.00 |
| Withdrawal request B           |                   ₦3,000.00 |
| Total recorded withdrawals     |                   ₦6,000.00 |
| Completed withdrawal records   |                           2 |
| Final displayed wallet balance |                   ₦1,000.00 |
| Captured withdrawal response   |            HTTP 201 Created |

The captured response displayed an observed balance of ₦4,000.00, a withdrawal amount of ₦3,000.00 and a resulting balance of ₦1,000.00. The transaction-history screenshot showed two completed withdrawals of ₦3,000.00, with the same displayed recorded timestamp.

### 7.2 Interpretation

The application recorded total withdrawals of ₦6,000.00 against a starting balance of ₦4,000.00. The accepted withdrawal amount therefore exceeded the starting funds by ₦2,000.00.

The final wallet balance nevertheless remained at ₦1,000.00, the result of one ₦3,000.00 deduction from the original balance. The transaction history reflects two completed withdrawals, while the wallet balance reflects only one deduction. This inconsistency is consistent with both requests using the same stale balance value and overwriting the wallet with the same calculated result.

The final balance alone would not reveal the full issue. The transaction history is essential because it demonstrates that two withdrawals were recorded.

### 7.3 Expected versus observed outcome

| Item                            | Correct sequential behaviour | Observed concurrent behaviour |
|:--------------------------------|:-----------------------------|:------------------------------|
| First ₦3,000 withdrawal         | Completed                    | Completed record              |
| Second ₦3,000 withdrawal        | Rejected: insufficient funds | Completed record              |
| Completed withdrawals           | 1                            | 2                             |
| Final displayed balance         | ₦1,000.00                    | ₦1,000.00                     |
| Transaction/balance consistency | Consistent                   | Inconsistent                  |

## 8. Screenshot Evidence Register

The seven source screenshots have been sanitized to conceal session-cookie values and are included in this report. Their repository location is:

``` text
documentation/assets/race-condition/
```

Use these filenames and captions:

| Figure | Filename                                | Caption                                                                                           |
|:-------|:----------------------------------------|:--------------------------------------------------------------------------------------------------|
| 1      | `figure-01-baseline-account.png`        | Initial NexaWallet account state showing the signed-in test account and ₦4,000.00 balance.        |
| 2      | `figure-02-burp-interception.png`       | Burp Proxy interception of the authenticated `POST /api/wallet/withdraw` request.                 |
| 3      | `figure-03-repeater-parallel-setup.png` | Two copies of the withdrawal request prepared in Burp Suite Repeater for parallel submission.     |
| 4      | `figure-04-pre-execution-dashboard.png` | NexaWallet dashboard immediately before the concurrent withdrawal demonstration.                  |
| 5      | `figure-05-withdrawal-response.png`     | Captured HTTP 201 response showing the observed balance, withdrawal amount and resulting balance. |
| 6      | `figure-06-post-execution-balance.png`  | Post-execution evidence monitor showing the ₦1,000.00 wallet balance.                                 |
| 7      | `figure-07-transaction-history.png`     | Transaction history showing two completed withdrawals of ₦3,000.00.                               |

The seven figures below are embedded using relative Markdown image paths. They are supplied as redacted copies. The originals must not be committed to GitHub.

### 8.1 Figure panels

The following seven figures are included as primary demonstration evidence:

**Figure 1. Initial NexaWallet account state showing the signed-in test account and ₦4,000.00 balance.**

![Screenshot 1](assets/race-condition/figure-01-baseline-account.png)

**Figure 2. Burp Proxy interception of the authenticated POST /api/wallet/withdraw request.**

![Screenshot 2](assets/race-condition/figure-02-burp-interception.png)

**Figure 3. Two copies of the withdrawal request prepared in Burp Suite Repeater for parallel submission.**

![Screenshot 3](assets/race-condition/figure-03-repeater-parallel-setup.png)

**Figure 4. NexaWallet dashboard immediately before the concurrent withdrawal demonstration.**

![Screenshot 4](assets/race-condition/figure-04-pre-execution-dashboard.png)

**Figure 5. Captured HTTP 201 response showing the observed balance, withdrawal amount and resulting balance.**

![Screenshot 5](assets/race-condition/figure-05-withdrawal-response.png)

**Figure 6. Post-execution evidence monitor showing the ₦1,000.00 wallet balance.**

![Screenshot 6](assets/race-condition/figure-06-post-execution-balance.png)

**Figure 7. Transaction history showing two completed withdrawals of ₦3,000.00.**

![Screenshot 7](assets/race-condition/figure-07-transaction-history.png)

## 9. Automated Test Verification

The complete automated test suite was run after the project changes were restored and before the development branch was pushed to GitHub.

``` text
8 passed, 1 warning in 1.13s
```

The warning concerned the deprecated integration between Starlette’s TestClient and `httpx`; it did not cause a test failure.

The service-level race-condition regression test uses concurrent execution and a thread barrier to verify that two requests can proceed using the same observed balance. The test file documents PostgreSQL/Burp verification as a separate end-to-end activity. Therefore, the automated tests and the Burp Suite demonstration are reported as distinct forms of verification. The automated test result is not presented as proof that the screenshots were generated by the test suite.

## 10. Security Impact

In a real financial application, a comparable weakness could undermine wallet-balance integrity and transaction records. Possible consequences include: - Acceptance of withdrawals that should have been rejected. - Disagreement between wallet balances and transaction ledgers. - Incorrect available-balance calculations. - Financial reconciliation errors. - Repeated exploitation of the same concurrency window. - Loss of confidence in account statements and transaction records.

NexaWallet uses simulated funds only. These points describe the security significance of the weakness and are not claims of real financial loss.

## 11. Recommended Remediation

NexaWallet is intentionally retained as a vulnerable academic demonstration. The following are recommendations for this technical report, not a separate protected or synchronized application mode.

### 11.1 Lock the wallet row before reading and validating

Use a database transaction and an appropriate row-level lock before reading the balance. PostgreSQL’s `SELECT ... FOR UPDATE` locks selected rows against conflicting updates until the transaction ends. A competing withdrawal must then wait and evaluate the updated balance.

### 11.2 Make the balance check and debit atomic

The balance check and debit should occur as one atomic database operation or within one correctly managed transaction. The application must verify that sufficient funds remain at the point the debit is applied.

### 11.3 Commit related records together

The wallet update, withdrawal transaction record and audit record should be committed in one database transaction. If any part fails, the operation should roll back.

### 11.4 Apply idempotency controls

Use a unique idempotency key for each logical withdrawal so that repeated delivery of the same logical request does not create duplicate withdrawals. Idempotency complements concurrency control; it does not replace it.

### 11.5 Test concurrency and reconcile records

Use independent database sessions and the actual PostgreSQL concurrency behaviour to test simultaneous withdrawals. Reconcile wallet balances against transaction records so that inconsistencies can be detected.

## 12. Limitations

1.  The demonstration was performed in a locally hosted academic application, not a production financial service.
2.  All accounts, balances and transactions were simulated.
3.  The report documents one successful scenario with a ₦4,000.00 starting balance and two ₦3,000.00 requests.
4.  The deliberate timing window improves reproducibility in the laboratory and is not evidence of a particular production timing condition.
5.  The automated test suite and Burp Suite demonstration are distinct verification activities.
6.  The screenshots are redacted copies; no assertion is made about events beyond what the captured application state and responses show.

## 13. Conclusion

The NexaWallet assessment successfully demonstrated a double-spending condition in the application’s authenticated withdrawal process. Two concurrent withdrawal requests, each for ₦3,000.00, were submitted against a wallet with an initial balance of ₦4,000.00. The transaction history recorded both withdrawals as completed, while the final displayed wallet balance was ₦1,000.00.

The observed result is consistent with a lost-update race condition caused by reading and validating a shared wallet balance without adequate synchronization before writing the calculated balance. It demonstrates why balance validation, wallet updates and transaction recording must be treated as one concurrency-safe operation.

The project provides an academic demonstration using a fictional local application, Burp Suite, automated tests and persistent wallet records. Remediation is discussed in this report; the application remains focused on demonstrating the intentionally vulnerable race condition.

## References

1.  MITRE. (n.d.). *CWE-362: Concurrent execution using shared resource with improper synchronization*. https://cwe.mitre.org/data/definitions/362.html
2.  MITRE. (n.d.). *CWE-367: Time-of-check time-of-use (TOCTOU) race condition*. https://cwe.mitre.org/data/definitions/367.html
3.  PostgreSQL Global Development Group. (n.d.). *Explicit locking*. PostgreSQL documentation. https://www.postgresql.org/docs/current/explicit-locking.html
4.  PostgreSQL Global Development Group. (n.d.). *SELECT: The locking clause*. PostgreSQL documentation. https://www.postgresql.org/docs/current/sql-select.html

------------------------------------------------------------------------
