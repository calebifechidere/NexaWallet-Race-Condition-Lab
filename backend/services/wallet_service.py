"""Wallet operations for the NexaWallet academic capstone.

The withdrawal path is intentionally vulnerable for the local race-condition
capstone. Do not deploy this application or expose it to an untrusted network.
The technical report should discuss the remediation; the application itself
contains no protected demonstration mode.
"""

from decimal import Decimal
from time import sleep

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.wallet import Wallet
from backend.models.transaction import Transaction
from backend.services.audit_service import record_audit


# Deliberate timing window: concurrent requests can both read the same wallet
# balance before either request writes its stale calculated result.
RACE_WINDOW_SECONDS = 2.0


def get_user_wallet(
    db: Session,
    user_id: int,
    lock: bool = False,
) -> Wallet:
    statement = select(Wallet).where(Wallet.user_id == user_id)

    if lock:
        statement = statement.with_for_update()

    wallet = db.scalar(statement)

    if wallet is None:
        raise HTTPException(status_code=404, detail="Wallet not found")

    return wallet


def _validate_amount(amount: Decimal) -> None:
    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid transaction amount",
        )


def process_transaction(
    db: Session,
    user_id: int,
    amount: Decimal,
    transaction_type: str,
) -> Transaction:
    """Process non-withdrawal wallet operations with the existing lock.

    Withdrawals are routed through ``process_vulnerable_withdrawal`` so the
    normal authenticated withdrawal endpoint is the capstone demonstration.
    Deposits retain their existing serialized update behaviour.
    """
    _validate_amount(amount)

    if transaction_type == "withdrawal":
        raise ValueError(
            "Withdrawals must use process_vulnerable_withdrawal()."
        )

    if transaction_type != "deposit":
        raise HTTPException(
            status_code=400,
            detail="Invalid transaction type",
        )

    try:
        wallet = get_user_wallet(db, user_id, lock=True)
        wallet.balance += amount

        transaction = Transaction(
            wallet_id=wallet.id,
            transaction_type="deposit",
            amount=amount,
            status="completed",
        )
        db.add(transaction)

        record_audit(
            db=db,
            user_id=user_id,
            action="deposit",
            status="success",
            description=f"Simulated transaction: NGN {amount}",
        )

        db.commit()
        db.refresh(transaction)
        return transaction

    except Exception:
        db.rollback()
        raise


def process_vulnerable_withdrawal(
    db: Session,
    user_id: int,
    amount: Decimal,
) -> tuple[Transaction, Decimal, Decimal]:
    """Intentionally vulnerable withdrawal against the signed-in user's wallet.

    The balance read and validation are deliberately not protected by a row
    lock. The stale observed balance is used after the race window. Concurrent
    requests can therefore both commit completed transaction rows while their
    wallet updates overwrite one another (a lost-update/double-spend condition).

    This is solely for the fictional, locally hosted academic capstone. The
    function refuses to run when APP_ENV is explicitly set to production.
    """
    _validate_amount(amount)

    if settings.APP_ENV.strip().lower() not in {"development", "test", "academic-lab"}:
        raise HTTPException(
            status_code=403,
            detail="The intentionally vulnerable capstone withdrawal is disabled in production.",
        )

    try:
        # IMPORTANT: no SELECT FOR UPDATE here. The two Burp Repeater requests
        # must be able to observe the same pre-withdrawal balance.
        wallet = get_user_wallet(db, user_id, lock=False)
        observed_balance = wallet.balance

        if observed_balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient funds",
            )

        # Deliberate race window for the local demonstration. Keep the Uvicorn
        # server on 127.0.0.1 and use only fictional test-account funds.
        sleep(RACE_WINDOW_SECONDS)

        # Deliberately apply the result calculated from the earlier read.
        wallet.balance = observed_balance - amount

        transaction = Transaction(
            wallet_id=wallet.id,
            transaction_type="withdrawal",
            amount=amount,
            status="completed",
        )
        db.add(transaction)

        record_audit(
            db=db,
            user_id=user_id,
            action="withdrawal",
            status="success",
            description=(
                "Intentionally vulnerable academic withdrawal: "
                f"NGN {amount}; observed balance NGN {observed_balance}"
            ),
        )

        db.commit()
        db.refresh(transaction)
        db.refresh(wallet)

        return transaction, observed_balance, wallet.balance

    except Exception:
        db.rollback()
        raise
