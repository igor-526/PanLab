from sqlalchemy import JSON, Column, ForeignKey, ForeignKeyConstraint, Index, String, Table, UniqueConstraint, Uuid

from .user import metadata

cosmetics = Table(
    "cosmetics",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("workspace_uuid", Uuid, ForeignKey("workspaces.uuid", ondelete="CASCADE"), nullable=False),
    Column("name", String(255), nullable=False),
    UniqueConstraint("workspace_uuid", "uuid"),
)

cosmetic_values = Table(
    "cosmetic_values",
    metadata,
    Column("workspace_uuid", Uuid, nullable=False),
    Column("row_uuid", Uuid, primary_key=True),
    Column("column_uuid", Uuid, primary_key=True),
    Column("value", JSON, nullable=False),
    ForeignKeyConstraint(
        ["workspace_uuid", "row_uuid"], ["cosmetics.workspace_uuid", "cosmetics.uuid"], ondelete="CASCADE"
    ),
    ForeignKeyConstraint(
        ["workspace_uuid", "column_uuid"],
        ["cosmetic_columns.workspace_uuid", "cosmetic_columns.uuid"],
        ondelete="CASCADE",
    ),
    Index("ix_cosmetic_values_workspace_column", "workspace_uuid", "column_uuid"),
)
