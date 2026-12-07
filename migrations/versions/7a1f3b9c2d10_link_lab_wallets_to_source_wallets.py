"""link isolated lab wallets to source application wallets

Revision ID: 7a1f3b9c2d10
Revises: f206a50c1ea3
Create Date: 2026-12-06
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7a1f3b9c2d10"
down_revision: Union[str, Sequence[str], None] = "f206a50c1ea3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "lab_wallets",
        "balance",
        existing_type=sa.Numeric(precision=12, scale=2),
        type_=sa.Numeric(precision=18, scale=2),
        existing_nullable=False,
    )
    op.add_column(
        "lab_wallets",
        sa.Column("source_wallet_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_lab_wallets_source_wallet_id_wallets",
        "lab_wallets",
        "wallets",
        ["source_wallet_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint(
        "uq_lab_wallets_source_wallet_id",
        "lab_wallets",
        ["source_wallet_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_lab_wallets_source_wallet_id",
        "lab_wallets",
        type_="unique",
    )
    op.drop_constraint(
        "fk_lab_wallets_source_wallet_id_wallets",
        "lab_wallets",
        type_="foreignkey",
    )
    op.drop_column("lab_wallets", "source_wallet_id")
    op.alter_column(
        "lab_wallets",
        "balance",
        existing_type=sa.Numeric(precision=18, scale=2),
        type_=sa.Numeric(precision=12, scale=2),
        existing_nullable=False,
    )
