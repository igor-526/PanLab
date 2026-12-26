from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Table, Uuid

from .user import metadata

workspaces = Table(
    "workspaces",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("uuid", Uuid, nullable=False, unique=True),
    Column("user_id", Integer, ForeignKey("users.id"), nullable=False),
    Column("name", String(100), nullable=False),
    Column("is_primary", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

Index("ix_workspaces_user_id", workspaces.c.user_id)
Index(
    "uq_workspaces_primary_user",
    workspaces.c.user_id,
    unique=True,
    postgresql_where=workspaces.c.is_primary,
    sqlite_where=workspaces.c.is_primary,
)
