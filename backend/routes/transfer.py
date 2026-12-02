
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import User

from backend.security.sessions import (
    get_current_user
)

from backend.schemas.transfer import (
    TransferRequest,
    TransferResponse
)

from backend.services.transfer_service import (
    transfer_funds
)


router = APIRouter(
    prefix="/api/transfers",
    tags=["Transfers"]
)


@router.post(
    "/send",
    response_model=TransferResponse,
    status_code=201
)
def send_transfer(
    data: TransferRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return transfer_funds(
        db=db,
        sender_id=user.id,
        recipient_email=data.recipient_email,
        amount=data.amount
    )
