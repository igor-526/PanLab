from sqlalchemy import Column, ForeignKey, ForeignKeyConstraint, Index, String, Table, UniqueConstraint, Uuid

from .user import metadata

folders = Table(
    "folders",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("workspace_uuid", Uuid, ForeignKey("workspaces.uuid"), nullable=False),
    Column("name", String(255), nullable=False),
    Column("parent_uuid", Uuid),
    UniqueConstraint("workspace_uuid", "uuid"),
    ForeignKeyConstraint(["workspace_uuid", "parent_uuid"], ["folders.workspace_uuid", "folders.uuid"]),
    Index("ix_folders_workspace_parent", "workspace_uuid", "parent_uuid"),
)
