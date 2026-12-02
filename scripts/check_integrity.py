
from decimal import Decimal

from sqlalchemy import select

from backend.database import SessionLocal
from backend.models.wallet import Wallet
from backend.models.transaction import Transaction


def check_integrity():

    failures = 0

    with SessionLocal() as db:

        wallets = db.scalars(
            select(Wallet)
        ).all()

        print("=" * 60)
        print("NEXAWALLET DATABASE INTEGRITY ASSESSMENT")
        print("=" * 60)

        for wallet in wallets:

            transactions = db.scalars(
                select(Transaction).where(
                    Transaction.wallet_id == wallet.id,
                    Transaction.status == "completed"
                )
            ).all()

            expected_balance = Decimal("0.00")
            unknown_types = []

            for transaction in transactions:

                if transaction.transaction_type in (
                    "deposit",
                    "transfer_in"
                ):
                    expected_balance += transaction.amount

                elif transaction.transaction_type in (
                    "withdrawal",
                    "transfer_out"
                ):
                    expected_balance -= transaction.amount

                else:
                    unknown_types.append(
                        transaction.transaction_type
                    )

            consistent = (
                wallet.balance == expected_balance
                and wallet.balance >= 0
                and not unknown_types
            )

            if not consistent:
                failures += 1

            print(f"\nWallet ID: {wallet.id}")
            print(f"Stored balance: {wallet.balance}")
            print(f"Expected balance: {expected_balance}")
            print(f"Transactions: {len(transactions)}")

            print(
                "Integrity:",
                "PASS" if consistent else "FAIL"
            )

            if unknown_types:
                print("Unknown types:", unknown_types)

        print("\n" + "=" * 60)
        print(f"Wallets assessed: {len(wallets)}")
        print(f"Integrity failures: {failures}")
        print("=" * 60)

        return 1 if failures or not wallets else 0


if __name__ == "__main__":
    raise SystemExit(check_integrity())
