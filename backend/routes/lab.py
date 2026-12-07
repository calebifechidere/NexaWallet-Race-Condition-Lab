"""Read-only monitor for the authenticated user's real NexaWallet account.

This router does not create a laboratory wallet, copy balances, or initiate
withdrawals. Burp Suite is used externally to send concurrent requests to the
normal /api/wallet/withdraw endpoint. The monitor reads the same Wallet and
Transaction records displayed by the main application.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.transaction import Transaction
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.security.sessions import get_current_user


router = APIRouter(
    prefix="/api/lab",
    tags=["Race Condition Evidence Monitor"],
)


def _current_wallet(db: Session, user_id: int) -> Wallet:
    wallet = db.scalar(select(Wallet).where(Wallet.user_id == user_id))
    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail="No wallet is associated with the signed-in account.",
        )
    return wallet


@router.get("/me")
def current_account_snapshot(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return only the currently authenticated user's real wallet details."""
    wallet = _current_wallet(db, user.id)
    return {
        "account": {
            "user_id": user.id,
            "wallet_id": wallet.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "balance": str(wallet.balance),
            "currency": wallet.currency,
        },
        "withdrawal_endpoint": "POST /api/wallet/withdraw",
        "monitor_only": True,
    }


@router.get("/me/transactions")
def current_account_transactions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the signed-in user's actual NexaWallet transaction history."""
    wallet = _current_wallet(db, user.id)
    rows = db.scalars(
        select(Transaction)
        .where(Transaction.wallet_id == wallet.id)
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .limit(250)
    ).all()

    return {
        "wallet_id": wallet.id,
        "balance": str(wallet.balance),
        "currency": wallet.currency,
        "count": len(rows),
        "transactions": [
            {
                "id": row.id,
                "reference": row.reference,
                "transaction_type": row.transaction_type,
                "amount": str(row.amount),
                "status": row.status,
                "created_at": row.created_at,
            }
            for row in rows
        ],
    }
