"""Legacy isolated-lab tables retained for existing database compatibility.

The current application no longer reads or writes these tables. The active
race-condition demonstration uses Wallet and Transaction instead.
"""


from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class LabWallet(Base):
    __tablename__ = "lab_wallets"

    __table_args__ = (
        CheckConstraint(
            "balance >= 0",
            name="ck_lab_wallet_balance_nonnegative",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # A lab wallet is an isolated snapshot of one application wallet.
    # The source balance is copied; experiments never modify the source wallet.
    source_wallet_id: Mapped[int | None] = mapped_column(
        ForeignKey("wallets.id", ondelete="CASCADE"),
        unique=True,
        nullable=True,
    )

    balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        default=Decimal("100.00"),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        default="NGN",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class LabTransaction(Base):
    __tablename__ = "lab_transactions"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_lab_transaction_amount_positive",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    reference: Mapped[str] = mapped_column(
        String(36),
        unique=True,
        default=lambda: str(uuid4()),
        nullable=False,
    )

    wallet_id: Mapped[int] = mapped_column(
        ForeignKey("lab_wallets.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="completed",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
