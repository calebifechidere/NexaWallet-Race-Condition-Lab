
from getpass import getpass
from decimal import Decimal

from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.user import User
from backend.models.wallet import Wallet
from backend.security.passwords import hash_password


def create_admin():

    email = input("Administrator email: ").strip().lower()
    password = getpass("Administrator password: ")
    confirmation = getpass("Confirm password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    if not email or "@" not in email:
        print("Invalid email.")
        return

    with SessionLocal() as db:

        existing = db.scalar(
            select(User).where(User.email == email)
        )

        if existing:
            print("Account already exists.")
            return

        try:
            admin = User(
                full_name="NexaWallet Administrator",
                email=email,
                password_hash=hash_password(password),
                role="admin"
            )

            db.add(admin)
            db.flush()

            wallet = Wallet(
                user_id=admin.id,
                balance=Decimal("0.00"),
                currency="NGN"
            )

            db.add(wallet)
            db.commit()

            print("Administrator account created successfully.")

        except Exception:
            db.rollback()
            raise


if __name__ == "__main__":
    create_admin()
