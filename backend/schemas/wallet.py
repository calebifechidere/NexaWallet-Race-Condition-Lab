
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class WalletResponse(BaseModel):
    id: int
    balance: Decimal
    currency: str

    model_config = ConfigDict(from_attributes=True)


class TransactionRequest(BaseModel):
    amount: Decimal = Field(
        gt=0,
        le=Decimal("1000000.00"),
        max_digits=18,
        decimal_places=2
    )


class TransactionResponse(BaseModel):
    id: int
    reference: str
    transaction_type: str
    amount: Decimal
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WithdrawalResponse(BaseModel):
    id: int
    reference: str
    wallet_id: int
    transaction_type: str
    amount: Decimal
    status: str
    created_at: datetime
    observed_balance: Decimal
    resulting_balance: Decimal
