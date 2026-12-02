
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from backend.database import get_db

from backend.models.user import User
from backend.models.wallet import Wallet
from backend.models.transaction import Transaction
from backend.models.transfer import Transfer
from backend.models.audit import AuditLog

from backend.security.authorization import require_admin


router = APIRouter(
    prefix="/api/admin",
    tags=["Administration"],
    dependencies=[Depends(require_admin)]
)


@router.get("/statistics")
def statistics(db: Session = Depends(get_db)):

    return {
        "total_users": db.scalar(
            select(func.count(User.id))
        ),
        "total_wallets": db.scalar(
            select(func.count(Wallet.id))
        ),
        "total_transactions": db.scalar(
            select(func.count(Transaction.id))
        ),
        "total_transfers": db.scalar(
            select(func.count(Transfer.id))
        ),
        "total_audit_events": db.scalar(
            select(func.count(AuditLog.id))
        )
    }


@router.get("/users")
def list_users(db: Session = Depends(get_db)):

    rows = db.execute(
        select(
            User.id,
            User.full_name,
            User.email,
            User.role,
            Wallet.balance
        )
        .join(Wallet, Wallet.user_id == User.id)
        .order_by(User.id)
        .limit(100)
    ).all()

    return [
        {
            "id": row.id,
            "full_name": row.full_name,
            "email": row.email,
            "role": row.role,
            "balance": str(row.balance)
        }
        for row in rows
    ]


@router.get("/audit-logs")
def audit_logs(db: Session = Depends(get_db)):

    logs = db.scalars(
        select(AuditLog)
        .order_by(AuditLog.id.desc())
        .limit(100)
    ).all()

    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "action": log.action,
            "status": log.status,
            "description": log.description,
            "created_at": log.created_at
        }
        for log in logs
    ]
