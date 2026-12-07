"""Service-level regression tests for the intentionally vulnerable capstone path.

The concurrent test uses a thread barrier at the deliberate race-window seam.
It verifies the stale-read/lost-update behaviour without touching real funds.
PostgreSQL/Burp verification is documented separately as an end-to-end test.
"""

import os
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "nexawallet_test")
os.environ.setdefault("DB_USER", "nexawallet_test")
os.environ.setdefault("DB_PASSWORD", "test-only")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-not-for-deployment")
os.environ.setdefault("APP_ENV", "development")

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from threading import Barrier, Lock
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

# Import the app's SQLAlchemy modules without requiring the PostgreSQL driver
# in the isolated unit-test environment.
import sqlalchemy
_original_create_engine = sqlalchemy.create_engine


def _test_module_engine(url, *args, **kwargs):
    if getattr(url, "drivername", "").startswith("postgresql"):
        from sqlalchemy.pool import StaticPool
        return _original_create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return _original_create_engine(url, *args, **kwargs)


sqlalchemy.create_engine = _test_module_engine
from backend.services import wallet_service
from backend.models.transaction import Transaction
sqlalchemy.create_engine = _original_create_engine


class SharedWalletStore:
    def __init__(self, balance):
        self.balance = Decimal(balance)
        self.transactions = []
        self.next_id = 1
        self.lock = Lock()


class FakeSession:
    """Small per-request session double with a shared committed wallet row."""

    def __init__(self, store):
        self.store = store
        self.wallet = None
        self.pending = []

    def scalar(self, _statement):
        with self.store.lock:
            self.wallet = SimpleNamespace(
                id=41,
                user_id=7,
                balance=self.store.balance,
                currency="NGN",
            )
        return self.wallet

    def add(self, item):
        self.pending.append(item)

    def commit(self):
        with self.store.lock:
            # Each transaction writes the balance calculated from its own
            # earlier read, reproducing the lost-update anomaly.
            self.store.balance = self.wallet.balance
            for item in self.pending:
                if isinstance(item, Transaction):
                    item.id = self.store.next_id
                    self.store.next_id += 1
                    item.reference = item.reference or str(uuid4())
                    item.wallet_id = self.wallet.id
                    item.created_at = datetime.now(timezone.utc)
                    self.store.transactions.append(item)
            self.pending.clear()

    def refresh(self, _item):
        return None

    def rollback(self):
        self.pending.clear()


def test_two_concurrent_withdrawals_can_both_commit_against_same_observed_balance(monkeypatch):
    store = SharedWalletStore("200000.00")
    both_requests_have_read = Barrier(2)

    monkeypatch.setattr(wallet_service.settings, "APP_ENV", "development")
    monkeypatch.setattr(
        wallet_service,
        "sleep",
        lambda _seconds: both_requests_have_read.wait(timeout=5),
    )

    def withdraw_once():
        return wallet_service.process_vulnerable_withdrawal(
            FakeSession(store),
            user_id=7,
            amount=Decimal("150000.00"),
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _n: withdraw_once(), range(2)))

    assert [observed for _transaction, observed, _balance in results] == [
        Decimal("200000.00"), Decimal("200000.00")
    ]
    assert len(store.transactions) == 2
    assert all(item.status == "completed" for item in store.transactions)
    assert sum((item.amount for item in store.transactions), Decimal("0.00")) == Decimal("300000.00")
    # Both accepted ledger entries total more than the initial funds, while
    # the stale writes leave only one deduction in the displayed wallet row.
    assert store.balance == Decimal("50000.00")


def test_withdrawal_rejects_amount_above_observed_balance(monkeypatch):
    store = SharedWalletStore("100000.00")
    monkeypatch.setattr(wallet_service.settings, "APP_ENV", "development")
    monkeypatch.setattr(wallet_service, "sleep", lambda _seconds: None)

    with pytest.raises(HTTPException) as error:
        wallet_service.process_vulnerable_withdrawal(
            FakeSession(store),
            user_id=7,
            amount=Decimal("150000.00"),
        )

    assert error.value.status_code == 400
    assert store.balance == Decimal("100000.00")
    assert store.transactions == []


def test_intentionally_vulnerable_withdrawal_is_disabled_in_production(monkeypatch):
    store = SharedWalletStore("200000.00")
    monkeypatch.setattr(wallet_service.settings, "APP_ENV", "production")

    with pytest.raises(HTTPException) as error:
        wallet_service.process_vulnerable_withdrawal(
            FakeSession(store),
            user_id=7,
            amount=Decimal("100.00"),
        )

    assert error.value.status_code == 403
    assert store.balance == Decimal("200000.00")
    assert store.transactions == []
