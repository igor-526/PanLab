"""Средства и их настраиваемые атрибуты."""

import sqlalchemy as sa
from alembic import op

revision = "003_cosmetics"
down_revision = "002_knowledge"


def upgrade() -> None:
    op.create_table(
        "cosmetic_columns",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("workspace_uuid", sa.Uuid, sa.ForeignKey("workspaces.uuid"), nullable=False),
        sa.Column("title", sa.String(1_000_000), nullable=False),
        sa.Column("type", sa.String(8), nullable=False),
        sa.Column("key", sa.String(2048), nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("pinned", sa.Boolean, nullable=False),
        sa.Column("editable", sa.Boolean, nullable=False),
        sa.Column("header", sa.JSON, nullable=False),
        sa.Column("cell", sa.JSON, nullable=False),
        sa.Column("fill", sa.String(7)),
        sa.UniqueConstraint("workspace_uuid", "uuid"),
        sa.UniqueConstraint("workspace_uuid", "key"),
    )

    op.create_table(
        "cosmetics",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("workspace_uuid", sa.Uuid, sa.ForeignKey("workspaces.uuid"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.UniqueConstraint("workspace_uuid", "uuid"),
    )

    op.create_table(
        "cosmetic_values",
        sa.Column("workspace_uuid", sa.Uuid, nullable=False),
        sa.Column("row_uuid", sa.Uuid, primary_key=True),
        sa.Column("column_uuid", sa.Uuid, primary_key=True),
        sa.Column("value", sa.JSON, nullable=False),
        sa.ForeignKeyConstraint(
            ["workspace_uuid", "row_uuid"], ["cosmetics.workspace_uuid", "cosmetics.uuid"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["workspace_uuid", "column_uuid"],
            ["cosmetic_columns.workspace_uuid", "cosmetic_columns.uuid"],
            ondelete="CASCADE",
        ),
    )

    op.create_index("ix_cosmetic_values_workspace_column", "cosmetic_values", ["workspace_uuid", "column_uuid"])


def downgrade() -> None:
    op.drop_table("cosmetic_values")
    op.drop_table("cosmetic_columns")
    op.drop_table("cosmetics")
