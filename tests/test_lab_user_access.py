"""Tests for the read-only monitor of the signed-in NexaWallet account."""

import os

os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "nexawallet_test")
os.environ.setdefault("DB_USER", "nexawallet_test")
os.environ.setdefault("DB_PASSWORD", "test-only")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-not-for-deployment")
os.environ.setdefault("APP_ENV", "development")

from decimal import Decimal

import pytest
import sqlalchemy
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import sys
import types

# The password library is not needed by these tests because authentication is
# overridden. Supply a tiny import stub when the optional package is absent.
if "pwdlib" not in sys.modules:
    try:
        import pwdlib  # noqa: F401
    except ImportError:
        pwdlib_stub = types.ModuleType("pwdlib")
        class _UnusedPasswordHash:
            @classmethod
            def recommended(cls):
                return cls()
            def hash(self, password):
                return password
            def verify(self, password, hashed_password):
                return password == hashed_password
        pwdlib_stub.PasswordHash = _UnusedPasswordHash
        sys.modules["pwdlib"] = pwdlib_stub

# backend.database creates a configured PostgreSQL engine at import time.
# The tests override get_db with in-memory SQLite, so avoid requiring a local
# PostgreSQL driver merely to import the application.
_original_create_engine = sqlalchemy.create_engine


def _test_module_engine(url, *args, **kwargs):
    if getattr(url, "drivername", "").startswith("postgresql"):
        return _original_create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return _original_create_engine(url, *args, **kwargs)


sqlalchemy.create_engine = _test_module_engine
from backend.database import Base, get_db
from backend.main import app
from backend.models import User, Wallet, Transaction
from backend.security.sessions import get_current_user
from backend.services import wallet_service
sqlalchemy.create_engine = _original_create_engine


@pytest.fixture
def wallet_client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    with testing_session() as db:
        first = User(
            full_name="Nexa Test User",
            email="nexa-user@example.test",
            password_hash="not-used-in-this-test",
            role="user",
        )
        second = User(
            full_name="Another Test User",
            email="another-user@example.test",
            password_hash="not-used-in-this-test",
            role="user",
        )
        db.add_all([first, second])
        db.flush()
        first_wallet = Wallet(
            user_id=first.id,
            balance=Decimal("200000.00"),
            currency="NGN",
        )
        second_wallet = Wallet(
            user_id=second.id,
            balance=Decimal("75000.00"),
            currency="NGN",
        )
        db.add_all([first_wallet, second_wallet])
        db.commit()
        first_id, second_id = first.id, second.id
        first_wallet_id, second_wallet_id = first_wallet.id, second_wallet.id

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    def override_current_user():
        with testing_session() as db:
            return db.get(User, app.state.test_user_id)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    app.state.test_user_id = first_id
    monkeypatch.setattr(wallet_service, "RACE_WINDOW_SECONDS", 0)
    monkeypatch.setattr(wallet_service, "sleep", lambda _seconds: None)

    with TestClient(app) as client:
        yield client, testing_session, first_id, second_id, first_wallet_id, second_wallet_id

    app.dependency_overrides.clear()
    if hasattr(app.state, "test_user_id"):
        del app.state.test_user_id
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_lab_monitor_shows_only_the_current_users_real_wallet(wallet_client):
    client, _sessions, first_id, second_id, first_wallet_id, second_wallet_id = wallet_client

    response = client.get("/api/lab/me")
    assert response.status_code == 200
    account = response.json()["account"]
    assert account["user_id"] == first_id
    assert account["wallet_id"] == first_wallet_id
    assert account["balance"] == "200000.00"
    assert response.json()["withdrawal_endpoint"] == "POST /api/wallet/withdraw"
    assert response.json()["monitor_only"] is True

    # The old account picker and balance-copy endpoints are no longer exposed.
    assert client.get("/api/lab/accounts").status_code == 404
    assert client.post("/api/lab/me/initialize").status_code == 404

    app.state.test_user_id = second_id
    second = client.get("/api/lab/me")
    assert second.status_code == 200
    assert second.json()["account"]["wallet_id"] == second_wallet_id
    assert second.json()["account"]["balance"] == "75000.00"


def test_normal_withdrawal_updates_the_actual_wallet_and_transaction_tables(wallet_client):
    client, sessions, first_id, _second_id, first_wallet_id, _second_wallet_id = wallet_client

    response = client.post(
        "/api/wallet/withdraw",
        # A caller-supplied user_id is ignored; the session determines ownership.
        json={"amount": "150000.00", "user_id": _second_id},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["wallet_id"] == first_wallet_id
    assert payload["transaction_type"] == "withdrawal"
    assert payload["status"] == "completed"
    assert payload["observed_balance"] == "200000.00"
    assert payload["resulting_balance"] == "50000.00"

    balance = client.get("/api/wallet/balance")
    assert balance.status_code == 200
    assert balance.json()["balance"] == "50000.00"

    history = client.get("/api/wallet/transactions")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["transaction_type"] == "withdrawal"
    assert history.json()[0]["amount"] == "150000.00"

    monitor_history = client.get("/api/lab/me/transactions")
    assert monitor_history.status_code == 200
    assert monitor_history.json()["count"] == 1
    assert monitor_history.json()["transactions"][0]["id"] == payload["id"]

    # A different signed-in user sees only their own wallet and history.
    app.state.test_user_id = _second_id
    other_history = client.get("/api/lab/me/transactions")
    assert other_history.status_code == 200
    assert other_history.json()["count"] == 0
    assert other_history.json()["wallet_id"] == _second_wallet_id

    with sessions() as db:
        wallet = db.get(Wallet, first_wallet_id)
        transactions = db.query(Transaction).filter_by(wallet_id=first_wallet_id).all()
        assert wallet.balance == Decimal("50000.00")
        assert len(transactions) == 1
        assert transactions[0].status == "completed"
