"""habit_scans tablosu — QR/ESP32 okutma audit log'u

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-02

Tamamen additive. Her QR/ESP32 okutmasını kalıcı (append-only) olarak kaydeden
habit_scans tablosunu ekler. HabitLog toggle ile silinebildiği için "okuttum mu,
yanlışlıkla geri mi aldım?" sorusuna cevap veremez; bu tablo her okutmayı zaman
damgası + kaynak + toggle sonucuyla ayrı tutar.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "habit_scans",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("habit_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("resulted_done", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["habit_id"], ["habits.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_habit_scans_habit_id", "habit_scans", ["habit_id"])


def downgrade() -> None:
    op.drop_index("ix_habit_scans_habit_id", table_name="habit_scans")
    op.drop_table("habit_scans")
