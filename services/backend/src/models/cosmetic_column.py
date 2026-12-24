from sqlalchemy import JSON, Boolean, Column, ForeignKey, Integer, String, Table, UniqueConstraint, Uuid

from core.entities import ColumnType

from .user import metadata

cosmetic_columns = Table(
    "cosmetic_columns",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("workspace_uuid", Uuid, ForeignKey("workspaces.uuid"), nullable=False),
    Column("title", String(1_000_000), nullable=False),
    Column("type", String(max(map(len, ColumnType))), nullable=False),
    Column("key", String(2048), nullable=False),
    Column("position", Integer, nullable=False),
    Column("pinned", Boolean, nullable=False),
    Column("editable", Boolean, nullable=False),
    Column("multiple", Boolean),
    Column("options", JSON(none_as_null=True)),
    Column("header", JSON, nullable=False),
    Column("cell", JSON, nullable=False),
    Column("fill", String(7)),
    UniqueConstraint("workspace_uuid", "uuid"),
    UniqueConstraint("workspace_uuid", "key"),
)
