
from fastapi import APIRouter, Depends
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import User
from backend.models.transaction import Transaction

from backend.security.sessions import get_current_user

from backend.schemas.wallet import (
    WalletResponse,
    TransactionRequest,
    TransactionResponse
)

from backend.services.wallet_service import (
    get_user_wallet,
    process_transaction
)


router = APIRouter(
    prefix="/api/wallet",
    tags=["Wallet"]
)


@router.get(
    "/balance",
    response_model=WalletResponse
)
def wallet_balance(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return get_user_wallet(db, user.id)


@router.post(
    "/deposit",
    response_model=TransactionResponse,
    status_code=201
)
def deposit(
    data: TransactionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return process_transaction(
        db,
        user.id,
        data.amount,
        "deposit"
    )


@router.post(
    "/withdraw",
    response_model=TransactionResponse,
    status_code=201
)
def withdraw(
    data: TransactionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return process_transaction(
        db,
        user.id,
        data.amount,
        "withdrawal"
    )


@router.get(
    "/transactions",
    response_model=list[TransactionResponse]
)
def transaction_history(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    wallet = get_user_wallet(db, user.id)

    statement = (
        select(Transaction)
        .where(Transaction.wallet_id == wallet.id)
        .order_by(Transaction.created_at.desc())
    )

    return db.scalars(statement).all()

