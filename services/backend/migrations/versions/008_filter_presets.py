"""Пресеты настроек таблицы косметики."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "008_filter_presets"
down_revision = "007_personal_workspaces"


def upgrade() -> None:
    op.create_table(
        "filter_presets",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("workspace_uuid", sa.Uuid, sa.ForeignKey("workspaces.uuid", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(63), nullable=False),
        sa.Column("normalized_name", sa.String(189), nullable=False),
        sa.Column("snapshot", JSONB, nullable=False),
        sa.UniqueConstraint("workspace_uuid", "normalized_name", name="uq_filter_presets_workspace_name"),
    )


def downgrade() -> None:
    op.drop_table("filter_presets")
