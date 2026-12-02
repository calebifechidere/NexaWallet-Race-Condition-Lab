
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    String,
    Numeric,
    ForeignKey,
    DateTime,
    CheckConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class Transfer(Base):
    __tablename__ = "transfers"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_transfer_amount_positive"
        ),
        CheckConstraint(
            "sender_wallet_id <> receiver_wallet_id",
            name="ck_transfer_different_wallets"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    reference: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        default=lambda: str(uuid4()),
        nullable=False
    )

    sender_wallet_id: Mapped[int] = mapped_column(
        ForeignKey("wallets.id"),
        index=True,
        nullable=False
    )

    receiver_wallet_id: Mapped[int] = mapped_column(
        ForeignKey("wallets.id"),
        index=True,
        nullable=False
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="completed",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
