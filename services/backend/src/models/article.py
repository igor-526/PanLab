from sqlalchemy import Column, ForeignKey, ForeignKeyConstraint, Index, String, Table, Uuid

from .user import metadata

articles = Table(
    "articles",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("user_uuid", Uuid, ForeignKey("users.uuid"), nullable=False),
    Column("name", String(255), nullable=False),
    Column("parent_uuid", Uuid),
    Column("markdown", String(1_000_000), nullable=False),
    ForeignKeyConstraint(["user_uuid", "parent_uuid"], ["folders.user_uuid", "folders.uuid"]),
    Index("ix_articles_user_parent", "user_uuid", "parent_uuid"),
)
