"""users tablosu + entries'i kullanıcıya özel (multi-tenant) yap

Revision ID: 0001
Revises:
Create Date: 2026-05-29

Bu migration:
1. `users` tablosunu oluşturur.
2. `entries`'e surrogate `id` PK + `user_id` FK kolonu ekler.
3. Mevcut (eski, tek kullanıcılı) entry'lerin user_id'sini NULL bırakır —
   ilk kayıt olan kullanıcı register sırasında bu "orphan" kayıtları sahiplenir
   (bkz. src/services/auth.py: register_user backfill).
4. (user_id, date) için unique index kurar.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()

    # 1. users tablosu
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    if "entries" in tables:
        # Eski 'entries' (PK=date) -> surrogate id PK + user_id.
        existing_pk = inspector.get_pk_constraint("entries")
        pk_name = existing_pk.get("name") if existing_pk else None
        if pk_name:
            op.drop_constraint(pk_name, "entries", type_="primary")
        op.add_column(
            "entries",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=True),
        )
        # Mevcut satırlara id ata, ardından otomatik artan default + PK kur.
        if bind.dialect.name == "postgresql":
            op.execute("CREATE SEQUENCE IF NOT EXISTS entries_id_seq OWNED BY entries.id")
            op.execute("UPDATE entries SET id = nextval('entries_id_seq') WHERE id IS NULL")
            op.execute("ALTER TABLE entries ALTER COLUMN id SET DEFAULT nextval('entries_id_seq')")
            op.alter_column("entries", "id", nullable=False)
        elif bind.dialect.name == "sqlite":
            # SQLite: bu dal pratikte kullanılmaz (eski tablo Postgres'te). Güvenlik için.
            op.execute("UPDATE entries SET id = rowid WHERE id IS NULL")
            op.alter_column("entries", "id", nullable=False)
        else:
            op.alter_column("entries", "id", nullable=False)
        op.create_primary_key("pk_entries", "entries", ["id"])
        op.add_column("entries", sa.Column("user_id", sa.Integer(), nullable=True))
        op.create_index("ix_entries_user_id", "entries", ["user_id"])
        op.create_index(
            "ux_entries_user_date", "entries", ["user_id", "date"], unique=True
        )
        op.create_foreign_key(
            "fk_entries_user_id", "entries", "users", ["user_id"], ["id"], ondelete="CASCADE"
        )
    else:
        op.create_table(
            "entries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("date", sa.Date(), nullable=False),
            sa.Column("sport", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("creatine", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        )
        op.create_index("ix_entries_user_id", "entries", ["user_id"])
        op.create_index(
            "ux_entries_user_date", "entries", ["user_id", "date"], unique=True
        )


def downgrade() -> None:
    op.drop_constraint("fk_entries_user_id", "entries", type_="foreignkey")
    op.drop_index("ux_entries_user_date", table_name="entries")
    op.drop_index("ix_entries_user_id", table_name="entries")
    op.drop_column("entries", "user_id")
    op.drop_constraint("pk_entries", "entries", type_="primary")
    op.drop_column("entries", "id")
    op.create_primary_key("pk_entries_date", "entries", ["date"])
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
