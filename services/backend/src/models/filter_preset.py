from sqlalchemy import JSON, Column, ForeignKey, String, Table, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB

from .user import metadata

filter_presets = Table(
    "filter_presets",
    metadata,
    Column("uuid", Uuid, primary_key=True),
    Column("workspace_uuid", Uuid, ForeignKey("workspaces.uuid", ondelete="CASCADE"), nullable=False),
    Column("name", String(63), nullable=False),
    Column("normalized_name", String(189), nullable=False),
    Column("snapshot", JSON().with_variant(JSONB, "postgresql"), nullable=False),
    UniqueConstraint("workspace_uuid", "normalized_name", name="uq_filter_presets_workspace_name"),
)
