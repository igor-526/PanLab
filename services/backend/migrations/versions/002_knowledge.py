"""Личная база знаний."""

import sqlalchemy as sa
from alembic import op

revision = "002_knowledge"
down_revision = "001_accounts"


def upgrade() -> None:
    op.create_table(
        "folders",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("workspace_uuid", sa.Uuid, sa.ForeignKey("workspaces.uuid"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("parent_uuid", sa.Uuid),
        sa.UniqueConstraint("workspace_uuid", "uuid"),
        sa.ForeignKeyConstraint(["workspace_uuid", "parent_uuid"], ["folders.workspace_uuid", "folders.uuid"]),
    )
    op.create_index("ix_folders_workspace_parent", "folders", ["workspace_uuid", "parent_uuid"])
    op.create_table(
        "articles",
        sa.Column("uuid", sa.Uuid, primary_key=True),
        sa.Column("workspace_uuid", sa.Uuid, sa.ForeignKey("workspaces.uuid"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("parent_uuid", sa.Uuid),
        sa.Column("markdown", sa.String(1_000_000), nullable=False),
        sa.ForeignKeyConstraint(["workspace_uuid", "parent_uuid"], ["folders.workspace_uuid", "folders.uuid"]),
    )
    op.create_index("ix_articles_workspace_parent", "articles", ["workspace_uuid", "parent_uuid"])


def downgrade() -> None:
    op.drop_table("articles")
    op.drop_table("folders")
