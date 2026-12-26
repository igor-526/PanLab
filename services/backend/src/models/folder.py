from sqlalchemy import Column, ForeignKey, ForeignKeyConstraint, Index, String, Table, UniqueConstraint, Uuid

from .user import metadata

folders = Table(
    "folders",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("user_uuid", Uuid, ForeignKey("users.uuid"), nullable=False),
    Column("name", String(255), nullable=False),
    Column("parent_uuid", Uuid),
    UniqueConstraint("user_uuid", "uuid"),
    ForeignKeyConstraint(["user_uuid", "parent_uuid"], ["folders.user_uuid", "folders.uuid"]),
    Index("ix_folders_user_parent", "user_uuid", "parent_uuid"),
)
