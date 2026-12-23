from sqlalchemy import Column, DateTime, ForeignKey, Integer, Table, Uuid

from .user import metadata

workspaces = Table(
    "workspaces",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("uuid", Uuid, nullable=False, unique=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)
