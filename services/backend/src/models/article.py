from sqlalchemy import Column, ForeignKey, ForeignKeyConstraint, Index, String, Table, Uuid

from .user import metadata

articles = Table(
    "articles",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("workspace_uuid", Uuid, ForeignKey("workspaces.uuid"), nullable=False),
    Column("name", String(255), nullable=False),
    Column("parent_uuid", Uuid),
    Column("markdown", String(1_000_000), nullable=False),
    ForeignKeyConstraint(["workspace_uuid", "parent_uuid"], ["folders.workspace_uuid", "folders.uuid"]),
    Index("ix_articles_workspace_parent", "workspace_uuid", "parent_uuid"),
)
