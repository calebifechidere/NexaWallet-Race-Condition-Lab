
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.wallet import Wallet
from backend.models.transfer import Transfer
from backend.models.transaction import Transaction
from backend.services.audit_service import record_audit

def transfer_funds(
    db: Session,
    sender_id: int,
    recipient_email: str,
    amount: Decimal
) -> Transfer:

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid amount"
        )

    try:
        recipient = db.scalar(
            select(User).where(
                User.email == recipient_email.lower()
            )
        )

        if recipient is None:
            raise HTTPException(
                status_code=404,
                detail="Recipient not found"
            )

        if recipient.id == sender_id:
            raise HTTPException(
                status_code=400,
                detail="Cannot transfer to yourself"
            )

        wallets = db.scalars(
            select(Wallet)
            .where(
                Wallet.user_id.in_(
                    [sender_id, recipient.id]
                )
            )
            .order_by(Wallet.id)
            .with_for_update()
        ).all()

        wallet_map = {
            wallet.user_id: wallet
            for wallet in wallets
        }

        sender_wallet = wallet_map.get(sender_id)

        receiver_wallet = wallet_map.get(
            recipient.id
        )

        if not sender_wallet or not receiver_wallet:
            raise HTTPException(
                status_code=404,
                detail="Wallet not found"
            )

        if sender_wallet.currency != receiver_wallet.currency:
            raise HTTPException(
                status_code=400,
                detail="Currency mismatch"
            )

        if sender_wallet.balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient funds"
            )

        sender_wallet.balance -= amount
        receiver_wallet.balance += amount

        transfer = Transfer(
            sender_wallet_id=sender_wallet.id,
            receiver_wallet_id=receiver_wallet.id,
            amount=amount,
            status="completed"
        )

        debit = Transaction(
            wallet_id=sender_wallet.id,
            transaction_type="transfer_out",
            amount=amount,
            status="completed"
        )

        credit = Transaction(
            wallet_id=receiver_wallet.id,
            transaction_type="transfer_in",
            amount=amount,
            status="completed"
        )

        db.add_all([
            transfer,
            debit,
            credit
        ])
        
        
        record_audit(
            db=db,
            user_id=sender_id,
            action="transfer",
            status="success",
            description=f"Simulated wallet transfer: NGN {amount}"
        )
        
        db.commit()
        db.refresh(transfer)

        return transfer

    except Exception:
        db.rollback()
        raise
