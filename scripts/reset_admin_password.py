
from getpass import getpass
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.user import User
from backend.security.passwords import hash_password


def reset_admin_password():
    email = input("Administrator email: ").strip().lower()

    password = getpass("Enter new password: ")
    confirmation = getpass("Confirm new password: ")

    if password != confirmation:
        print("Passwords do not match.")
        return

    if len(password) < 12:
        print("Password must contain at least 12 characters.")
        return

    with SessionLocal() as db:
        admin = db.scalar(
            select(User).where(User.email == email)
        )

        if not admin:
            print("Administrator account not found.")
            return

        if admin.role != "admin":
            print("This account is not an administrator.")
            return

        admin.password_hash = hash_password(password)
        db.commit()

        print("Administrator password updated successfully.")


if __name__ == "__main__":
    reset_admin_password()
