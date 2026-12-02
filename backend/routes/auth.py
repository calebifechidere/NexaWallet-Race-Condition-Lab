
from decimal import Decimal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    Cookie
)

from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config import settings
from backend.database import get_db
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.models.session import UserSession

from backend.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse
)

from backend.security.passwords import (
    hash_password,
    verify_password
)

from backend.security.sessions import (
    create_session,
    get_current_user,
    hash_token
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201
)
def register(
    data: UserRegister,
    db: Session = Depends(get_db)
):
    email = data.email.lower()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Account already exists"
        )

    try:
        user = User(
            full_name=data.full_name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            role="user"
        )

        db.add(user)
        db.flush()

        wallet = Wallet(
            user_id=user.id,
            balance=Decimal("0.00"),
            currency="NGN"
        )

        db.add(wallet)
        db.commit()
        db.refresh(user)

        return user

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to create account"
        )


@router.post("/login")
def login(
    data: UserLogin,
    response: Response,
    db: Session = Depends(get_db)
):
    user = db.scalar(
        select(User).where(
            User.email == data.email.lower()
        )
    )

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token = create_session(db, user.id)

    response.set_cookie(
        key="wallet_session",
        value=token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="strict",
        max_age=28800,
        path="/"
    )

    return {
        "message": "Login successful",
        "user_id": user.id
    }


@router.get("/me", response_model=UserResponse)
def current_user(
    user: User = Depends(get_current_user)
):
    return user


@router.post("/logout")
def logout(
    response: Response,
    wallet_session: str | None = Cookie(default=None),
    db: Session = Depends(get_db)
):
    if wallet_session:
        db.execute(
            delete(UserSession).where(
                UserSession.token_hash
                == hash_token(wallet_session)
            )
        )

        db.commit()

    response.delete_cookie(
        key="wallet_session",
        path="/"
    )

    return {"message": "Logout successful"}
