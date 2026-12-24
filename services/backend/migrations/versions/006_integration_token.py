"""Токены интеграции для MCP: один хэш на пользователя."""

import sqlalchemy as sa
from alembic import op

revision = "006_integration_token"
down_revision = "005_formula"


def upgrade() -> None:
    op.create_table(
        "integration_tokens",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("user_uuid", sa.Uuid, sa.ForeignKey("users.uuid", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rotated_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("integration_tokens")
