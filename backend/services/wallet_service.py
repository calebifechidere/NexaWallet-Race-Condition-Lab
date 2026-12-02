

from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.wallet import Wallet
from backend.models.transaction import Transaction
from backend.services.audit_service import record_audit


def get_user_wallet(
    db: Session,
    user_id: int,
    lock: bool = False
) -> Wallet:

    statement = select(Wallet).where(
        Wallet.user_id == user_id
    )

    if lock:
        statement = statement.with_for_update()

    wallet = db.scalar(statement)

    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail="Wallet not found"
        )

    return wallet


def process_transaction(
    db: Session,
    user_id: int,
    amount: Decimal,
    transaction_type: str
) -> Transaction:

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid transaction amount"
        )

    try:

        wallet = get_user_wallet(
            db,
            user_id,
            lock=True
        )

        if transaction_type == "deposit":
            wallet.balance += amount

        elif transaction_type == "withdrawal":

            if wallet.balance < amount:
                raise HTTPException(
                    status_code=400,
                    detail="Insufficient funds"
                )

            wallet.balance -= amount

        else:
            raise HTTPException(
                status_code=400,
                detail="Invalid transaction type"
            )

        transaction = Transaction(
            wallet_id=wallet.id,
            transaction_type=transaction_type,
            amount=amount,
            status="completed"
        )

        db.add(transaction)

        record_audit(
            db=db,
            user_id=user_id,
            action=transaction_type,
            status="success",
            description=f"Simulated transaction: NGN {amount}"
        )

        db.commit()
        db.refresh(transaction)

        return transaction

    except Exception:
        db.rollback()
        raise
