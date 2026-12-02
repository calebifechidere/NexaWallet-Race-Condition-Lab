
import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import User
from backend.models.session import UserSession


SESSION_DURATION_HOURS = 8


def hash_token(token: str) -> str:
    return hashlib.sha256(
        token.encode()
    ).hexdigest()


def create_session(db: Session, user_id: int) -> str:
    token = secrets.token_urlsafe(48)

    session = UserSession(
        user_id=user_id,
        token_hash=hash_token(token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=SESSION_DURATION_HOURS)
    )

    db.add(session)
    db.commit()

    return token


def get_current_user(
    wallet_session: str | None = Cookie(default=None),
    db: Session = Depends(get_db)
) -> User:

    if not wallet_session:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    session = db.scalar(
        select(UserSession).where(
            UserSession.token_hash == hash_token(wallet_session),
            UserSession.expires_at > datetime.now(timezone.utc)
        )
    )

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session"
        )

    user = db.get(User, session.user_id)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    return user
