from decimal import Decimal
from time import sleep

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.models.lab import LabWallet, LabTransaction
from backend.models.wallet import Wallet


INITIAL_BALANCE = Decimal("100.00")

# The delay is confined to the isolated lab copy and gives simultaneous
# requests time to read the same balance before either writes its result.
RACE_WINDOW_SECONDS = 2.0


def reset_lab_wallet(db: Session) -> LabWallet:
    """Reset the legacy standalone synthetic laboratory wallet."""

    try:
        wallet = db.scalar(
            select(LabWallet)
            .where(LabWallet.source_wallet_id.is_(None))
            .order_by(LabWallet.id)
            .limit(1)
        )

        if wallet is None:
            wallet = LabWallet(
                balance=INITIAL_BALANCE,
                currency="NGN",
            )
            db.add(wallet)
            db.flush()
        else:
            db.execute(
                delete(LabTransaction).where(
                    LabTransaction.wallet_id == wallet.id
                )
            )
            wallet.balance = INITIAL_BALANCE
            wallet.currency = "NGN"

        db.commit()
        db.refresh(wallet)
        return wallet

    except Exception:
        db.rollback()
        raise


def get_lab_wallet(db: Session) -> LabWallet:
    """Retrieve the legacy standalone synthetic laboratory wallet."""

    wallet = db.scalar(
        select(LabWallet)
        .where(LabWallet.source_wallet_id.is_(None))
        .order_by(LabWallet.id)
        .limit(1)
    )

    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail="Laboratory wallet not initialised. Reset it first.",
        )

    return wallet


def get_lab_wallet_for_source(
    db: Session,
    source_wallet_id: int,
) -> LabWallet:
    """Retrieve the isolated lab copy associated with a source wallet."""

    wallet = db.scalar(
        select(LabWallet).where(
            LabWallet.source_wallet_id == source_wallet_id
        )
    )

    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail="This account has not been loaded into the laboratory yet.",
        )

    return wallet


def initialize_lab_wallet_from_source(
    db: Session,
    source_wallet_id: int,
) -> LabWallet:
    """
    Create or reset an isolated lab copy using the source wallet's current
    stored balance. The source application wallet is read only.
    """

    try:
        # Lock the source row during lab-copy creation/reset so two setup
        # requests cannot race to create duplicate copies for the same wallet.
        source_wallet = db.scalar(
            select(Wallet)
            .where(Wallet.id == source_wallet_id)
            .with_for_update()
        )

        if source_wallet is None:
            raise HTTPException(
                status_code=404,
                detail="Source wallet account not found.",
            )

        lab_wallet = db.scalar(
            select(LabWallet)
            .where(LabWallet.source_wallet_id == source_wallet_id)
            .with_for_update()
        )

        if lab_wallet is None:
            lab_wallet = LabWallet(
                source_wallet_id=source_wallet.id,
                balance=source_wallet.balance,
                currency=source_wallet.currency,
            )
            db.add(lab_wallet)
            db.flush()
        else:
            db.execute(
                delete(LabTransaction).where(
                    LabTransaction.wallet_id == lab_wallet.id
                )
            )
            lab_wallet.balance = source_wallet.balance
            lab_wallet.currency = source_wallet.currency

        db.commit()
        db.refresh(lab_wallet)
        return lab_wallet

    except Exception:
        db.rollback()
        raise


def vulnerable_account_withdrawal(
    db: Session,
    source_wallet_id: int,
    amount: Decimal,
):
    """
    Intentionally vulnerable withdrawal against an isolated wallet snapshot.

    The balance is read and checked without a row lock. The delayed write uses
    that earlier observed value. Two overlapping requests can therefore both
    be recorded as completed while only one balance reduction is reflected.
    The original application wallet is never changed.
    """

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid withdrawal amount.",
        )

    try:
        wallet = get_lab_wallet_for_source(db, source_wallet_id)
        observed_balance = wallet.balance

        if observed_balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient laboratory funds.",
            )

        # Deliberate race window for the isolated academic demonstration.
        sleep(RACE_WINDOW_SECONDS)

        wallet.balance = observed_balance - amount

        transaction = LabTransaction(
            wallet_id=wallet.id,
            amount=amount,
            transaction_type="withdrawal",
            status="completed",
        )

        db.add(transaction)
        db.commit()
        db.refresh(wallet)
        db.refresh(transaction)

        return wallet, transaction, observed_balance

    except Exception:
        db.rollback()
        raise


def vulnerable_withdrawal(
    db: Session,
    amount: Decimal,
):
    """Legacy withdrawal against the standalone synthetic lab wallet."""

    if not amount.is_finite() or amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Invalid withdrawal amount",
        )

    try:
        wallet = get_lab_wallet(db)
        observed_balance = wallet.balance

        if observed_balance < amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient laboratory funds",
            )

        sleep(RACE_WINDOW_SECONDS)
        wallet.balance = observed_balance - amount

        transaction = LabTransaction(
            wallet_id=wallet.id,
            amount=amount,
            transaction_type="withdrawal",
            status="completed",
        )

        db.add(transaction)
        db.commit()
        db.refresh(wallet)
        db.refresh(transaction)

        return wallet, transaction, observed_balance

    except Exception:
        db.rollback()
        raise
